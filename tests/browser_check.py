"""UI regression checks using Chrome and Python's standard library only.

Run with Python 3. Screenshots and the isolated browser profile use a temp folder.
The test never reads or changes the user's browser data.
"""
import base64
import contextlib
import functools
import http.server
import json
import sys
import os
import re
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
import urllib.request


class CDP:
    """Small WebSocket client for Chrome's local debugging protocol."""

    def __init__(self, url):
        from urllib.parse import urlsplit
        target = urlsplit(url)
        self.socket = socket.create_connection((target.hostname, target.port), 10)
        # Small local CDP messages should not wait for TCP packet coalescing.
        self.socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.socket.settimeout(15)
        key = base64.b64encode(os.urandom(16)).decode()
        self.socket.sendall((f'GET {target.path} HTTP/1.1\r\nHost: {target.netloc}\r\n'
                             f'Upgrade: websocket\r\nConnection: Upgrade\r\n'
                             f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        response = b''
        while not response.endswith(b'\r\n\r\n'):
            response += self.socket.recv(1)
        assert b'101' in response, response
        self.sequence = 0

    def read(self, count):
        data = b''
        while len(data) < count:
            chunk = self.socket.recv(count - len(data))
            if not chunk:
                raise ConnectionError('Chrome closed its debugging connection')
            data += chunk
        return data

    def call(self, method, params=None):
        self.sequence += 1
        payload = json.dumps(dict(id=self.sequence, method=method, params=params or {})).encode()
        size = len(payload)
        if size < 126:
            header = bytes([129, 128 | size])
        elif size <= 65535:
            header = bytes([129, 254]) + struct.pack('!H', size)
        else:
            header = bytes([129, 255]) + struct.pack('!Q', size)
        mask = os.urandom(4)
        self.socket.sendall(header + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))
        while True:
            first, second = self.read(2)
            length = second & 127
            if length == 126:
                length = struct.unpack('!H', self.read(2))[0]
            elif length == 127:
                length = struct.unpack('!Q', self.read(8))[0]
            message = json.loads(self.read(length))
            if message.get('id') == self.sequence:
                assert 'error' not in message, message
                return message.get('result', {})

    def js(self, expression):
        result = self.call('Runtime.evaluate', dict(expression=expression, returnByValue=True))
        assert 'exceptionDetails' not in result, result
        return result['result'].get('value')

    def navigate(self, url=None):
        """Wait for a new, initialized application document, not a fixed delay."""
        self.js('window.uiNavigationPending=true')
        if url is None:
            self.call('Page.reload')
        else:
            self.call('Page.navigate', {'url':url})
        for _ in range(200):
            if self.js('!window.uiNavigationPending && document.readyState==="complete" && !!window.PomodoroTimer'):
                return
            time.sleep(.05)
        raise AssertionError(('Application navigation did not finish', self.js('({ready:document.readyState,theme:document.documentElement.dataset.theme,errors:window.uiErrors,timer:!!window.PomodoroTimer,url:location.href})')))

    def reload(self):
        self.navigate()


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root / "tests"))
    # Catch missing dictionary entries instead of silently accepting fallback text.
    catalogs = (root / 'js/i18n.js').read_text(encoding='utf-8')
    sections = re.split(r"    (?:'pt-BR'|en|es): \{", catalogs)[1:]
    keys = [set(re.findall(r"^      '([^']+)':", section, re.M)) for section in sections]
    assert len(keys) == 3 and keys[0] == keys[1] == keys[2], 'Incomplete translation dictionary'
    html = (root / 'index.html').read_text(encoding='utf-8')
    marked_keys = set(re.findall(r'data-i18n(?:-[\w-]+)?="([^"]+)"', html))
    assert marked_keys <= keys[0], f'Unknown HTML translation keys: {marked_keys - keys[0]}'
    chrome = shutil.which('chrome') or r'C:\Program Files\Google\Chrome\Application\chrome.exe'
    artifacts = Path(tempfile.mkdtemp(prefix='pomodoro-ui-', dir=os.environ.get('POMODORO_ARTIFACT_DIR')))
    print(f'Browser artifacts: {artifacts}', flush=True)
    handler = functools.partial(QuietHandler, directory=str(root))
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        debug_port = probe.getsockname()[1]
    process = subprocess.Popen([chrome, '--headless=new', '--disable-gpu', '--no-first-run',
                                '--no-default-browser-check', '--disable-extensions',
                                f'--user-data-dir={artifacts / "profile"}',
                                f'--remote-debugging-port={debug_port}', 'about:blank'],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    client = None
    try:
        for attempt in range(100):
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{debug_port}/json', timeout=1) as response:
                    pages = json.load(response)
                if pages:
                    break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError('Chrome debugging did not start')
        client = CDP(next(p for p in pages if p['type'] == 'page')['webSocketDebuggerUrl'])
        client.call('Page.enable')
        # Deterministic time lets us check full cycles without waiting 25 minutes.
        client.call('Page.addScriptToEvaluateOnNewDocument', {'source': '''
          window.uiErrors = [];
          addEventListener('error', e => uiErrors.push(e.message));
          addEventListener('unhandledrejection', e => uiErrors.push(String(e.reason)));
          window.uiThemeBeforeStyles = null;
          new MutationObserver(() => {
            if (uiThemeBeforeStyles === null && document.querySelector('link[rel="stylesheet"]')) {
              window.uiThemeBeforeStyles = document.documentElement.dataset.theme;
            }
          }).observe(document, { childList: true, subtree: true });
          const browserLanguage = new URLSearchParams(location.search).get('browserLanguage') || 'en-US';
          Object.defineProperty(navigator, 'language', { value: browserLanguage });
          Object.defineProperty(navigator, 'languages', { value: [browserLanguage] });
          window.uiNow = 0;
          window.uiEpoch = Date.now();
          Date.now = () => uiEpoch + uiNow;
          Object.defineProperty(performance, 'now', { value: () => uiNow });
          window.setInterval = fn => { window.uiTick = () => { uiNow += 1000; fn(); }; return 1; };
          window.clearInterval = () => { window.uiTick = null; };
          window.uiNotifications = 0;
          window.uiMessages = [];
          window.uiAudioContexts = 0;
          const NativeAudioContext = window.AudioContext;
          window.AudioContext = class extends NativeAudioContext {
            constructor() { super(); window.uiAudioContexts++; }
          };
          window.Notification = class {
            static permission = 'granted';
            constructor(title, options) { window.uiNotifications++; window.uiMessages.push({ title, ...options }); }
          };
        '''})
        client.call('Emulation.setDeviceMetricsOverride', dict(width=1440, height=1000, deviceScaleFactor=1, mobile=False))
        client.navigate(f'http://127.0.0.1:{server.server_port}/index.html')
        for _ in range(100):
            if client.js('document.readyState === "complete" && !!document.getElementById("timeDisplay")'):
                break
            time.sleep(.05)
        client.js('window.$ = id => document.getElementById(id)')
        assert client.js('$("timeDisplay").textContent') == '25:00'
        client.js('PomodoroThemes.setTheme("dark")')

        def capture(name):
            # Let theme transitions settle before checking the final appearance.
            time.sleep(.35)
            # Full-page capture can resize the viewport and scroll a focused
            # modal back to its selected radio. Preserve modal scroll positions.
            modal_open = client.js('!!document.querySelector("dialog[open]") || !document.getElementById("settingsOverlay").classList.contains("hidden")')
            image = client.call('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': not modal_open})
            (artifacts / name).write_bytes(base64.b64decode(image['data']))

        capture('desktop-dark.png')
        # Rerun failed/remaining feature modules without repeating already-passed
        # core and wallpaper checks. Each module retains all of its assertions.
        selected_checks = os.environ.get('POMODORO_CHECKS')
        if selected_checks:
            import importlib
            available = {'themes_check','timer_colors_check','immersive_check','wallpaper_switch_check','underwater_check',
                         'forest_check','kawaii_check','warriors_check','lunar_check',
                         'cosmic_check','quiet_library_check','analytics_check','methods_check','recommendations_check'}
            for module_name in selected_checks.split(','):
                if module_name not in available:
                    raise ValueError(f'Unknown regression module: {module_name}')
                importlib.import_module(module_name).run(client,capture)
            print(f'PASS: requested regression modules. Screenshots: {artifacts}', flush=True)
            return
        if os.environ.get('POMODORO_COSMIC_ONLY') == '1':
            from cosmic_check import run as run_cosmic
            run_cosmic(client,capture)
            print(f'Screenshots: {artifacts}')
            return
        if os.environ.get('POMODORO_LUNAR_ONLY') == '1':
            from lunar_check import run as run_lunar
            run_lunar(client,capture)
            print(f'Screenshots: {artifacts}')
            return
        if os.environ.get('POMODORO_WARRIORS_ONLY') == '1':
            from warriors_check import run as run_warriors
            run_warriors(client,capture)
            print(f'Screenshots: {artifacts}')
            return
        if os.environ.get('POMODORO_KAWAII_ONLY') == '1':
            from kawaii_check import run as run_kawaii
            run_kawaii(client,capture)
            print(f'Screenshots: {artifacts}')
            return
        if os.environ.get('POMODORO_QUIET_LIBRARY_ONLY') == '1':
            from quiet_library_check import run as run_quiet_library
            run_quiet_library(client,capture)
            print(f'Screenshots: {artifacts}')
            return
        from wallpaper_switch_check import run as run_wallpaper_switch
        run_wallpaper_switch(client, capture)
        from underwater_check import run as run_underwater
        run_underwater(client, capture)
        if os.environ.get('POMODORO_WALLPAPER_ONLY') == '1':
            print(f'Screenshots: {artifacts}')
            return
        if os.environ.get('POMODORO_GLASS_CAPTURE'):
            from glass_capture import run as run_glass_capture
            run_glass_capture(client,capture)
            return
        if os.environ.get('POMODORO_FOREST_ONLY') == '1':
            from forest_check import run as run_forest
            run_forest(client,capture)
            print(f'Screenshots: {artifacts}')
            return
        if os.environ.get('POMODORO_IMMERSIVE_ONLY') == '1':
            from immersive_check import run as run_immersive
            run_immersive(client,capture)
            print(f'Screenshots: {artifacts}')
            return
        if os.environ.get('POMODORO_TIMER_COLORS_ONLY') == '1':
            from timer_colors_check import run as run_timer_colors
            run_timer_colors(client,capture)
            print(f'Screenshots: {artifacts}')
            return
        if os.environ.get('POMODORO_THEMES_ONLY') == '1':
            from themes_check import run as run_themes
            run_themes(client,capture)
            print(f'Screenshots: {artifacts}')
            return
        if os.environ.get('POMODORO_RECOMMENDATIONS_ONLY') == '1':
            from recommendations_check import run as run_recommendations
            run_recommendations(client,capture)
            print(f'Screenshots: {artifacts}')
            return
        if os.environ.get('POMODORO_METHODS_ONLY') == '1':
            from methods_check import run as run_methods
            run_methods(client,capture)
            print(f'Screenshots: {artifacts}')
            return
        if os.environ.get('POMODORO_ANALYTICS_ONLY') == '1':
            from analytics_check import run as run_analytics
            run_analytics(client,capture)
            print(f'Screenshots: {artifacts}')
            return
        client.js('$("startPauseBtn").click(); uiTick()')
        assert client.js('$("timeDisplay").textContent') == '24:59'
        assert client.js('document.documentElement.dataset.running') == 'true'
        client.js('$("startPauseBtn").click()')
        assert client.js('$("sessionStatus").textContent') == 'Session paused'
        client.js('$("resetBtn").click()')
        assert client.js('$("timeDisplay").textContent') == '25:00'
        for mode, duration in [('short', '05:00'), ('long', '15:00'), ('focus', '25:00')]:
            client.js(f'document.querySelector(\'[data-mode="{mode}"]\').click()')
            assert client.js('$("timeDisplay").textContent') == duration
        client.js('$("skipBtn").click()')
        assert client.js('document.querySelector(".mode-btn.active").dataset.mode') == 'short'
        client.js('$("skipBtn").click(); $("settingsBtn").click()')
        assert client.js('document.activeElement.id') == 'closeSettingsBtn'
        assert client.js('document.querySelector(".app").inert')
        client.call('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Tab', 'code': 'Tab', 'windowsVirtualKeyCode': 9, 'modifiers': 8})
        assert client.js('document.activeElement.id') == 'saveSettingsBtn'
        client.call('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Tab', 'code': 'Tab', 'windowsVirtualKeyCode': 9})
        assert client.js('document.activeElement.id') == 'closeSettingsBtn'
        client.js('$("focusInput").value=1; $("shortInput").value=1; $("longInput").value=1; $("cyclesInput").value=2; $("autoStartInput").checked=true; $("soundInput").checked=false; $("saveSettingsBtn").click()')
        assert client.js('$("timeDisplay").textContent') == '01:00'
        assert not client.js('document.querySelector(".app").inert')
        client.js('$("startPauseBtn").click(); for(let i=0;i<60;i++) uiTick()')
        assert client.js('$("pomodoroCount").textContent') == '1'
        assert client.js('document.querySelector(".mode-btn.active").dataset.mode') == 'short'
        assert client.js('document.documentElement.dataset.running') == 'true'
        client.js('for(let i=0;i<120;i++) uiTick()')
        assert client.js('$("pomodoroCount").textContent') == '2'
        assert client.js('document.querySelector(".mode-btn.active").dataset.mode') == 'long'
        assert client.js('uiNotifications') == 3
        assert client.js('uiAudioContexts') == 0
        client.js('$("startPauseBtn").click(); $("taskInput").value="Prepare presentation"; $("taskForm").requestSubmit()')
        assert client.js('document.querySelectorAll(".task-item").length') == 1
        client.js('document.querySelector(".task-item input").click()')
        assert client.js('document.querySelector(".task-item").classList.contains("done")')
        client.js('$("taskInput").value="A".repeat(120); $("taskForm").requestSubmit()')
        for width, height in [(1440, 1000), (810, 900), (768, 1024), (390, 844), (320, 568), (280, 640), (844, 390)]:
            client.call('Emulation.setDeviceMetricsOverride', dict(width=width, height=height, deviceScaleFactor=1, mobile=False))
            assert client.js('document.documentElement.scrollWidth <= innerWidth'), f'Overflow at {width}'
            assert client.js('$("startPauseBtn").getBoundingClientRect().width >= 100')
            client.js('$("settingsBtn").click()')
            assert client.js('document.querySelector(".settings-panel").getBoundingClientRect().top >= 0')
            assert client.js('document.querySelector(".settings-panel").getBoundingClientRect().bottom <= innerHeight')
            client.js('$("saveSettingsBtn").scrollIntoView()')
            assert client.js('$("saveSettingsBtn").getBoundingClientRect().bottom <= innerHeight')
            client.js('$("closeSettingsBtn").click()')
        client.call('Emulation.setDeviceMetricsOverride', dict(width=390, height=844, deviceScaleFactor=1, mobile=False))
        capture('mobile-dark.png')
        client.js('$("themeBtn").click(); document.querySelector("#appearanceOptions input[value=light]").click(); $("appearanceClose").click()')
        assert client.js('localStorage.getItem("pomodoro.theme.v1")') == 'light'
        capture('mobile-light.png')
        client.reload()
        time.sleep(.3)
        assert client.js('document.documentElement.dataset.theme') == 'light'
        assert client.js('document.querySelectorAll(".task-item").length') == 2
        assert client.js('document.querySelector(".task-item").classList.contains("done")')
        assert client.js('document.getElementById("pomodoroCount").textContent') == '2'
        assert client.js('document.getElementById("timeDisplay").textContent') == '01:00'
        client.js('document.querySelector(".task-delete").click()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1")).length') == 1
        client.call('Emulation.setDeviceMetricsOverride', dict(width=1440, height=1000, deviceScaleFactor=1, mobile=False))
        capture('desktop-light.png')
        client.js('document.getElementById("settingsBtn").click()')
        client.call('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Escape', 'code': 'Escape', 'windowsVirtualKeyCode': 27})
        assert client.js('document.getElementById("settingsOverlay").classList.contains("hidden")')

        # Language changes must preserve the running session, DOM and unsaved edits.
        client.js('window.$ = id => document.getElementById(id); window.noReload = {}; window.marker = noReload; $("taskInput").value="Estudar — Study — Estudiar <b>literal</b>"; $("taskForm").requestSubmit(); $("taskInput").value="Unsaved task"; $("startPauseBtn").click(); uiTick(); $("settingsBtn").click(); $("focusInput").value=37; document.querySelector(".language-picker summary").click()')
        saved = client.js('Object.fromEntries(["pomodoro.settings.v1", "pomodoro.tasks.v1", "pomodoro.state.v1", "pomodoro.theme.v1"].map(key => [key, localStorage.getItem(key)]))')
        clock = client.js('$("timeDisplay").textContent')
        progress = client.js('$("ringFg").style.strokeDashoffset')
        client.js('window.originalTaskNode = document.querySelector(".task-item")')
        expected = {
            'pt-BR': ('Iniciar', 'Pausar', 'Sessão em andamento', 'Sessão pausada', 'Hora de focar', 'Suas tarefas', 'Reiniciar sessão', 'Sessão de foco concluída', 'Hora de fazer uma pausa 🎉'),
            'en': ('Start', 'Pause', 'Session in progress', 'Session paused', 'Focus time', 'Your tasks', 'Reset session', 'Focus time finished', 'Time for a break 🎉'),
            'es': ('Iniciar', 'Pausar', 'Sesión en curso', 'Sesión en pausa', 'Hora de concentrarse', 'Tus tareas', 'Reiniciar sesión', 'Sesión de concentración finalizada', 'Hora de descansar 🎉'),
        }
        for locale, labels in expected.items():
            client.js(f'PomodoroThemes.setTheme({json.dumps(saved["pomodoro.theme.v1"])})')
            client.js(f'document.querySelector(\'[data-language="{locale}"]\').click()')
            assert client.js('document.documentElement.lang') == locale
            assert client.js('localStorage.getItem("pomodoro.language.v1")') == locale
            assert client.js('document.querySelector("[data-language][aria-pressed=true]").dataset.language') == locale
            assert client.js('document.querySelectorAll("[data-language][aria-pressed=true]").length') == 1
            assert client.js('noReload === marker && originalTaskNode === document.querySelector(".task-item")')
            assert client.js('$("timeDisplay").textContent') == clock
            assert client.js('$("ringFg").style.strokeDashoffset') == progress
            assert client.js('$("startPauseBtn").textContent') == labels[1]
            assert client.js('$("sessionStatus").textContent') == labels[2]
            assert client.js('$("sessionLabel").textContent') == labels[4]
            assert labels[4] in client.js('document.title')
            assert client.js('$("tasksHeading").textContent') == labels[5]
            assert client.js('$("resetBtn").title') == labels[6]
            assert client.js('$("focusInput").value') == '37'
            assert client.js('$("taskInput").value') == 'Unsaved task'
            assert client.js('document.querySelectorAll(".task-text")[1].textContent') == 'Estudar — Study — Estudiar <b>literal</b>'
            assert client.js('document.querySelectorAll(".task-item input")[1].getAttribute("aria-label")').endswith('Estudar — Study — Estudiar <b>literal</b>')
            assert client.js('Object.fromEntries(Object.keys(' + json.dumps(saved) + ').map(key => [key, localStorage.getItem(key)]))') == saved
            assert client.js('Array.from(document.querySelectorAll("[data-i18n]")).every(node => node.textContent === PomodoroI18n.t(node.dataset.i18n))')
            for attribute in ['aria-label', 'title', 'placeholder', 'content']:
                assert client.js(f'Array.from(document.querySelectorAll("[data-i18n-{attribute}]")).every(node => node.getAttribute("{attribute}") === PomodoroI18n.t(node.getAttribute("data-i18n-{attribute}")))')

            # Verify all translated strings in both themes and at narrow/landscape sizes.
            for theme in ['dark', 'light', 'midnight', 'graphite', 'lavender', 'sage', 'coffee', 'ocean', 'ivory', 'rosewood', 'lofi-midnight', 'forest-retreat', 'kawaii-cafe', 'warriors-refuge', 'lunar-dreams', 'cosmic-serenity', 'underwater-sanctuary', 'quiet-library']:
                client.js(f'PomodoroThemes.setTheme("{theme}")')
                for width, height in [(1440, 1000), (810, 900), (390, 844), (320, 568), (280, 640), (844, 390)]:
                    client.call('Emulation.setDeviceMetricsOverride', dict(width=width, height=height, deviceScaleFactor=1, mobile=False))
                    assert client.js('document.documentElement.scrollWidth <= document.documentElement.clientWidth'), f'{locale}: page overflow at {width}'
                    assert client.js('document.querySelector(".settings-panel").scrollWidth <= document.querySelector(".settings-panel").clientWidth'), f'{locale}: dialog overflow at {width}'
                    assert client.js('Array.from(document.querySelectorAll(".mode-btn, .language-option, .theme-option, .language-summary, .settings-header h2, .brand h1")).every(node => node.scrollWidth <= node.clientWidth + 1)'), f'{locale}: clipped text at {width}'
                    assert client.js('document.querySelector(".brand").getBoundingClientRect().right <= document.querySelector(".header-actions").getBoundingClientRect().left'), f'{locale}: overlapping header at {width}'
                    assert client.js('document.querySelector(".header-actions").getBoundingClientRect().right <= document.querySelector(".header").getBoundingClientRect().right + 1'), f'{locale}: overflowing header at {width}'
                    assert client.js('Array.from(document.querySelectorAll(".panel-heading")).every(row => { const items = Array.from(row.children).filter(node => node.getClientRects().length); return items.length < 2 || items[0].getBoundingClientRect().right <= items[1].getBoundingClientRect().left; })'), f'{locale}: overlapping panel labels at {width}'
                    client.js('$("closeSettingsBtn").click()')
                    assert client.js('document.documentElement.scrollWidth <= document.documentElement.clientWidth'), f'{locale}: page overflow with dialog closed at {width}'
                    assert client.js('document.querySelector(".header-actions").getBoundingClientRect().right <= document.querySelector(".header").getBoundingClientRect().right + 1'), f'{locale}: header overflow with dialog closed at {width}'
                    client.js('$("settingsBtn").click(); $("focusInput").value=37')
                client.call('Emulation.setDeviceMetricsOverride', dict(width=390, height=844, deviceScaleFactor=1, mobile=False))
                client.js('document.querySelector(".language-picker").scrollIntoView({block:"center"})')
                capture(f'language-{locale}-{theme}.png')
            client.js('$("closeSettingsBtn").click(); scrollTo(0, 0)')
            capture(f'page-{locale}-mobile.png')
            client.js('$("settingsBtn").click()')
            client.js('$("closeSettingsBtn").click(); $("startPauseBtn").click()')
            assert client.js('$("sessionStatus").textContent') == labels[3]
            assert client.js('$("startPauseBtn").textContent') == labels[0]
            client.js('$("startPauseBtn").click(); $("settingsBtn").click(); $("focusInput").value=37')

        # Finish a session in each language and check notification text, counters,
        # new tasks, and paused/ready states after changing locale.
        client.js('$("closeSettingsBtn").click()')
        for locale, labels in expected.items():
            client.js(f'PomodoroThemes.setTheme({json.dumps(saved["pomodoro.theme.v1"])})')
            client.js(f'PomodoroI18n.setLanguage("{locale}"); $("resetBtn").click(); document.querySelector(\'[data-mode="focus"]\').click(); $("startPauseBtn").click(); for(let i=0;i<60;i++) uiTick()')
            assert client.js('uiMessages[uiMessages.length - 1].title') == labels[7]
            assert client.js('uiMessages[uiMessages.length - 1].body') == labels[8]
            client.js('$("startPauseBtn").click()')
            count = client.js('$("pomodoroCount").textContent')
            client.reload()
            time.sleep(.5)
            client.js('window.$ = id => document.getElementById(id)')
            assert client.js('document.documentElement.lang') == locale
            assert client.js('$("pomodoroCount").textContent') == count
            assert client.js('document.querySelectorAll(".task-item").length') == 2
            assert client.js('$("startPauseBtn").textContent') == labels[0]
            assert client.js('uiErrors') == []

        # Storage failures should apply the language and report a translated error.
        client.js('window.nativeSetItem = Storage.prototype.setItem; Storage.prototype.setItem = function(key, value) { if(key === "pomodoro.language.v1") throw new Error("Blocked for test"); return nativeSetItem.call(this, key, value); }; PomodoroI18n.setLanguage("pt-BR")')
        assert client.js('document.documentElement.lang') == 'pt-BR'
        assert not client.js('$("languageError").hidden')
        assert 'não foi possível salvar' in client.js('$("languageError").textContent')
        client.js('Storage.prototype.setItem = nativeSetItem; PomodoroI18n.setLanguage("en")')
        assert client.js('$("languageError").hidden')

        # No preference: primary browser language, regional variants, or pt-BR fallback.
        for browser, locale in [('pt-PT', 'pt-BR'), ('en-GB', 'en'), ('es-MX', 'es'), ('fr-FR', 'pt-BR')]:
            client.js('localStorage.removeItem("pomodoro.language.v1")')
            client.navigate(f'http://127.0.0.1:{server.server_port}/index.html?browserLanguage={browser}')
            time.sleep(.5)
            client.js('window.$ = id => document.getElementById(id)')
            assert client.js('document.documentElement.lang') == locale
            assert client.js('document.querySelectorAll(".task-item").length') == 2
            assert client.js('uiErrors') == []
        client.js('localStorage.setItem("pomodoro.language.v1", "invalid"); location.reload()')
        time.sleep(.5)
        assert client.js('document.documentElement.lang') == 'pt-BR'
        # Checkbox labels describe the next action, including after language
        # changes and reloads. Keep user text and all other task fields intact.
        task_labels = {
            'pt-BR': ('Marcar tarefa como concluída: ', 'Marcar tarefa como pendente: '),
            'en': ('Mark task as completed: ', 'Mark task as incomplete: '),
            'es': ('Marcar tarea como completada: ', 'Marcar tarea como pendiente: '),
        }
        client.js('window.$ = id => document.getElementById(id)')
        original_tasks = client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))')
        original_text = original_tasks[1]['text']
        for locale, actions in task_labels.items():
            client.js(f'PomodoroI18n.setLanguage("{locale}")')
            if locale == 'es':
                assert client.js('document.querySelector("[data-mode=focus]").textContent') == 'Concentración'
                assert client.js('document.querySelector(".side-note").textContent') == 'Concentrarse requiere práctica; no se trata de llegar a una meta.'
            for done in [True, False]:
                assert client.js('document.querySelectorAll(".task-item input")[1].checked') is not done
                assert client.js('document.querySelectorAll(".task-item input")[1].getAttribute("aria-label")') == actions[0 if done else 1] + original_text
                client.js('document.querySelectorAll(".task-item input")[1].click()')
                assert client.js('document.querySelectorAll(".task-item input")[1].getAttribute("aria-label")') == actions[1 if done else 0] + original_text
                # Updating the locale must also translate an already rendered
                # checkbox without replacing task DOM or changing its state.
                client.js('window.existingCheckbox = document.querySelectorAll(".task-item input")[1]')
                for next_locale, next_actions in task_labels.items():
                    client.js(f'PomodoroI18n.setLanguage("{next_locale}")')
                    assert client.js('existingCheckbox === document.querySelectorAll(".task-item input")[1]')
                    assert client.js('existingCheckbox.checked') is done
                    assert client.js('existingCheckbox.getAttribute("aria-label")') == next_actions[1 if done else 0] + original_text
                client.js(f'PomodoroI18n.setLanguage("{locale}")')
                assert client.js('uiErrors') == []
                client.reload()
                time.sleep(.5)
                assert client.js('document.documentElement.lang') == locale
                assert client.js('document.querySelectorAll(".task-item input")[1].checked') is done
                assert client.js('document.querySelectorAll(".task-item input")[1].getAttribute("aria-label")') == actions[1 if done else 0] + original_text
                assert client.js('document.querySelectorAll(".task-text")[1].textContent') == original_text
                saved_tasks = client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))')
                expected_tasks = [dict(task) for task in original_tasks]
                expected_tasks[1]['done'] = done
                assert saved_tasks == expected_tasks
                assert client.js('uiErrors') == []
        # Empty-state text is also dynamic, and task deletion still persists.
        client.js('window.$ = id => document.getElementById(id); document.querySelectorAll(".task-delete").forEach(button => button.click())')
        for locale in expected:
            client.js(f'PomodoroI18n.setLanguage("{locale}")')
            assert client.js('document.querySelector(".task-empty").textContent === PomodoroI18n.t("tasks.empty")')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1")).length') == 0

        client.js('document.getElementById("settingsBtn").click(); document.getElementById("soundInput").checked=true; document.getElementById("autoStartInput").checked=false; document.getElementById("saveSettingsBtn").click(); document.getElementById("startPauseBtn").click(); for(let i=0;i<60;i++) uiTick()')
        assert client.js('uiAudioContexts') == 1
        assert client.js('document.documentElement.dataset.running') == 'false'
        assert client.js('uiErrors') == [], client.js('uiErrors')

        # Both theme controls share the registry/controller and preserve session
        # state, data and drafts. Changing the language only translates labels.
        assert client.js('PomodoroThemes.themes.map(theme => theme.id)') == ['dark', 'light', 'midnight', 'graphite', 'lavender', 'sage', 'coffee', 'ocean', 'ivory', 'rosewood', 'lofi-midnight', 'forest-retreat', 'kawaii-cafe', 'warriors-refuge', 'lunar-dreams', 'cosmic-serenity', 'underwater-sanctuary', 'quiet-library']
        client.js('window.$ = id => document.getElementById(id); PomodoroThemes.setTheme("dark"); $("taskInput").value="Unsaved task"; $("startPauseBtn").click(); uiTick(); window.themeMarker = {}; window.themeSentinel = themeMarker; $("settingsBtn").click(); $("focusInput").value=53')
        theme_clock = client.js('$("timeDisplay").textContent')
        preserved = client.js('Object.fromEntries(["pomodoro.settings.v1", "pomodoro.tasks.v1", "pomodoro.state.v1"].map(key => [key, localStorage.getItem(key)]))')
        theme_names = {'pt-BR': ['Escuro', 'Claro'], 'en': ['Dark', 'Light'], 'es': ['Oscuro', 'Claro']}
        for locale, names in theme_names.items():
            before = client.js('PomodoroThemes.getTheme()')
            client.js(f'PomodoroI18n.setLanguage("{locale}")')
            assert client.js('PomodoroThemes.getTheme()') == before
            assert client.js('Array.from(document.querySelectorAll(".theme-option .theme-name")).slice(0,2).map(node => node.textContent)') == names
            for theme in ['dark', 'light', 'midnight', 'graphite', 'lavender', 'sage', 'coffee', 'ocean', 'ivory', 'rosewood', 'lofi-midnight', 'forest-retreat', 'kawaii-cafe', 'warriors-refuge', 'lunar-dreams', 'cosmic-serenity', 'underwater-sanctuary', 'quiet-library']:
                client.js(f'document.querySelector(\'#themeOptions input[value="{theme}"]\').click()')
                assert client.js('document.documentElement.dataset.theme') == theme
                assert client.js('PomodoroThemes.getTheme()') == theme
                assert client.js('localStorage.getItem("pomodoro.theme.v1")') == theme
                assert client.js('document.querySelector("#themeOptions input:checked").value') == theme
                assert client.js('document.querySelectorAll(".theme-option.is-selected").length') == 1
                assert client.js('document.querySelector(".theme-option.is-selected input").value') == theme
                assert client.js('document.documentElement.lang') == locale
                assert client.js('localStorage.getItem("pomodoro.language.v1")') == locale
                assert client.js('$("themeBtn").title') == client.js(f'PomodoroI18n.t("appearance.open")')
                assert client.js('$("themeBtn").getAttribute("aria-label") === $("themeBtn").title')
                assert client.js('$("timeDisplay").textContent') == theme_clock
                assert client.js('document.documentElement.dataset.running') == 'true'
                assert client.js('themeMarker === themeSentinel')
                assert client.js('$("focusInput").value') == '53'
                assert client.js('$("taskInput").value') == 'Unsaved task'
                assert client.js('Object.fromEntries(Object.keys(' + json.dumps(preserved) + ').map(key => [key, localStorage.getItem(key)]))') == preserved
            client.js('document.querySelector(".appearance-group").scrollIntoView({block:"center"})')
            capture(f'appearance-{locale}-light.png')
            # The existing header button must update the new selector too.
            client.js('$("closeSettingsBtn").click(); $("themeBtn").click(); document.querySelector("#appearanceOptions input[value=dark]").click(); $("appearanceClose").click(); $("settingsBtn").click(); $("focusInput").value=53')
            assert client.js('document.querySelector("#themeOptions input:checked").value') == 'dark'
            assert client.js('PomodoroThemes.getTheme()') == 'dark'
            assert client.js('document.documentElement.lang') == locale

        client.call('Emulation.setDeviceMetricsOverride', dict(width=1440, height=1000, deviceScaleFactor=1, mobile=False))
        client.js('document.querySelector(".appearance-group").scrollIntoView({block:"center"})')
        capture('appearance-desktop-dark.png')

        # Native radio keyboard interaction: arrows and Space.
        client.js('document.querySelector("#themeOptions input[value=dark]").focus()')
        client.call('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'ArrowRight', 'code': 'ArrowRight', 'windowsVirtualKeyCode': 39})
        assert client.js('PomodoroThemes.getTheme()') == 'light'
        client.call('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'ArrowLeft', 'code': 'ArrowLeft', 'windowsVirtualKeyCode': 37})
        assert client.js('PomodoroThemes.getTheme()') == 'dark'
        client.js('document.querySelector("#themeOptions input[value=light]").focus()')
        for kind in ['keyDown', 'keyUp']:
            client.call('Input.dispatchKeyEvent', {'type': kind, 'key': ' ', 'code': 'Space', 'windowsVirtualKeyCode': 32})
        assert client.js('PomodoroThemes.getTheme()') == 'light'
        assert not client.js('PomodoroThemes.setTheme("unregistered")')
        assert client.js('PomodoroThemes.getTheme()') == 'light'

        # A failed write must not prevent applying a theme or affect language.
        client.js('window.nativeThemeSet = Storage.prototype.setItem; Storage.prototype.setItem = function(key, value) { if(key === "pomodoro.theme.v1") throw new Error("Blocked for test"); return nativeThemeSet.call(this, key, value); }; PomodoroThemes.setTheme("dark")')
        assert client.js('document.documentElement.dataset.theme') == 'dark'
        assert not client.js('$("themeError").hidden')
        assert client.js('$("themeError").textContent === PomodoroI18n.t("appearance.error")')
        client.js('Storage.prototype.setItem = nativeThemeSet; PomodoroThemes.setTheme("dark")')
        assert client.js('$("themeError").hidden')
        client.js('$("closeSettingsBtn").click(); $("startPauseBtn").click()')

        # Legacy saved strings take priority over the opposite OS preference.
        # With no saved choice (or an invalid one), use the system preference.
        for saved_theme, system, expected_theme in [
            ('dark', 'light', 'dark'), ('light', 'dark', 'light'),
            (None, 'light', 'light'), (None, 'dark', 'dark'),
            ('unregistered', 'light', 'light'),
            ('{broken', 'dark', 'dark'),
            ('midnight', 'light', 'midnight'),
            ('graphite', 'light', 'graphite'),
            ('lavender', 'light', 'lavender'),
            ('sage', 'light', 'sage'),
            ('coffee', 'light', 'coffee'),
            ('ocean', 'light', 'ocean'),
            ('ivory', 'light', 'ivory'),
            ('rosewood', 'light', 'rosewood'),

        ]:
            if saved_theme is None:
                client.js('localStorage.removeItem("pomodoro.theme.v1")')
            else:
                client.js(f'localStorage.setItem("pomodoro.theme.v1", "{saved_theme}")')
            client.call('Emulation.setEmulatedMedia', {'features': [{'name': 'prefers-color-scheme', 'value': system}]})
            client.reload()
            time.sleep(.5)
            assert client.js('uiThemeBeforeStyles') == expected_theme
            assert client.js('document.documentElement.dataset.theme') == expected_theme
            assert client.js('PomodoroThemes.getTheme()') == expected_theme
            assert client.js('document.querySelector("#themeOptions input:checked").value') == expected_theme
            assert client.js('localStorage.getItem("pomodoro.theme.v1")') == saved_theme
            assert client.js('document.documentElement.lang') == 'es'
            assert client.js('uiErrors') == []

        # Advanced tasks: start with legacy data, exercising migration and validation.
        def reload_tasks(data):
            client.js('localStorage.setItem("pomodoro.tasks.v1",'+json.dumps(json.dumps(data))+'); localStorage.removeItem("pomodoro.tasks.preferences.v1")')
            client.reload()
            time.sleep(.3)
            client.js('window.$ = id => document.getElementById(id)')

        reload_tasks([{'id':'old','text':'Legacy','done':True}, None, {'text':''}, {'id':'old','text':'Second'}])
        migrated=client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))')
        assert len(migrated)==2 and migrated[0]['id']=='old' and migrated[0]['done']
        assert migrated[1]['id']!='old' and migrated[0]['estimatedPomodoros']==1
        assert migrated[0]['createdAt'] and migrated[0]['completedPomodoros']==0
        client.js('$("taskAdvanced").click()')
        assert client.js('$("taskDialog").open && document.activeElement.id === "taskTitle"')
        client.js('$("taskTitle").value="Alpha"; $("taskDescription").value="Keep <b>literal</b>"; $("taskPriority").value="high"; $("taskDue").value="2020-01-02"; $("taskCategory").value="Work"; $("taskEstimate").value=2; $("taskEditor").requestSubmit()')
        created=client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[2]')
        assert created['text']=='Alpha' and created['priority']=='high' and created['category']=='Work' and created['dueDate']=='2020-01-02'
        assert client.js('!!document.querySelector(".task-overdue") && !document.querySelector(".task-description b")')
        client.js('document.querySelectorAll(".task-edit")[2].click(); $("taskTitle").value="Alpha edited"; $("taskEditor").requestSubmit()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[2].id')==created['id']
        client.js('$("taskFilter").value="completed"; $("taskFilter").dispatchEvent(new Event("change"))')
        assert client.js('document.querySelectorAll(".task-item").length')==1
        client.js('$("taskFilter").value="pending"; $("taskFilter").dispatchEvent(new Event("change")); $("taskSort").value="priority"; $("taskSort").dispatchEvent(new Event("change"))')
        assert client.js('document.querySelector(".task-text").textContent')=='Alpha edited'
        for option in ['due','title','created']:
            client.js(f'$("taskSort").value="{option}"; $("taskSort").dispatchEvent(new Event("change"))')
            expected='Second' if option=='created' else 'Alpha edited'
            assert client.js('document.querySelector(".task-text").textContent')==expected
        client.js('$("taskFilter").value="all"; $("taskFilter").dispatchEvent(new Event("change")); document.querySelectorAll(".task-focus")[2].click()')
        assert client.js('$("activeTask").textContent.includes("Alpha edited")')
        # A session owns the selected ID across pause/resume and selection changes.
        client.js('$("settingsBtn").click(); $("focusInput").value=1; $("autoStartInput").checked=false; $("soundInput").checked=false; $("saveSettingsBtn").click(); document.querySelector("[data-mode=focus]").click(); $("startPauseBtn").click(); window.staleTick=uiTick; uiTick(); $("startPauseBtn").click(); document.querySelectorAll(".task-focus")[1].click(); $("startPauseBtn").click(); for(let i=0;i<59;i++)uiTick(); staleTick(); staleTick()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[2].completedPomodoros')==1
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[1].completedPomodoros')==0
        # Breaks, reset, skip, cancelled modes and deleted targets never earn progress.
        client.js('$("startPauseBtn").click(); for(let i=0;i<60;i++)uiTick(); $("startPauseBtn").click(); uiTick(); $("resetBtn").click(); staleTick(); $("startPauseBtn").click(); $("skipBtn").click(); document.querySelector("[data-mode=focus]").click(); $("startPauseBtn").click(); document.querySelector("[data-mode=short]").click()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[1].completedPomodoros')==0
        client.js('document.querySelector("[data-mode=focus]").click(); $("startPauseBtn").click(); document.querySelectorAll(".task-delete")[1].click(); document.querySelectorAll(".task-focus")[1].click(); for(let i=0;i<60;i++)uiTick()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[1].completedPomodoros')==1
        # Estimates are informational: exceeding them does not complete the task.
        client.js('document.querySelector("[data-mode=focus]").click(); $("startPauseBtn").click(); for(let i=0;i<60;i++)uiTick(); document.querySelector("[data-mode=focus]").click(); $("startPauseBtn").click(); for(let i=0;i<60;i++)uiTick()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[1].completedPomodoros')==3
        assert not client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[1].done')
        client.js('$("taskSort").value="priority"; $("taskSort").dispatchEvent(new Event("change")); $("taskFilter").value="pending"; $("taskFilter").dispatchEvent(new Event("change"))')
        client.reload(); time.sleep(.3)
        client.js('window.$ = id => document.getElementById(id)')
        assert client.js('$("taskFilter").value==="pending" && $("taskSort").value==="priority" && $("activeTask").textContent.includes("Alpha edited")')
        for locale in ['pt-BR','en','es']:
            for theme in ['dark', 'light', 'midnight', 'graphite', 'lavender', 'sage', 'coffee', 'ocean', 'ivory', 'rosewood', 'lofi-midnight', 'forest-retreat', 'kawaii-cafe', 'warriors-refuge', 'lunar-dreams', 'cosmic-serenity', 'underwater-sanctuary', 'quiet-library']:
                client.js(f'PomodoroI18n.setLanguage("{locale}"); PomodoroThemes.setTheme("{theme}"); $("taskAdvanced").focus(); $("taskAdvanced").click()')
                for width in [320,768,1440]:
                    client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=800,deviceScaleFactor=1,mobile=width==320))
                    assert client.js('document.documentElement.scrollWidth <= innerWidth && $("taskDialog").scrollWidth <= $("taskDialog").clientWidth')
                client.call('Input.dispatchKeyEvent',{'type':'keyDown','key':'Escape','code':'Escape','windowsVirtualKeyCode':27})
                time.sleep(.1)
                assert client.js('!$("taskDialog").open && document.activeElement.id==="taskAdvanced"')
        reload_tasks({'invalid':True})
        assert client.js('document.querySelectorAll(".task-item").length')==0
        client.js('localStorage.setItem("pomodoro.tasks.v1","{broken")')
        client.reload();time.sleep(.3)
        assert client.js('!!document.querySelector(".task-empty") && uiErrors.length===0')

        # Optional estimates are independent of Pomodoro counts and advanced edits.
        reload_tasks([{'id':'legacy-duration','text':'Legacy duration','done':False},
                      {'id':'invalid-duration','text':'Invalid duration','estimatedMinutes':-2},
                      {'id':'fraction-duration','text':'Fraction duration','estimatedMinutes':1.5}])
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1")).every(task=>task.estimatedMinutes===0)')
        assert client.js('$("quickDurationSelect").value')=='0'
        client.js('$("taskInput").value="Without estimate"; $("taskForm").requestSubmit()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[3].estimatedMinutes')==0
        for minutes in [15,25,30,45,60,90,120]:
            client.js(f'$("quickDurationSelect").value="{minutes}"; $("quickDurationSelect").dispatchEvent(new Event("change")); $("taskInput").value="Preset {minutes}"; $("taskForm").requestSubmit()')
            assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1")).at(-1).estimatedMinutes')==minutes
        assert client.js('$("pendingDuration").textContent.includes("6 h 25 min")')
        client.js('$("quickDurationSelect").value="custom"; $("quickDurationSelect").dispatchEvent(new Event("change")); $("quickDurationHours").value=1; $("quickDurationMinutes").value=40; $("taskInput").value="Custom"; $("taskForm").requestSubmit()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1")).at(-1).estimatedMinutes')==100
        client.js('$("quickDurationMinutes").value=60; $("taskInput").value="Invalid custom"; $("taskForm").requestSubmit()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1")).length')==12
        client.js('$("quickDurationMinutes").value=0; $("quickDurationHours").value=-1; $("taskForm").requestSubmit()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1")).length')==12
        # Duration editing stays inline and restores keyboard focus after saving.
        client.js('document.querySelectorAll(".task-duration")[11].click()')
        assert client.js('!$("taskDialog").open && document.activeElement.id==="editDurationSelect"')
        client.js('$("editDurationHours").value=2; $("editDurationMinutes").value=5; document.querySelector(".duration-inline").requestSubmit()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[11].estimatedMinutes')==125
        assert client.js('document.activeElement.classList.contains("task-duration")')
        assert client.js('$("pendingDuration").textContent.includes("8 h 30 min")')
        client.js('document.querySelectorAll(".task-item > input")[11].click()')
        assert client.js('$("pendingDuration").textContent.includes("6 h 25 min")')
        client.js('document.querySelectorAll(".task-item > input")[11].click()')
        assert client.js('$("pendingDuration").textContent.includes("8 h 30 min")')
        client.js('document.querySelectorAll(".task-edit")[11].click(); $("taskTitle").value="Custom renamed"; $("taskEditor").requestSubmit()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[11].estimatedMinutes')==125
        client.js('document.querySelectorAll(".task-duration")[11].click(); $("editDurationSelect").value="0"; $("editDurationSelect").dispatchEvent(new Event("change")); document.querySelector(".duration-inline").requestSubmit()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[11].estimatedMinutes')==0
        assert client.js('$("pendingDuration").textContent.includes("6 h 25 min")')
        client.js('document.querySelectorAll(".task-duration")[11].click(); $("editDurationSelect").value="30"; document.querySelector(".duration-cancel").click()')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[11].estimatedMinutes')==0
        client.js('document.querySelectorAll(".task-delete")[10].click()')
        assert client.js('$("pendingDuration").textContent.includes("4 h 25 min")')
        client.js('$("taskFilter").value="completed"; $("taskFilter").dispatchEvent(new Event("change"))')
        assert client.js('!!document.querySelector(".task-empty") && $("pendingDuration").textContent.includes("4 h 25 min")')
        client.reload(); time.sleep(.5)
        client.js('window.$ = id => document.getElementById(id); $("taskFilter").value="all"; $("taskFilter").dispatchEvent(new Event("change"))')
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[9].estimatedMinutes')==90
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[10].text')=='Custom renamed'
        for locale in ['pt-BR','en','es']:
            for theme in ['dark', 'light', 'midnight', 'graphite', 'lavender', 'sage', 'coffee', 'ocean', 'ivory', 'rosewood', 'lofi-midnight', 'forest-retreat', 'kawaii-cafe', 'warriors-refuge', 'lunar-dreams', 'cosmic-serenity', 'underwater-sanctuary', 'quiet-library']:
                client.js(f'PomodoroI18n.setLanguage("{locale}"); PomodoroThemes.setTheme("{theme}"); $("quickDurationSelect").value="custom"; $("quickDurationSelect").dispatchEvent(new Event("change")); document.querySelectorAll(".task-duration")[9].click()')
                assert client.js('$("quickDurationSelect").getAttribute("aria-label") === PomodoroI18n.t("duration.label")')
                assert client.js('$("quickDurationSelect").options[0].textContent === PomodoroI18n.t("duration.none")')
                assert client.js('$("pendingDuration").textContent === PomodoroI18n.t("duration.total",{duration:PomodoroI18n.t("duration.mixedFormat",{hours:4,minutes:25})})')
                for width in [320,375,768,1440]:
                    client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=800,deviceScaleFactor=1,mobile=width<400))
                    assert client.js('document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll(".duration-picker")].every(n=>n.getBoundingClientRect().right <= innerWidth)')
                # Live translation preserves the unsaved custom hours and minutes.
                client.js('$("editDurationHours").value=3; PomodoroI18n.setLanguage("en")')
                assert client.js('$("editDurationHours").value')=='3'
                client.call('Input.dispatchKeyEvent',{'type':'keyDown','key':'Escape','code':'Escape','windowsVirtualKeyCode':27})
                assert client.js('!document.querySelector(".duration-inline")')
        assert client.js('uiErrors')==[]

        # Incremental monotonic checkpoints: partial work survives every exit path.
        reload_tasks([{'id':'time-a','text':'Time A','estimatedMinutes':1},
                      {'id':'time-b','text':'Time B'},
                      {'id':'invalid-time','text':'Invalid time','actualFocusMs':-1}])
        client.js('PomodoroI18n.setLanguage("en"); $("settingsBtn").click(); $("focusInput").value=1; $("autoStartInput").checked=false; $("soundInput").checked=false; $("saveSettingsBtn").click(); document.querySelectorAll(".task-focus")[0].click()')
        def actual(index):
            return client.js(f'JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[{index}].actualFocusMs')
        assert actual(0)==0 and actual(2)==0
        client.js('$("startPauseBtn").click(); window.timeStale=uiTick; for(let i=0;i<20;i++)uiTick(); uiNow+=250; $("startPauseBtn").click()')
        assert actual(0)==20250
        client.js('timeStale(); uiNow+=60000; document.dispatchEvent(new Event("pomodoro:taskwillchange"))')
        assert actual(0)==20250
        client.js('$("startPauseBtn").click(); for(let i=0;i<10;i++)uiTick(); uiNow+=250; document.querySelectorAll(".task-focus")[1].click(); for(let i=0;i<5;i++)uiTick(); uiNow+=125; $("startPauseBtn").click()')
        assert actual(0)==30500 and actual(1)==5125
        client.js('$("startPauseBtn").click(); uiNow+=500; $("resetBtn").click()')
        assert actual(1)==5625
        assert client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[1].completedPomodoros')==0
        client.js('document.querySelector("[data-mode=short]").click(); $("startPauseBtn").click(); for(let i=0;i<5;i++)uiTick(); $("skipBtn").click(); $("startPauseBtn").click(); for(let i=0;i<10;i++)uiTick(); uiNow+=375; dispatchEvent(new Event("pagehide")); dispatchEvent(new Event("pagehide"))')
        assert actual(1)==16000
        assert client.js('document.documentElement.dataset.running')=='false'
        client.reload();time.sleep(.5)
        client.js('window.$ = id => document.getElementById(id); uiNow+=900000')
        assert actual(0)==30500 and actual(1)==16000
        # Count delayed active ticks, flush mode changes, and keep fractional work.
        client.js('$("startPauseBtn").click(); uiNow+=6000; uiTick(); uiNow+=250; document.querySelector("[data-mode=short]").click()')
        assert actual(1)==23250
        client.js('document.querySelector("[data-mode=focus]").click(); $("startPauseBtn").click(); uiNow+=125; dispatchEvent(new Event("beforeunload")); dispatchEvent(new Event("beforeunload")); $("resetBtn").click()')
        assert actual(1)==23375
        # Changing an estimate after focus began preserves its original baseline.
        client.js('document.querySelectorAll(".task-duration")[0].click(); $("editDurationSelect").value="custom"; $("editDurationSelect").dispatchEvent(new Event("change")); $("editDurationHours").value=0; $("editDurationMinutes").value=2; document.querySelector(".duration-inline").requestSubmit(); document.querySelectorAll(".task-edit")[0].click()')
        assert client.js('$("taskTimeDetails").textContent.includes("Original estimate: 1 min") && $("taskTimeDetails").textContent.includes("0.49 min less (49.17%)")')
        client.js('$("taskClose").click(); document.querySelectorAll(".task-item > input")[0].click()')
        assert client.js('document.querySelector(".task-time-comparison").classList.contains("time-under")')
        client.js('$("taskFilter").value="completed"; $("taskFilter").dispatchEvent(new Event("change"))')
        assert client.js('document.querySelector(".task-actual").textContent')=='Focused: 0.51 min'
        client.reload();time.sleep(.5)
        client.js('window.$ = id => document.getElementById(id)')
        assert client.js('document.querySelector(".task-time-comparison").textContent')=='0.49 min less (49.17%)'
        # Exact/under/over math and unestimated work, in all locales and both themes.
        reload_tasks([{'id':'under','text':'Under','estimatedMinutes':1,'actualFocusMs':30000,'done':True},
                      {'id':'exact','text':'Exact','estimatedMinutes':1,'actualFocusMs':60000,'done':True},
                      {'id':'over','text':'Over','estimatedMinutes':1,'actualFocusMs':90000,'done':True},
                      {'id':'none','text':'No estimate','actualFocusMs':60000}])
        assert client.js('document.querySelectorAll(".task-time-comparison").length')==3
        assert client.js('document.querySelectorAll(".task-time-progress").length')==0
        for locale in ['pt-BR','en','es']:
            for theme in ['dark', 'light', 'midnight', 'graphite', 'lavender', 'sage', 'coffee', 'ocean', 'ivory', 'rosewood', 'lofi-midnight', 'forest-retreat', 'kawaii-cafe', 'warriors-refuge', 'lunar-dreams', 'cosmic-serenity', 'underwater-sanctuary', 'quiet-library']:
                client.js(f'PomodoroI18n.setLanguage("{locale}"); PomodoroThemes.setTheme("{theme}")')
                half='0.5' if locale=='en' else '0,5'
                assert client.js('document.querySelector(".time-under.task-time-comparison").textContent')==client.js(f'PomodoroI18n.t("tracking.under",{{minutes:"{half}",percent:50}})')
                assert client.js('document.querySelector(".time-over.task-time-comparison").textContent')==client.js(f'PomodoroI18n.t("tracking.over",{{minutes:"{half}",percent:50}})')
                assert client.js('document.querySelector(".time-exact.task-time-comparison").textContent === PomodoroI18n.t("tracking.exact")')
                for index in [0,1,2,3]:
                    client.js(f'document.querySelectorAll(".task-edit")[{index}].click()')
                    assert client.js('$("taskTimeDetails").querySelectorAll("p").length')==(2 if index==3 else 4)
                    for width in [320,768,1440]:
                        client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=800,deviceScaleFactor=1,mobile=width==320))
                        assert client.js('document.documentElement.scrollWidth<=innerWidth && $("taskDialog").scrollWidth<=$("taskDialog").clientWidth')
                    client.js('$("taskClose").click()')
        # Reopening preserves history; new full sessions add exactly 60 seconds.
        client.js('document.querySelectorAll(".task-item > input")[2].click(); document.querySelectorAll(".task-focus")[2].click(); document.querySelector("[data-mode=focus]").click(); $("startPauseBtn").click(); window.completedStale=uiTick; for(let i=0;i<60;i++)uiTick(); completedStale(); completedStale()')
        assert actual(2)==150000
        assert not client.js('JSON.parse(localStorage.getItem("pomodoro.tasks.v1"))[2].done')
        assert client.js('document.querySelectorAll(".task-time-progress").length')==1
        # Completing a running task checkpoints first and stops further accrual.
        client.js('document.querySelector("[data-mode=focus]").click(); $("startPauseBtn").click(); uiNow+=250; document.querySelectorAll(".task-item > input")[2].click(); for(let i=0;i<5;i++)uiTick(); $("resetBtn").click()')
        assert actual(2)==150250
        assert client.js('uiErrors')==[]
        from themes_check import run as run_themes
        print('Core timer, language and advanced task checks passed.', flush=True)
        run_themes(client, capture)
        from timer_colors_check import run as run_timer_colors
        run_timer_colors(client, capture)
        from immersive_check import run as run_immersive
        run_immersive(client, capture)
        from forest_check import run as run_forest
        run_forest(client, capture)
        from kawaii_check import run as run_kawaii
        run_kawaii(client, capture)
        from warriors_check import run as run_warriors
        run_warriors(client, capture)
        from lunar_check import run as run_lunar
        run_lunar(client, capture)
        from cosmic_check import run as run_cosmic
        run_cosmic(client, capture)
        from quiet_library_check import run as run_quiet_library
        run_quiet_library(client, capture)
        from analytics_check import run as run_analytics
        run_analytics(client, capture)
        from methods_check import run as run_methods
        run_methods(client, capture)
        from recommendations_check import run as run_recommendations
        run_recommendations(client, capture)
        print('PASS: actual focus checkpoints, fractional partial sessions, pause/idle/break exclusion, switching, resets, reloads, duplicate guards, frozen estimates, difference math and completed history.')
        print('PASS: duration presets/custom values, validation, inline editing/cancellation, pending totals, advanced compatibility, migration, persistence, translations and responsive controls.')
        print('PASS: advanced task CRUD, fields, sorting/filtering, migration, persistence, session ownership and duplicate guards, themes/locales, mobile dialog and keyboard focus.')
        print('PASS: synchronized theme selector/button, theme persistence/legacy preferences, system detection before CSS, theme keyboard controls, theme/language independence, and existing timer/tasks/i18n/audio/notification/responsiveness regression checks.')
        print(f'Screenshots: {artifacts}')
    finally:
        if client:
            with contextlib.suppress(Exception):
                client.call('Browser.close')
            client.socket.close()
        with contextlib.suppress(subprocess.TimeoutExpired):
            process.wait(timeout=5)
        if process.poll() is None:
            process.terminate()
        server.shutdown()


if __name__ == '__main__':
    main()
