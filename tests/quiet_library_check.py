"""Quiet Library visual, preference and accessibility regressions."""
import hashlib
import json
import time
from pathlib import Path


def run(client, capture):
    js = client.js
    source = Path(__file__).resolve().parents[1] / 'assets/themes/quiet-library/Biblioteca Aconchegante com Livro Fechado.png'
    original_digest = hashlib.sha256(source.read_bytes()).hexdigest()
    saved = js('Object.fromEntries(Object.entries(localStorage))')
    viewport = js('({width:innerWidth,height:innerHeight,deviceScaleFactor:devicePixelRatio,mobile:matchMedia("(pointer:coarse)").matches})')

    def reload():
        js('window.quietReloadToken=true')
        client.reload()
        for _ in range(100):
            time.sleep(.05)
            if js('!window.quietReloadToken && document.readyState==="complete"'):
                break
        else:
            raise AssertionError('Quiet Library reload did not finish')
        js('window.$=id=>document.getElementById(id)')

    def settle():
        js('getComputedStyle($("ringFg")).stroke')
        for _ in range(100):
            if not js('document.getAnimations().some(a=>a instanceof CSSTransition&&a.playState==="running")'):
                return
            time.sleep(.05)
        raise AssertionError('Quiet Library transitions did not settle')

    try:
        js('document.querySelectorAll("dialog[open]").forEach(d=>d.close());PomodoroThemes.setTheme("dark")')
        reload()
        assert js('!performance.getEntriesByType("resource").some(r=>/quiet-library.*png/i.test(r.name))'), 'Inactive Quiet Library artwork was fetched'
        js('PomodoroThemes.setTheme("quiet-library")')
        assert js('PomodoroThemes.getTheme()==="quiet-library" && document.documentElement.dataset.themeKind==="immersive"')
        assert js('!$("environmentControls").hidden && !$("environmentDecorativeRow").hidden')
        assert js('PomodoroThemes.getEnvironmentSettings()') == dict(panelOpacity=50,dim=0,blur=14,intensity='low',decorativeHUD=True)
        assert js('localStorage.getItem("pomodoro.environment.quiet-library.v1")===null')
        assert 'Biblioteca%20Aconchegante%20com%20Livro%20Fechado.png' in js('getComputedStyle(document.querySelector(".quiet-library-wallpaper")).backgroundImage')
        assert js('document.querySelectorAll(".quiet-library-scene,.quiet-library-effects").length===2')
        assert js('document.querySelector(".quiet-library-rain").closest("[clip-path]")!==null')

        wallpaper = js('getComputedStyle(document.querySelector(".quiet-library-wallpaper")).backgroundImage.slice(5,-2)')
        decoded = client.call('Runtime.evaluate', {'expression': '''(async()=>{const response=await fetch(''' + json.dumps(wallpaper) + ''');const image=new Image();image.src=''' + json.dumps(wallpaper) + ''';await image.decode();return {status:response.status,width:image.naturalWidth,height:image.naturalHeight}})()''', 'returnByValue':True, 'awaitPromise':True})
        assert 'exceptionDetails' not in decoded, decoded
        assert decoded['result']['value'] == dict(status=200,width=1671,height=941), decoded
        assert js('''(()=>{const scene=document.querySelector(".quiet-library-scene").getBoundingClientRect(),effects=document.querySelector(".quiet-library-effects").getBoundingClientRect();return Math.abs(scene.width/scene.height-1671/941)<.002&&Math.abs(scene.width-effects.width)<.1&&Math.abs(scene.height-effects.height)<.1})()''')

        js('PomodoroThemes.setEnvironmentSettings({panelOpacity:40,dim:0,blur:0,intensity:"off"})')
        assert js('getComputedStyle(document.querySelector(".quiet-library-rain")).animationName') == 'none'
        assert js('getComputedStyle(document.querySelector(".quiet-library-steam")).animationName') == 'none'
        assert js('getComputedStyle(document.querySelector(".quiet-library-dust")).animationName') == 'none'
        assert js('getComputedStyle(document.querySelector(".quiet-library-candlewash")).animationName') == 'none'
        js('PomodoroThemes.setEnvironmentSettings({intensity:"low"})')
        assert js('getComputedStyle(document.querySelector(".quiet-library-rain")).animationName') == 'quiet-library-rain'
        assert js('getComputedStyle(document.querySelector(".quiet-library-steam")).animationName') == 'quiet-library-steam'
        js('PomodoroThemes.setEnvironmentSettings({intensity:"full"})')
        assert js('getComputedStyle(document.querySelector(".quiet-library-dust")).animationName') == 'quiet-library-dust'
        assert js('[...document.querySelectorAll(".quiet-library-dust")].every(n=>Number(n.style.getPropertyValue("--environment-cycle-duration").replace("s",""))>=60)')

        js('PomodoroThemes.setEnvironmentSettings({panelOpacity:53,dim:5,blur:13,intensity:"low",decorativeHUD:true})')
        quiet_preferences = js('PomodoroThemes.getEnvironmentSettings()')
        js('PomodoroThemes.setTheme("forest-retreat");PomodoroThemes.setEnvironmentSettings({panelOpacity:62,dim:21,blur:8,intensity:"off",decorativeHUD:false})')
        forest_preferences = js('PomodoroThemes.getEnvironmentSettings()')
        js('PomodoroThemes.setTheme("quiet-library")')
        assert js('PomodoroThemes.getEnvironmentSettings()') == quiet_preferences
        js('PomodoroThemes.setTheme("forest-retreat")')
        assert js('PomodoroThemes.getEnvironmentSettings()') == forest_preferences
        js('PomodoroThemes.setTheme("quiet-library")')
        assert js('PomodoroThemes.getEnvironmentSettings()') == quiet_preferences
        assert js('JSON.parse(localStorage.getItem("pomodoro.environment.quiet-library.v1")).panelOpacity===53')
        js('PomodoroThemes.setEnvironmentSettings({decorativeHUD:false})')
        assert js('getComputedStyle(document.querySelector(".quiet-library-timer-decoration")).display') == 'none'
        assert js('getComputedStyle(document.querySelector(".quiet-library-task-decoration")).display') == 'none'
        assert js('document.querySelector(".quiet-library-wallpaper").isConnected && getComputedStyle(document.querySelector(".quiet-library-wallpaper")).opacity==="1"')
        js('PomodoroThemes.setEnvironmentSettings({decorativeHUD:true})')
        assert js('getComputedStyle(document.querySelector(".quiet-library-timer-decoration")).display') == 'block'
        assert js('getComputedStyle(document.querySelector(".quiet-library-task-decoration")).display') == 'block'

        js('PomodoroThemes.setTimerSettings({mode:"individual",focus:"#8abbd1",short:"#e5c27a",long:"#cfa1b2",glow:0});document.querySelector("[data-mode=focus]").click()')
        settle()
        assert js('getComputedStyle($("ringFg")).stroke') == 'rgb(138, 187, 209)'
        assert js('getComputedStyle(document.querySelector(".quiet-library-timer-decoration")).color') == 'rgb(138, 187, 209)'
        constFilter = js('getComputedStyle($("ringFg")).filter')
        js('PomodoroThemes.setTimerSettings({glow:75})')
        assert js('getComputedStyle($("ringFg")).filter') != constFilter

        js('PomodoroThemes.setEnvironmentSettings({panelOpacity:40,dim:0,blur:0,intensity:"off",decorativeHUD:true});document.querySelector("[data-mode=focus]").click()')
        from rendered_contrast import check
        check(client,['.time','.section-description','.session-label','.mode-btn.active','#startPauseBtn','.brand p','.intro > p:last-child','.timer-note'])
        js('$("startPauseBtn").click();uiTick();window.quietTimerNode=$("timeDisplay");PomodoroThemes.setTheme("dark");PomodoroThemes.setTheme("quiet-library")')
        settle()
        quiet_clock = js('$("timeDisplay").textContent')
        assert js('$("timeDisplay")===quietTimerNode && $("timeDisplay").textContent==='+json.dumps(quiet_clock)+' && document.documentElement.dataset.running==="true"')
        assert js('PomodoroThemes.getTimerSettings().focus==="#8abbd1" && PomodoroThemes.getTimerSettings().glow===75')
        assert js('getComputedStyle($("ringFg")).stroke==="rgb(138, 187, 209)"')

        for locale in ['pt-BR','en','es']:
            js('PomodoroI18n.setLanguage('+json.dumps(locale)+');$("themeBtn").click()')
            assert js('document.querySelector("#appearanceOptions-quiet-library-description").textContent===PomodoroI18n.t("appearance.quiet-libraryDescription")')
            preview = js('getComputedStyle(document.querySelector(".appearance-card[data-theme-id=quiet-library] .theme-preview")).backgroundImage')
            assert 'Biblioteca%20Aconchegante%20com%20Livro%20Fechado.png' in preview, preview
            js('$("appearanceClose").click()')

        js('PomodoroI18n.setLanguage("en")')
        js('PomodoroThemes.resetTimer()')
        settle()
        for width,height,mobile,label in [(1440,1000,False,'desktop'),(390,844,True,'mobile')]:
            client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=height,deviceScaleFactor=1,mobile=mobile))
            for enabled in [False,True]:
                js('PomodoroThemes.setEnvironmentSettings({decorativeHUD:'+str(enabled).lower()+'})')
                assert js('document.documentElement.scrollWidth<=innerWidth')
                assert js('getComputedStyle(document.querySelector(".quiet-library-timer-decoration")).display') == ('block' if enabled else 'none')
                assert js('''(()=>{const scene=document.querySelector(".quiet-library-scene").getBoundingClientRect(),effects=document.querySelector(".quiet-library-effects").getBoundingClientRect();return Math.abs(scene.width-effects.width)<.1&&Math.abs(scene.height-effects.height)<.1})()''')
                capture(f'quiet-library-{label}-hud-{"on" if enabled else "off"}.png')

        js('PomodoroThemes.setTimerSettings({mode:"individual",focus:"#8abbd1",short:"#e5c27a",long:"#cfa1b2",glow:75})')
        settle()
        assert js('getComputedStyle($("ringFg")).stroke==="rgb(138, 187, 209)"')
        js('$("themeBtn").click();document.querySelector("[name=environment-intensity][value=low]").click();$("environmentOpacity").value=57;$("environmentOpacity").dispatchEvent(new Event("input"));$("environmentDim").value=7;$("environmentDim").dispatchEvent(new Event("input"));$("environmentBlur").value=16;$("environmentBlur").dispatchEvent(new Event("input"));$("appearanceClose").click()')
        assert js('PomodoroThemes.getEnvironmentSettings().panelOpacity===57 && PomodoroThemes.getEnvironmentSettings().dim===7 && PomodoroThemes.getEnvironmentSettings().blur===16')
        assert js('getComputedStyle(document.querySelector(".focus-panel")).backdropFilter.startsWith("blur(16px)")')
        js('$("startPauseBtn").click();window.quietSavedPreferences=PomodoroThemes.getEnvironmentSettings();window.quietSavedTimer=PomodoroThemes.getTimerSettings()')
        reload()
        assert js('PomodoroThemes.getTheme()==="quiet-library" && PomodoroThemes.getEnvironmentSettings().panelOpacity===57')
        assert js('PomodoroThemes.getTimerSettings().focus==="#8abbd1" && PomodoroThemes.getTimerSettings().glow===75')
        js('$("startPauseBtn").click();uiTick();window.hiddenClock=$("timeDisplay").textContent')
        js('Object.defineProperty(document,"hidden",{configurable:true,get:()=>true});document.dispatchEvent(new Event("visibilitychange"))')
        for selector in ['.quiet-library-rain','.quiet-library-steam','.quiet-library-dust','.quiet-library-candlewash']:
            assert js(f'getComputedStyle(document.querySelector("{selector}")).animationPlayState') == 'paused'
        assert js('document.documentElement.dataset.running==="true" && $("timeDisplay").textContent===hiddenClock')
        js('delete document.hidden;document.dispatchEvent(new Event("visibilitychange"))')
        js('uiTick()')
        assert js('$("timeDisplay").textContent!==hiddenClock')
        js('$("startPauseBtn").click()')
        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        for selector in ['.quiet-library-rain','.quiet-library-steam','.quiet-library-dust','.quiet-library-candlewash']:
            assert js(f'getComputedStyle(document.querySelector("{selector}")).animationName') == 'none'
        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'no-preference'}]})

        client.call('Network.enable')
        client.call('Network.setCacheDisabled',{'cacheDisabled':True})
        client.call('Network.setBlockedURLs',{'urls':['*assets/themes/quiet-library/*']})
        reload()
        assert 'radial-gradient' in js('getComputedStyle(document.querySelector(".quiet-library-scene")).backgroundImage')
        assert js('uiErrors') == []
        client.call('Network.setBlockedURLs',{'urls':[]})
        client.call('Network.setCacheDisabled',{'cacheDisabled':False})
        client.call('Emulation.setDeviceMetricsOverride',viewport)
        assert hashlib.sha256(source.read_bytes()).hexdigest() == original_digest
        print('PASS: supplied wallpaper, lazy loading, crop-aligned rain, independent settings, custom timer colors/glow, live timer, translated gallery, HUD toggle, motion controls, fallback and four desktop/mobile HUD screenshots.',flush=True)
    finally:
        client.call('Network.setBlockedURLs',{'urls':[]})
        client.call('Network.setCacheDisabled',{'cacheDisabled':False})
        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'no-preference'}]})
        client.call('Emulation.setDeviceMetricsOverride',viewport)
        js('localStorage.clear();Object.entries('+json.dumps(saved)+').forEach(([k,v])=>localStorage.setItem(k,v))')
        reload()
