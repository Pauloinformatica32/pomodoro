"""Lunar Dreams: original dark art, shared engine, inert animated HUD and state."""
import hashlib
import json
from pathlib import Path
import time


def run(client, capture):
    js = client.js
    saved = js('Object.fromEntries(Object.entries(localStorage))')
    folder = Path(__file__).resolve().parents[1] / 'assets/themes/lunar-dreams'
    source = folder / 'Contemplação Cósmica Cyberpunk.webp'
    digest = '65d35e8f5e8b32c21d53211c4bbcbea582680c27c2b3fd7c115e12b036a71c88'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == digest
    defaults = dict(panelOpacity=50, dim=2, blur=14, intensity='low', decorativeHUD=True)

    def reload():
        client.reload()
        js('window.$=id=>document.getElementById(id)')

    def settle():
        js('getComputedStyle($("ringFg")).stroke')
        for _ in range(100):
            if not js('document.getAnimations().some(a=>a.playState==="running" && (a instanceof CSSTransition || a.effect?.getComputedTiming().iterations!==Infinity))'):
                return
            time.sleep(.05)
        raise AssertionError('Lunar transitions did not settle')

    from rendered_contrast import check
    print('Checking Lunar: unmodified dark art, independent settings, functional continuity and HUD.', flush=True)
    try:
        # Exercise the same static initial state left by preceding theme suites.
        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        js('localStorage.clear();localStorage.setItem("pomodoro.theme.v1","dark")')
        reload()
        assert js('!performance.getEntriesByType("resource").some(r=>/lunar-dreams.*webp/.test(r.name))')
        js('$("themeBtn").click();document.querySelector("#appearanceOptions input[value=lunar-dreams]").click()')
        assert js('PomodoroThemes.getEnvironmentSettings()') == defaults
        assert js('!$("environmentControls").hidden && !$("environmentDecorativeRow").hidden')
        assert 'Cyberpunk.webp' in js('getComputedStyle(document.querySelector(".appearance-card[data-theme-id=lunar-dreams] .theme-preview")).backgroundImage')
        js('$("appearanceClose").click()')
        assert js('!performance.getEntriesByType("resource").some(r=>/(lofi-midnight|forest-retreat|kawai-cafe).*background.*webp/.test(r.name))')
        assert js('getComputedStyle(document.querySelector(".lunar-wallpaper")).filter') == 'none'
        assert js('getComputedStyle(document.querySelector(".lunar-wallpaper")).opacity') == '1'
        js('$("startPauseBtn").click();uiTick();window.lunarClock=$("timeDisplay").textContent;window.lunarNode=$("timeDisplay");PomodoroThemes.setEnvironmentSettings({panelOpacity:53,dim:7,blur:12,intensity:"full",decorativeHUD:false})')
        expected = js('PomodoroThemes.getEnvironmentSettings()')
        other_settings = {}
        for i, theme in enumerate(['lofi-midnight','forest-retreat','kawaii-cafe','warriors-refuge']):
            js(f'PomodoroThemes.setTheme({json.dumps(theme)});PomodoroThemes.setEnvironmentSettings({{panelOpacity:{63+i},dim:{20+i},blur:{4+i},intensity:"off"}})')
            other_settings[theme] = js('PomodoroThemes.getEnvironmentSettings()')
            assert js('getComputedStyle(document.querySelector(".lunar-timer-decoration")).display') == 'none'
            assert js('getComputedStyle(document.querySelector(".lunar-orbiter")).animationPlayState') == 'paused'
        for theme in ['dark','lunar-dreams',*other_settings,'lunar-dreams']:
            js(f'PomodoroThemes.setTheme({json.dumps(theme)})')
            assert js('$("timeDisplay")===lunarNode && $("timeDisplay").textContent===lunarClock && document.documentElement.dataset.running==="true"')
            if theme in other_settings:
                assert js('PomodoroThemes.getEnvironmentSettings()') == other_settings[theme]
        assert js('PomodoroThemes.getEnvironmentSettings()') == expected
        js('$("startPauseBtn").click()')
        reload()
        assert js('PomodoroThemes.getTheme()') == 'lunar-dreams'
        assert js('PomodoroThemes.getEnvironmentSettings()') == expected
        js('$("resetBtn").click();PomodoroThemes.resetEnvironment()')
        for width,height in [(1440,1000),(390,844)]:
            client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=height,deviceScaleFactor=1,mobile=width<601))
            for enabled in [False,True]:
                js('$("themeBtn").click();$("environmentDecorativeHUD").checked='+str(enabled).lower()+';$("environmentDecorativeHUD").dispatchEvent(new Event("change"));$("appearanceClose").click()')
                for selector in ['.lunar-timer-decoration','.lunar-task-decoration']:
                    assert js(f'getComputedStyle(document.querySelector("{selector}")).display') == ('block' if enabled else 'none')
                assert js('[...document.querySelectorAll(".lunar-timer-decoration,.lunar-task-decoration")].every(n=>n.inert && n.getAttribute("aria-hidden")==="true" && getComputedStyle(n).pointerEvents==="none")')
                assert js('document.documentElement.scrollWidth<=innerWidth')
                capture(f'lunar-{width}-hud-{"on" if enabled else "off"}.png')

        js('for(let i=0;i<24;i++){$("taskInput").value="Reading notes "+i;$("taskForm").requestSubmit()}')
        for width in [1440,768,390,320,280]:
            client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=950,deviceScaleFactor=1,mobile=width<601))
            assert js('document.documentElement.scrollWidth<=innerWidth'), width
            assert js('$("taskList").scrollHeight>$("taskList").clientHeight')
            js('window.lunarForm=$("taskForm").getBoundingClientRect().toJSON();window.lunarHeight=document.querySelector(".tasks").getBoundingClientRect().height;PomodoroThemes.setEnvironmentSettings({decorativeHUD:false})')
            assert js('JSON.stringify($("taskForm").getBoundingClientRect().toJSON())===JSON.stringify(lunarForm)')
            assert js('lunarHeight-document.querySelector(".tasks").getBoundingClientRect().height') >= 100
            js('PomodoroThemes.setEnvironmentSettings({decorativeHUD:true})')
            assert js('(()=>{const s=document.querySelector(".lunar-scene").getBoundingClientRect(),e=document.querySelector(".lunar-effects").getBoundingClientRect();return Math.abs(s.width/s.height-1672/941)<.002 && s.left<=.1 && s.right>=document.documentElement.clientWidth-.1 && s.top<=.1 && s.bottom>=innerHeight-.1 && Math.abs(s.width-e.width)<.1 && Math.abs(s.height-e.height)<.1})()')
        capture('lunar-mobile-populated.png')

        print('Checking Lunar composited contrast, custom timer colors, dialogs and motion.', flush=True)
        for width in [1440,390]:
            client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=950,deviceScaleFactor=1,mobile=width<601))
            js('PomodoroThemes.setEnvironmentSettings({panelOpacity:40,dim:0,blur:0,intensity:"off"})')
            for mode in ['focus','short','long']:
                js(f'document.querySelector("[data-mode={mode}]").click()')
                settle()
                check(client,['.time','.session-label','.mode-btn.active','#startPauseBtn','.section-description','.task-text','.intro > p:last-child'])
            for color in ['#111111','#ffffff']:
                js('PomodoroThemes.setTimerSettings({mode:"single",single:'+json.dumps(color)+'})')
                settle()
                check(client,['.session-label','.mode-btn.active','#startPauseBtn'])
        js('PomodoroThemes.setTimerSettings({mode:"individual",focus:"#87cbd6",short:"#a3c9b1",long:"#b9a0d9",glow:0})')
        for mode,stroke in [('focus','rgb(135, 203, 214)'),('short','rgb(163, 201, 177)'),('long','rgb(185, 160, 217)')]:
            js(f'document.querySelector("[data-mode={mode}]").click()')
            settle()
            assert js('getComputedStyle($("ringFg")).stroke') == stroke
            assert js('getComputedStyle(document.querySelector(".lunar-timer-decoration")).color') == stroke
        zero = js('getComputedStyle($("ringFg")).filter')
        js('PomodoroThemes.setTimerSettings({glow:75})')
        assert js('getComputedStyle($("ringFg")).filter') != zero
        js('PomodoroThemes.resetTimer();PomodoroThemes.resetEnvironment();document.querySelector("[data-mode=focus]").click();$("themeBtn").click()')
        for control,value in [('environmentOpacity',55),('environmentBlur',24),('environmentDim',20)]:
            js(f'$("{control}").value={value};$("{control}").dispatchEvent(new Event("input"))')
        assert js('PomodoroThemes.getEnvironmentSettings().panelOpacity') == 55
        assert js('getComputedStyle(document.querySelector(".focus-panel")).backdropFilter').startswith('blur(24px)')
        assert js('getComputedStyle(document.querySelector(".environment-dim")).opacity') == '0.2'
        js('$("appearanceClose").click();PomodoroThemes.resetEnvironment()')
        for locale in ['pt-BR','en','es']:
            js(f'PomodoroI18n.setLanguage({json.dumps(locale)});$("themeBtn").click()')
            settle()
            assert js('document.querySelector("#appearanceOptions-lunar-dreams-description").textContent===PomodoroI18n.t("appearance.lunar-dreamsDescription")')
            check(client,['#appearanceTitle','.theme-description'])
            if locale=='en': capture('lunar-appearance-mobile.png')
            js('$("appearanceClose").click();$("methodBtn").click()')
            settle()
            check(client,['#methodTitle','.method-dialog label'])
            if locale=='en': capture('lunar-methods-mobile.png')
            js('$("methodDialog").close();$("analyticsBtn").click()')
            settle()
            assert js('$("analyticsDialog").scrollWidth<=$("analyticsDialog").clientWidth')
            assert js('[...$("analyticsDialog").querySelectorAll(".panel")].every(n=>getComputedStyle(n).backdropFilter==="none")')
            if locale=='en': capture('lunar-analytics-mobile.png')
            js('$("analyticsDialog").close();$("settingsBtn").click()')
            settle()
            check(client,['#settingsTitle','.settings-panel .setting-row > span'])
            js('$("closeSettingsBtn").click()')

        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'no-preference'}]})
        effects = [('.lunar-star','lunar-twinkle'),('.lunar-nebula','lunar-breathe'),('.lunar-earthglow','lunar-breathe'),('.lunar-clothing','lunar-breathe'),('.lunar-orbiter','lunar-orbit')]
        for intensity in ['off','low','full']:
            js('PomodoroThemes.setEnvironmentSettings({intensity:'+json.dumps(intensity)+'})')
            for selector,name in effects:
                assert js(f'getComputedStyle(document.querySelector("{selector}")).animationName') == ('none' if intensity=='off' else name)
        js('$("startPauseBtn").click();uiTick();window.lunarClock=$("timeDisplay").textContent;Object.defineProperty(document,"hidden",{configurable:true,get:()=>true});document.dispatchEvent(new Event("visibilitychange"))')
        for selector,_ in effects:
            assert js(f'getComputedStyle(document.querySelector("{selector}")).animationPlayState') == 'paused'
        assert js('document.documentElement.dataset.running') == 'true'
        js('delete document.hidden;document.dispatchEvent(new Event("visibilitychange"));uiTick();$("startPauseBtn").click()')
        assert js('$("timeDisplay").textContent!==lunarClock')
        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        for selector,_ in effects:
            assert js(f'getComputedStyle(document.querySelector("{selector}")).animationName') == 'none'
        js('dispatchEvent(new StorageEvent("storage",{key:"pomodoro.environment.lunar-dreams.v1",newValue:"corrupt"}))')
        assert js('PomodoroThemes.getEnvironmentSettings()') == defaults
        client.call('Network.enable')
        client.call('Network.setCacheDisabled',{'cacheDisabled':True})
        client.call('Network.setBlockedURLs',{'urls':['*assets/themes/lunar-dreams/*.webp']})
        reload()
        assert 'radial-gradient' in js('getComputedStyle(document.querySelector(".lunar-scene")).backgroundImage')
        check(client,['.time','.section-description','.session-label'])
        js('$("resetBtn").click();$("startPauseBtn").click();uiTick();$("startPauseBtn").click()')
        assert js('$("timeDisplay").textContent') == '24:59'
        capture('lunar-missing-wallpaper.png')
        assert js('uiErrors') == [], js('uiErrors')
        assert hashlib.sha256(source.read_bytes()).hexdigest() == digest
        print('PASS: Lunar source hash/darkness/lazy loading, independent preferences, active timer, inert toggleable animated HUD, empty/large lists, custom colors/glow, minimum-opacity contrast, locales/dialogs, normalized crops, hidden/reduced-motion/static mode and missing-wallpaper fallback.',flush=True)
    finally:
        client.call('Network.setBlockedURLs',{'urls':[]})
        client.call('Network.setCacheDisabled',{'cacheDisabled':False})
        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        js('localStorage.clear();Object.entries('+json.dumps(saved)+').forEach(([k,v])=>localStorage.setItem(k,v))')
        reload()
