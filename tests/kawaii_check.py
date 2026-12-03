"""Kawaii Café integration: real artwork, protected light glass and shared state."""
import hashlib
import json
from pathlib import Path
import time


def run(client, capture):
    js = client.js
    saved = js('Object.fromEntries(Object.entries(localStorage))')
    source = Path(__file__).resolve().parents[1] / 'assets/themes/kawai-cafe/Café Kawaii de Estudo à Chuva.webp'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == '85120b1505c1f2cebc28086e468fdd2ec5afd0c9d59c5e879ba448db7738b502'
    defaults = dict(panelOpacity=60, dim=8, blur=16, intensity='low', decorativeHUD=True)

    def reload():
        client.reload()
        js('window.$=id=>document.getElementById(id)')

    def settle():
        js('getComputedStyle($("ringFg")).stroke')
        for _ in range(100):
            if not js('document.getAnimations().some(a=>a.playState==="running" && (a instanceof CSSTransition || a.effect?.getComputedTiming().iterations!==Infinity))'):
                return
            time.sleep(.05)
        raise AssertionError('Kawaii transitions did not settle')

    from rendered_contrast import check
    print('Checking Kawaii Café: original art, light glass, HUD, independent settings, motion, custom colors, dialogs and mobile.', flush=True)
    try:
        js('localStorage.clear();localStorage.setItem("pomodoro.theme.v1","dark")')
        reload()
        assert js('!performance.getEntriesByType("resource").some(r=>/kawai-cafe.*(?:background|thumbnail).*webp/.test(r.name))')
        js('$("themeBtn").click();document.querySelector("#appearanceOptions input[value=kawaii-cafe]").click()')
        assert js('!$("environmentControls").hidden && !$("environmentDecorativeRow").hidden')
        assert js('PomodoroThemes.getEnvironmentSettings()') == defaults
        assert 'thumbnail.webp' in js('getComputedStyle(document.querySelector(".appearance-card[data-theme-id=kawaii-cafe] .theme-preview")).backgroundImage')
        js('$("appearanceClose").click()')
        assert js('getComputedStyle(document.documentElement).colorScheme') == 'light'
        assert js('document.querySelector(".kawaii-effects").getAttribute("viewBox")') == '0 0 1672 941'
        assert js('!performance.getEntriesByType("resource").some(r=>/(lofi-midnight|forest-retreat).*background.*webp/.test(r.name))')

        # Each environment key remains independent while a live clock keeps running.
        js('$("startPauseBtn").click();uiTick();window.kawaiiClock=$("timeDisplay").textContent;window.kawaiiNode=$("timeDisplay");PomodoroThemes.setEnvironmentSettings({panelOpacity:67,dim:12,blur:18,intensity:"full",decorativeHUD:false})')
        expected = js('PomodoroThemes.getEnvironmentSettings()')
        for theme in ['forest-retreat','lofi-midnight','dark','kawaii-cafe']:
            js(f'PomodoroThemes.setTheme({json.dumps(theme)})')
            assert js('$("timeDisplay")===kawaiiNode && $("timeDisplay").textContent===kawaiiClock && document.documentElement.dataset.running==="true"')
            if theme != 'kawaii-cafe':
                js('PomodoroThemes.setEnvironmentSettings({panelOpacity:81,dim:25,blur:5,intensity:"off"})')
        assert js('PomodoroThemes.getEnvironmentSettings()') == expected
        js('$("startPauseBtn").click()')
        reload()
        assert js('PomodoroThemes.getTheme()') == 'kawaii-cafe'
        assert js('PomodoroThemes.getEnvironmentSettings()') == expected
        # Reload checks appearance persistence; live continuity is checked above.
        js('$("resetBtn").click();PomodoroThemes.resetEnvironment()')
        assert js('PomodoroThemes.getEnvironmentSettings()') == defaults

        # Test empty/list states and the real HUD control on desktop and mobile.
        for width, height in [(1440,1000),(390,844)]:
            client.call('Emulation.setDeviceMetricsOverride', dict(width=width,height=height,deviceScaleFactor=1,mobile=width<601))
            for enabled in [False,True]:
                js('$("themeBtn").click();$("environmentDecorativeHUD").checked='+str(enabled).lower()+';$("environmentDecorativeHUD").dispatchEvent(new Event("change"));$("appearanceClose").click()')
                for selector in ['.timer-card','.tasks']:
                    assert js(f'getComputedStyle(document.querySelector("{selector}"),"::after").content!=="none"') == enabled
                    if enabled:
                        assert js(f'getComputedStyle(document.querySelector("{selector}"),"::after").pointerEvents') == 'none'
                assert js('document.documentElement.scrollWidth<=innerWidth')
                capture(f'kawaii-{width}-hud-{"on" if enabled else "off"}.png')

        js('for(let i=0;i<24;i++){$("taskInput").value="Café study task "+i;$("taskForm").requestSubmit()}')
        for width in [1440,768,390,320,280]:
            client.call('Emulation.setDeviceMetricsOverride', dict(width=width,height=950,deviceScaleFactor=1,mobile=width<601))
            assert js('document.documentElement.scrollWidth<=innerWidth'), width
            assert js('$("taskList").scrollHeight>$("taskList").clientHeight')
            js('window.kawaiiFormRect=$("taskForm").getBoundingClientRect().toJSON();window.kawaiiPanelHeight=document.querySelector(".tasks").getBoundingClientRect().height;PomodoroThemes.setEnvironmentSettings({decorativeHUD:false})')
            assert js('JSON.stringify($("taskForm").getBoundingClientRect().toJSON())===JSON.stringify(kawaiiFormRect)')
            assert js('kawaiiPanelHeight-document.querySelector(".tasks").getBoundingClientRect().height') >= 100
            js('PomodoroThemes.setEnvironmentSettings({decorativeHUD:true})')
            # The proportional SVG and wallpaper always share the cover crop.
            assert js('(()=>{const s=document.querySelector(".kawaii-scene").getBoundingClientRect(),e=document.querySelector(".kawaii-effects").getBoundingClientRect();return Math.abs(s.width/s.height-1672/941)<.002 && s.left<=.1 && s.right>=document.documentElement.clientWidth-.1 && s.top<=.1 && s.bottom>=innerHeight-.1 && Math.abs(s.width-e.width)<.1 && Math.abs(s.height-e.height)<.1})()')
        capture('kawaii-mobile-populated.png')

        # Minimum-opacity composited contrast keeps the existing 4.5:1 threshold.
        for width in [1440,390]:
            client.call('Emulation.setDeviceMetricsOverride', dict(width=width,height=950,deviceScaleFactor=1,mobile=width<601))
            js('PomodoroThemes.setEnvironmentSettings({panelOpacity:40,dim:0,blur:0,intensity:"off"})')
            for mode in ['focus','short','long']:
                js(f'document.querySelector("[data-mode={mode}]").click()')
                settle()
                check(client,['.time','.session-label','.mode-btn.active','#startPauseBtn','.section-description','.task-text','.intro > p:last-child'])
            for color in ['#111111','#ffffff']:
                js('PomodoroThemes.setTimerSettings({mode:"single",single:'+json.dumps(color)+'})')
                settle()
                check(client,['.session-label','.mode-btn.active','#startPauseBtn'])
        js('PomodoroThemes.setTimerSettings({mode:"single",single:"#87cbd6",glow:0})')
        settle()
        zero = js('getComputedStyle($("ringFg")).filter')
        js('PomodoroThemes.setTimerSettings({glow:75})')
        assert js('getComputedStyle($("ringFg")).filter') != zero
        for theme in ['lofi-midnight','forest-retreat','dark','kawaii-cafe']:
            js(f'PomodoroThemes.setTheme({json.dumps(theme)})')
            settle()
            assert js('getComputedStyle($("ringFg")).stroke') == 'rgb(135, 203, 214)'
        js('PomodoroThemes.resetTimer();PomodoroThemes.resetEnvironment();document.querySelector("[data-mode=focus]").click()')

        # The shared controls apply to light glass, without additional blur layers.
        js('$("themeBtn").click()')
        for control,value in [('environmentOpacity',65),('environmentBlur',24),('environmentDim',20)]:
            js(f'$("{control}").value={value};$("{control}").dispatchEvent(new Event("input"))')
        assert js('PomodoroThemes.getEnvironmentSettings().panelOpacity') == 65
        assert js('getComputedStyle(document.querySelector(".focus-panel")).backdropFilter').startswith('blur(24px)')
        assert js('getComputedStyle(document.querySelector(".environment-dim")).opacity') == '0.2'
        js('$("appearanceClose").click();PomodoroThemes.resetEnvironment()')
        for locale in ['pt-BR','en','es']:
            js(f'PomodoroI18n.setLanguage({json.dumps(locale)});$("themeBtn").click()')
            settle()
            assert js('document.querySelector("#appearanceOptions-kawaii-cafe-description").textContent===PomodoroI18n.t("appearance.kawaii-cafeDescription")')
            assert js('$("environmentDecorativeRow").textContent.trim()===PomodoroI18n.t("environment.decorativeHUD")')
            check(client,['#appearanceTitle','.theme-description'])
            if locale == 'en': capture('kawaii-appearance-mobile.png')
            js('$("appearanceClose").click();$("methodBtn").click()')
            settle()
            check(client,['#methodTitle','.method-dialog label'])
            if locale == 'en': capture('kawaii-methods-mobile.png')
            js('$("methodDialog").close();$("analyticsBtn").click()')
            settle()
            assert js('$("analyticsDialog").open && $("analyticsDialog").scrollWidth<=$("analyticsDialog").clientWidth')
            assert js('[...$("analyticsDialog").querySelectorAll(".panel")].every(n=>getComputedStyle(n).backdropFilter==="none")')
            if locale == 'en': capture('kawaii-analytics-mobile.png')
            js('$("analyticsDialog").close();$("settingsBtn").click()')
            settle()
            check(client,['#settingsTitle','.settings-panel .setting-row > span'])
            if locale == 'en': capture('kawaii-settings-mobile.png')
            js('$("closeSettingsBtn").click()')

        client.call('Emulation.setEmulatedMedia', {'features':[{'name':'prefers-reduced-motion','value':'no-preference'}]})
        for intensity in ['off','low','full']:
            js('PomodoroThemes.setEnvironmentSettings({intensity:'+json.dumps(intensity)+'})')
            for effect in ['rain','steam','lamplight','petal']:
                assert js(f'getComputedStyle(document.querySelector(".kawaii-{effect}")).animationName') == ('none' if intensity=='off' else 'kawaii-'+effect)
        js('$("startPauseBtn").click();uiTick();window.kawaiiClock=$("timeDisplay").textContent;Object.defineProperty(document,"hidden",{configurable:true,get:()=>true});document.dispatchEvent(new Event("visibilitychange"))')
        assert js('getComputedStyle(document.querySelector(".kawaii-rain")).animationPlayState') == 'paused'
        assert js('document.documentElement.dataset.running') == 'true'
        js('delete document.hidden;document.dispatchEvent(new Event("visibilitychange"));uiTick();$("startPauseBtn").click()')
        assert js('$("timeDisplay").textContent!==kawaiiClock')
        client.call('Emulation.setEmulatedMedia', {'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        assert js('[...document.querySelectorAll(".kawaii-effects *")].every(n=>getComputedStyle(n).animationName==="none")')
        js('dispatchEvent(new StorageEvent("storage",{key:"pomodoro.environment.kawaii-cafe.v1",newValue:"corrupt"}))')
        assert js('PomodoroThemes.getEnvironmentSettings()') == defaults

        client.call('Network.enable')
        client.call('Network.setCacheDisabled', {'cacheDisabled':True})
        client.call('Network.setBlockedURLs', {'urls':['*assets/themes/kawai-cafe/background*.webp']})
        reload()
        assert 'linear-gradient' in js('getComputedStyle(document.querySelector(".kawaii-scene")).backgroundImage')
        check(client,['.time','.section-description','.session-label'])
        js('$("resetBtn").click();$("startPauseBtn").click();uiTick();$("startPauseBtn").click()')
        assert js('$("timeDisplay").textContent') == '24:59'
        capture('kawaii-missing-wallpaper.png')
        assert js('uiErrors') == [], js('uiErrors')
        assert hashlib.sha256(source.read_bytes()).hexdigest() == '85120b1505c1f2cebc28086e468fdd2ec5afd0c9d59c5e879ba448db7738b502'
        print('PASS: Kawaii original artwork/hash/lazy loading, light glass contrast, gallery, HUD, empty/long task lists, responsive effect alignment, separate preferences, custom colors/glow, live timer switches, locales/dialogs, motion/visibility and missing-wallpaper fallback.', flush=True)
    finally:
        client.call('Network.setBlockedURLs', {'urls':[]})
        client.call('Network.setCacheDisabled', {'cacheDisabled':False})
        client.call('Emulation.setEmulatedMedia', {'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        js('localStorage.clear();Object.entries('+json.dumps(saved)+').forEach(([k,v])=>localStorage.setItem(k,v))')
        reload()
