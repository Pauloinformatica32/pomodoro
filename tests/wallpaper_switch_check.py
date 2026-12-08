"""Verify decoded AND composited artwork through immersive theme switches."""
import json


def run(client, capture):
    js = client.js
    saved = js('Object.fromEntries(Object.entries(localStorage))')
    viewport = js('({width:innerWidth,height:innerHeight,deviceScaleFactor:devicePixelRatio,mobile:matchMedia("(pointer:coarse)").matches})')

    def awaited(expression):
        result = client.call('Runtime.evaluate', dict(
            expression=expression, returnByValue=True, awaitPromise=True))
        assert 'exceptionDetails' not in result, result
        return result['result'].get('value')

    def verify(theme, mobile):
        active = {'lofi-midnight':'midnight','forest-retreat':'forest','kawaii-cafe':'kawaii','warriors-refuge':'warriors','lunar-dreams':'lunar','cosmic-serenity':'cosmic','underwater-sanctuary':'underwater','quiet-library':'quiet-library'}[theme]
        for inactive in ['midnight','forest','kawaii','warriors','lunar','cosmic','underwater','quiet-library']:
            if inactive == active:
                continue
            assert js(f'getComputedStyle(document.querySelector(".{inactive}-scene")).display') == 'none'
            assert js(f'getComputedStyle(document.querySelector(".{inactive}-wallpaper")).backgroundImage') == 'none'
        assert js(f'getComputedStyle(document.querySelector(".{active}-scene")).display') == 'block'
        background = js(f'getComputedStyle(document.querySelector(".{active}-wallpaper")).backgroundImage')
        filename = 'background.svg' if theme=='underwater-sanctuary' else 'Nebulosa%20C%C3%B3smica%20com%20Gal%C3%A1xia%20Espiral.webp' if theme=='cosmic-serenity' else 'Contempla%C3%A7%C3%A3o%20C%C3%B3smica%20Cyberpunk.webp' if theme=='lunar-dreams' else 'Biblioteca%20Aconchegante%20com%20Livro%20Fechado.png' if theme=='quiet-library' else ('background-mobile.webp' if mobile else 'background.webp')
        folder = 'kawai-cafe' if theme == 'kawaii-cafe' else theme
        assert f'/assets/themes/{folder}/{filename}' in background, background
        url = background[5:-2]
        result = awaited('''(async()=>{const url=''' + json.dumps(url) + ''';
          const response=await fetch(url);const image=new Image();image.src=url;await image.decode();
          return {status:response.status,width:image.naturalWidth};})()''')
        expected_width = 1671 if theme in ['cosmic-serenity','quiet-library'] else 1672 if theme in ['lunar-dreams','underwater-sanctuary'] else 960 if mobile else (1671 if theme=='warriors-refuge' else 1672)
        assert result == dict(status=200, width=expected_width), result
        # Compare the actual composition with/without only the bitmap. A decoded
        # image hidden by an opaque layer or bad stacking would produce no change.
        first = client.call('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})['data']
        js(f'document.querySelector(".{active}-wallpaper").style.visibility="hidden"')
        try:
            second = client.call('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})['data']
        finally:
            js(f'document.querySelector(".{active}-wallpaper").style.removeProperty("visibility")')
        changed = awaited('''(async()=>{const sources=''' + json.dumps([first, second]) + ''';
          const pixels=[];for(const source of sources){const image=new Image();image.src='data:image/png;base64,'+source;await image.decode();
            const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;
            const c=canvas.getContext('2d');c.drawImage(image,0,0);pixels.push(c.getImageData(0,0,image.width,image.height).data);}
          let changed=0;for(let i=0;i<pixels[0].length;i+=4)
            if(Math.abs(pixels[0][i]-pixels[1][i])+Math.abs(pixels[0][i+1]-pixels[1][i+1])+Math.abs(pixels[0][i+2]-pixels[1][i+2])>15)changed++;
          return changed/(pixels[0].length/4);})()''')
        assert changed > .1, (theme, mobile, 'Wallpaper is not visibly composited', changed)
        assert js('uiErrors') == [], js('uiErrors')

    def freeze():
        js('''window.wallpaperTestStyle=document.createElement('style');
          wallpaperTestStyle.textContent='*,*::before,*::after{animation:none!important;transition:none!important}';
          document.head.append(wallpaperTestStyle);window.$=id=>document.getElementById(id)''')

    try:
        js('document.querySelectorAll("dialog[open]").forEach(d=>d.close())')
        freeze()
        sequences = [
            ['lofi-midnight', 'forest-retreat', 'lofi-midnight'],
            ['forest-retreat', 'lofi-midnight', 'forest-retreat'],
            ['dark', 'lofi-midnight'], ['dark', 'forest-retreat'],
            ['lofi-midnight', 'dark', 'lofi-midnight'],
            ['forest-retreat', 'dark', 'forest-retreat'],
            ['lofi-midnight','kawaii-cafe','lofi-midnight'],
            ['forest-retreat','kawaii-cafe','forest-retreat'],
            ['kawaii-cafe','forest-retreat','lofi-midnight'],
            ['dark','kawaii-cafe'], ['kawaii-cafe','dark'],
            ['lofi-midnight','warriors-refuge','lofi-midnight'],
            ['forest-retreat','warriors-refuge','forest-retreat'],
            ['kawaii-cafe','warriors-refuge','kawaii-cafe'],
            ['dark','warriors-refuge','dark'],
            ['lunar-dreams','dark','lunar-dreams'],
            ['lunar-dreams','lofi-midnight','lunar-dreams'],
            ['lunar-dreams','forest-retreat','lunar-dreams'],
            ['lunar-dreams','kawaii-cafe','lunar-dreams'],
            ['lunar-dreams','warriors-refuge','lunar-dreams','cosmic-serenity'],
            ['quiet-library','dark','quiet-library'],
            ['quiet-library','cosmic-serenity','quiet-library'],
            ['quiet-library','lunar-dreams','quiet-library'],
            ['quiet-library','kawaii-cafe','quiet-library'],
            ['quiet-library','lofi-midnight','quiet-library'],
            ['underwater-sanctuary','dark','underwater-sanctuary'],
            ['underwater-sanctuary','quiet-library','underwater-sanctuary'],
            ['underwater-sanctuary','cosmic-serenity','underwater-sanctuary']]
        client.call('Network.enable')
        client.call('Network.setCacheDisabled', {'cacheDisabled': True})
        for width, height in [(1440, 1000), (390, 844)]:
            print(f'Checking decoded/composited wallpapers and switches at {width}px.', flush=True)
            mobile = width < 601
            client.call('Emulation.setDeviceMetricsOverride', dict(width=width, height=height, deviceScaleFactor=1, mobile=mobile))
            for sequence in sequences:
                for theme in sequence:
                    js(f'PomodoroThemes.setTheme({json.dumps(theme)})')
                    if theme != 'dark':
                        verify(theme, mobile)
                    else:
                        assert js('getComputedStyle(document.getElementById("immersiveEnvironment")).display') == 'none'
                        assert js('[...document.querySelectorAll("[data-environment-scene]")].every(n=>getComputedStyle(n).display==="none")')
            for theme in ['lofi-midnight', 'forest-retreat', 'kawaii-cafe', 'warriors-refuge', 'lunar-dreams', 'cosmic-serenity', 'underwater-sanctuary', 'quiet-library']:
                js(f'PomodoroThemes.setTheme({json.dumps(theme)})')
                client.reload()
                freeze()
                verify(theme, mobile)
                capture(f'wallpaper-switch-{theme}-{width}.png')
            # Pending image downloads must not change the final theme's bitmap.
            client.call('Network.emulateNetworkConditions', dict(offline=False, latency=150, downloadThroughput=500000, uploadThroughput=500000))
            for final in ['lofi-midnight', 'forest-retreat', 'kawaii-cafe', 'warriors-refuge', 'lunar-dreams', 'cosmic-serenity', 'underwater-sanctuary', 'quiet-library']:
                js('''for(let i=0;i<30;i++){
                  const themes=['lofi-midnight','forest-retreat','kawaii-cafe','warriors-refuge','lunar-dreams','cosmic-serenity','underwater-sanctuary','quiet-library'];
                  PomodoroThemes.setTheme(themes[i%8]);
                  getComputedStyle(document.querySelector(['.midnight-wallpaper','.forest-wallpaper','.kawaii-wallpaper','.warriors-wallpaper','.lunar-wallpaper','.cosmic-wallpaper','.underwater-wallpaper','.quiet-library-wallpaper'][i%8])).backgroundImage;
                  }
                  PomodoroThemes.setTheme(''' + json.dumps(final) + ')')
                verify(final, mobile)
            client.call('Network.emulateNetworkConditions', dict(offline=False, latency=0, downloadThroughput=-1, uploadThroughput=-1))
    finally:
        client.call('Network.setCacheDisabled', {'cacheDisabled': False})
        client.call('Network.emulateNetworkConditions', dict(offline=False, latency=0, downloadThroughput=-1, uploadThroughput=-1))
        client.call('Emulation.setDeviceMetricsOverride', viewport)
        js('localStorage.clear();Object.entries(' + json.dumps(saved) + ').forEach(([k,v])=>localStorage.setItem(k,v))')
        client.reload()
        js('window.$=id=>document.getElementById(id)')
    print('PASS: actual wallpaper HTTP/decode/composited pixels, both switching orders, minimalist round trips, reloads and rapid switches with delayed downloads on desktop/mobile.', flush=True)
