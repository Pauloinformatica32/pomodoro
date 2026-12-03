"""Build proportional WebP display copies; never rewrite the supplied artwork.

Uses the browser's image encoder and the existing standard-library CDP client.
Run: python tools/prepare_midnight_wallpaper.py (requires local Chrome).
"""
import base64
import argparse
import contextlib
import functools
import hashlib
import http.server
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from browser_check import CDP, QuietHandler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--theme', choices=['lofi-midnight','forest-retreat','kawaii-cafe','warriors-refuge'], default='lofi-midnight')
    theme = parser.parse_args().theme
    # The supplied café directory is intentionally spelled "kawai-cafe".
    folder = ROOT / 'assets/themes' / ('kawai-cafe' if theme=='kawaii-cafe' else theme)
    source = folder / 'background.png'
    if not source.exists():
        source = folder / {'forest-retreat':'Refúgio Florestal ao Sol da Manhã.webp',
                           'lofi-midnight':'Estudo Acolhedor sob a Chuva Noturna.webp',
                           'kawaii-cafe':'Café Kawaii de Estudo à Chuva.webp',
                           'warriors-refuge':'Cavaleiro Solitário no Pântano Sombrio.webp'}[theme]
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(QuietHandler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]
    client = None
    with tempfile.TemporaryDirectory(prefix='midnight-art-') as profile:
        process = subprocess.Popen([
            r'C:\Program Files\Google\Chrome\Application\chrome.exe',
            '--headless=new', '--disable-gpu', '--no-first-run', '--disable-extensions',
            f'--user-data-dir={profile}', f'--remote-debugging-port={port}', 'about:blank'
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{port}/json', timeout=1) as response:
                        pages = json.load(response)
                    if pages: break
                except OSError:
                    time.sleep(.1)
            else: raise RuntimeError('Chrome debugging did not start')
            client = CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
            url = f'http://127.0.0.1:{server.server_port}/' + urllib.parse.quote(source.relative_to(ROOT).as_posix())
            client.call('Page.navigate', {'url': f'http://127.0.0.1:{server.server_port}/index.html'})
            for _ in range(100):
                if client.js('document.readyState==="complete" && location.protocol==="http:"'): break
                time.sleep(.05)
            client.js('window.wallpaperSource=new Image();wallpaperSource.src='+json.dumps(url))
            for _ in range(100):
                if client.js('wallpaperSource.complete && wallpaperSource.naturalWidth>0'): break
                time.sleep(.05)
            else: raise RuntimeError('Wallpaper did not load: '+url)
            print('Original dimensions:', client.js('[wallpaperSource.naturalWidth,wallpaperSource.naturalHeight]'), flush=True)
            copies = [('background.webp',1672,.94),('background-mobile.webp',960,.91)]
            if theme in ['forest-retreat','kawaii-cafe','warriors-refuge']: copies.append(('thumbnail.webp',420,.85))
            for name, width, quality in copies:
                result = client.js(f'''(()=>{{const image=wallpaperSource,canvas=document.createElement('canvas');
                    canvas.width=Math.min({width},image.naturalWidth);canvas.height=Math.round(canvas.width*image.naturalHeight/image.naturalWidth);
                    const context=canvas.getContext('2d');context.imageSmoothingQuality='high';context.drawImage(image,0,0,canvas.width,canvas.height);
                    return canvas.toDataURL('image/webp',{quality});}})()''')
                assert result.startswith('data:image/webp;base64,')
                target = folder / name
                target.write_bytes(base64.b64decode(result.split(',',1)[1]))
                print(f'{name}: {target.stat().st_size:,} bytes', flush=True)
            assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
            print('Original preserved, SHA-256:', digest, flush=True)
        finally:
            if client:
                with contextlib.suppress(Exception): client.call('Browser.close')
                client.socket.close()
            with contextlib.suppress(subprocess.TimeoutExpired): process.wait(timeout=5)
            if process.poll() is None: process.terminate(); process.wait(timeout=5)
            server.shutdown()


if __name__=='__main__':
    main()
