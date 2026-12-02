"""Forest Retreat integration checks using isolated browser data and real controls."""
import hashlib
import json
from pathlib import Path
import time


def run(client, capture):
    js = client.js
    saved = js('Object.fromEntries(Object.entries(localStorage))')
    root = Path(__file__).resolve().parents[1]
    source = root / 'assets/themes/forest-retreat/Refúgio Florestal ao Sol da Manhã.webp'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == 'eb6f1f42c32a9dbfd7ea517505a449488480e51902261b3d532dcee08240ac1c'

    def reload():
        client.reload()
        js('window.$=id=>document.getElementById(id)')

    def settle():
        js('getComputedStyle($("ringFg")).stroke')
        for _ in range(100):
            if not js('document.getAnimations().some(a=>a instanceof CSSTransition && a.playState==="running")'): return
            time.sleep(.05)
        raise AssertionError('Forest transitions did not settle')

    print('Checking Forest Retreat: shared HUD, artwork, per-theme preferences, motion, contrast and responsive decorations.', flush=True)
    try:
        js('localStorage.clear();localStorage.setItem("pomodoro.theme.v1","dark")')
        reload()
        assert js('!performance.getEntriesByType("resource").some(r=>/forest-retreat.*(?:background|thumbnail).*webp/.test(r.name))'), 'Inactive Forest artwork was loaded'
        client.call('Emulation.setDeviceMetricsOverride',dict(width=1440,height=1100,deviceScaleFactor=1,mobile=False))
        js('PomodoroI18n.setLanguage("en");$("themeBtn").click()')
        assert js('document.querySelector(".appearance-card[data-theme-id=forest-retreat]").dataset.themeKind') == 'immersive'
        assert 'thumbnail.webp' in js('getComputedStyle(document.querySelector(".appearance-card[data-theme-id=forest-retreat] .theme-preview")).backgroundImage')
        js('document.querySelector("#appearanceOptions input[value=forest-retreat]").click()')
        assert js('!$("environmentControls").hidden && !$("environmentDecorativeRow").hidden && $("environmentDecorativeHUD").checked')
        assert js('document.querySelector("#appearanceOptions .is-selected input").value') == 'forest-retreat'
        js('$("appearanceClose").click()')
        settle()
        assert js('PomodoroThemes.getTheme()') == 'forest-retreat'
        assert js('getComputedStyle(document.querySelector(".midnight-scene")).display') == 'none'
        assert js('getComputedStyle(document.querySelector(".forest-scene")).display') == 'block'
        assert js('document.querySelector(".forest-effects").getAttribute("viewBox")') == '0 0 1672 941'
        assert js('!performance.getEntriesByType("resource").some(r=>/lofi-midnight.*background.*webp/.test(r.name))'), 'Forest loaded Midnight artwork'

        # Forest and Midnight keep separate preferences; switching never recreates timer nodes.
        js('window.forestTimerNode=$("timeDisplay");$("startPauseBtn").click();uiTick();window.forestClock=$("timeDisplay").textContent;PomodoroThemes.setEnvironmentSettings({panelOpacity:53,dim:22,blur:18,intensity:"full",decorativeHUD:false})')
        forest_settings = js('PomodoroThemes.getEnvironmentSettings()')
        for theme in ['lofi-midnight','light','midnight','sage','forest-retreat']:
            js(f'PomodoroThemes.setTheme({json.dumps(theme)})')
            assert js('$("timeDisplay")===forestTimerNode && $("timeDisplay").textContent===forestClock && document.documentElement.dataset.running==="true"'), theme
            if theme == 'lofi-midnight':
                js('PomodoroThemes.setEnvironmentSettings({panelOpacity:64,dim:31,blur:8,intensity:"off"})')
        assert js('PomodoroThemes.getEnvironmentSettings()') == forest_settings
        js('uiTick();$("startPauseBtn").click()')
        assert js('$("timeDisplay").textContent!==forestClock')
        reload()
        assert js('PomodoroThemes.getTheme()') == 'forest-retreat'
        assert js('PomodoroThemes.getEnvironmentSettings()') == forest_settings
        assert js('document.documentElement.dataset.decorativeHud') == 'false'
        js('PomodoroThemes.setTheme("lofi-midnight")')
        assert js('PomodoroThemes.getEnvironmentSettings()') == dict(panelOpacity=64,dim=31,blur=8,intensity='off')
        js('PomodoroThemes.setTheme("forest-retreat");PomodoroThemes.resetEnvironment();PomodoroThemes.resetTimer();$("resetBtn").click()')

        # Real settings controls, with independently persisted values.
        js('$("themeBtn").click()')
        for control, value, key in [('environmentOpacity',58,'panelOpacity'),('environmentDim',20,'dim'),('environmentBlur',17,'blur')]:
            js(f'$("{control}").value={value};$("{control}").dispatchEvent(new Event("input"))')
            assert js(f'PomodoroThemes.getEnvironmentSettings().{key}') == value
        js('$("environmentDecorativeHUD").click()')
        assert js('!PomodoroThemes.getEnvironmentSettings().decorativeHUD && document.documentElement.dataset.decorativeHud==="false"')
        js('$("environmentDecorativeHUD").click();$("environmentReset").click();$("appearanceClose").click()')
        assert js('PomodoroThemes.getEnvironmentSettings()') == dict(panelOpacity=55,dim=18,blur=16,intensity='low',decorativeHUD=True)

        # Screenshots include empty states, the timer landscape and the task-panel clearing.
        js('PomodoroThemes.setEnvironmentSettings({intensity:"off"})')
        for width, height, name in [(1440,1100,'desktop'),(390,844,'mobile')]:
            client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=height,deviceScaleFactor=1,mobile=width<400))
            for enabled in [True,False]:
                js(f'PomodoroThemes.setEnvironmentSettings({{decorativeHUD:{str(enabled).lower()}}});window.scrollTo(0,0)')
                settle()
                assert js('document.documentElement.scrollWidth<=innerWidth')
                assert js('getComputedStyle(document.querySelector(".timer-card"),"::after").content!=="none"') == enabled
                assert js('getComputedStyle(document.querySelector(".tasks"),"::after").content!=="none"') == enabled
                if enabled:
                    assert js('getComputedStyle(document.querySelector(".timer-card"),"::after").pointerEvents') == 'none'
                    assert js('getComputedStyle(document.querySelector(".tasks"),"::after").pointerEvents') == 'none'
                capture(f'forest-{name}-hud-{"on" if enabled else "off"}.png')

        # Large lists retain scrolling and keep the landscape after all functional content.
        js('PomodoroThemes.setEnvironmentSettings({decorativeHUD:true});for(let i=0;i<24;i++){$("taskInput").value="Woodland study task "+i;$("taskForm").requestSubmit()}')
        for width in [1440,390,320,280]:
            client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=950,deviceScaleFactor=1,mobile=width<400))
            assert js('document.documentElement.scrollWidth<=innerWidth'), width
            assert js('$("taskList").scrollHeight>$("taskList").clientHeight')
            js('window.forestFormRect=$("taskForm").getBoundingClientRect().toJSON();window.forestPanelHeight=document.querySelector(".tasks").getBoundingClientRect().height;PomodoroThemes.setEnvironmentSettings({decorativeHUD:false})')
            assert js('JSON.stringify($("taskForm").getBoundingClientRect().toJSON())===JSON.stringify(forestFormRect)')
            assert js('forestPanelHeight-document.querySelector(".tasks").getBoundingClientRect().height') >= 90
            js('PomodoroThemes.setEnvironmentSettings({decorativeHUD:true})')
        capture('forest-mobile-large-tasks.png')

        from rendered_contrast import check
        # Measure the actual composited sunlit wallpaper, including the clearest setting.
        for width in [1440,390]:
            client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=950,deviceScaleFactor=1,mobile=width<400))
            js('PomodoroThemes.setEnvironmentSettings({panelOpacity:40,dim:0,blur:0,intensity:"off"})')
            for mode in ['focus','short','long']:
                js(f'document.querySelector("[data-mode={mode}]").click()')
                settle()
                check(client,['.time','.session-label','.mode-btn.active','#startPauseBtn','.section-description','.task-text'])
            js('PomodoroThemes.setTimerSettings({mode:"single",single:"#111111"})')
            settle()
            check(client,['.session-label','.mode-btn.active','#startPauseBtn'])
        js('PomodoroThemes.setTimerSettings({mode:"single",single:"#ddb59a",glow:0})')
        settle()
        assert js('getComputedStyle($("ringFg")).stroke') == 'rgb(221, 181, 154)'
        zero_glow = js('getComputedStyle($("ringFg")).filter')
        js('PomodoroThemes.setTimerSettings({glow:75})')
        assert js('getComputedStyle($("ringFg")).filter') != zero_glow
        for theme in ['lofi-midnight','dark','forest-retreat']:
            js(f'PomodoroThemes.setTheme({json.dumps(theme)})')
            settle()
            assert js('getComputedStyle($("ringFg")).stroke') == 'rgb(221, 181, 154)'
        js('PomodoroThemes.resetTimer();PomodoroThemes.resetEnvironment();document.querySelector("[data-mode=focus]").click()')

        # All interfaces remain shared and translated, with opaque enough form surfaces.
        for locale in ['pt-BR','en','es']:
            js(f'PomodoroI18n.setLanguage({json.dumps(locale)});$("themeBtn").click()')
            assert js('$("environmentDecorativeRow").textContent.trim()===PomodoroI18n.t("environment.decorativeHUD")')
            assert js('document.querySelector("#appearanceOptions-forest-retreat-description").textContent===PomodoroI18n.t("appearance.forest-retreatDescription")')
            js('$("appearanceClose").click();$("methodBtn").click()')
            check(client,['#methodTitle','.method-dialog label'])
            js('$("methodDialog").close();$("analyticsBtn").click()')
            assert js('$("analyticsDialog").open && $("analyticsDialog").scrollWidth<=$("analyticsDialog").clientWidth')
            assert js('[...$("analyticsDialog").querySelectorAll(".panel")].every(n=>getComputedStyle(n).backdropFilter==="none")'), 'Nested analytics cards add extra blur layers'
            js('$("analyticsDialog").close()')
        js('PomodoroI18n.setLanguage("en");$("themeBtn").click()')
        capture('forest-appearance-mobile.png')
        js('$("appearanceClose").click();$("methodBtn").click()')
        capture('forest-methods-mobile.png')
        js('$("methodDialog").close()')

        # Animation controls and visibility never affect the clock.
        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'no-preference'}]})
        for intensity in ['off','low','full']:
            js(f'PomodoroThemes.setEnvironmentSettings({{intensity:{json.dumps(intensity)}}})')
            assert js('getComputedStyle(document.querySelector(".forest-pollen")).animationName') == ('none' if intensity=='off' else 'forest-pollen')
        js('$("startPauseBtn").click();uiTick();window.forestClock=$("timeDisplay").textContent;Object.defineProperty(document,"hidden",{configurable:true,get:()=>true});document.dispatchEvent(new Event("visibilitychange"))')
        assert js('getComputedStyle(document.querySelector(".forest-pollen")).animationPlayState') == 'paused'
        assert js('document.documentElement.dataset.running') == 'true'
        js('delete document.hidden;document.dispatchEvent(new Event("visibilitychange"));uiTick();$("startPauseBtn").click()')
        assert js('$("timeDisplay").textContent!==forestClock')
        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        assert js('[...document.querySelectorAll(".forest-effects *")].every(n=>getComputedStyle(n).animationName==="none")')

        # Invalid/cross-tab/quota cases use the same environment engine as Midnight.
        js('dispatchEvent(new StorageEvent("storage",{key:"pomodoro.environment.forest-retreat.v1",newValue:JSON.stringify({panelOpacity:999,blur:-8,dim:NaN,intensity:"unknown",decorativeHUD:false})}))')
        assert js('PomodoroThemes.getEnvironmentSettings()') == dict(panelOpacity=100,dim=18,blur=0,intensity='low',decorativeHUD=False)
        js('dispatchEvent(new StorageEvent("storage",{key:"pomodoro.environment.forest-retreat.v1",newValue:"corrupt"}))')
        assert js('PomodoroThemes.getEnvironmentSettings().decorativeHUD') is True
        js('window.forestNativeSet=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k==="pomodoro.environment.forest-retreat.v1")throw new Error("quota");return forestNativeSet.call(this,k,v)};PomodoroThemes.setEnvironmentSettings({decorativeHUD:false})')
        assert js('!$("environmentError").hidden && !PomodoroThemes.getEnvironmentSettings().decorativeHUD')
        js('Storage.prototype.setItem=forestNativeSet;PomodoroThemes.resetEnvironment()')

        # Real failed wallpaper request: a CSS gradient remains readable and functional.
        client.call('Network.enable')
        client.call('Network.setCacheDisabled',{'cacheDisabled':True})
        client.call('Network.setBlockedURLs',{'urls':['*assets/themes/forest-retreat/background*.webp']})
        reload()
        assert 'radial-gradient' in js('getComputedStyle(document.querySelector(".forest-scene")).backgroundImage')
        check(client,['.time','.section-description','.session-label'])
        js('$("startPauseBtn").click();uiTick();$("startPauseBtn").click()')
        assert js('$("timeDisplay").textContent') == '24:59'
        capture('forest-missing-wallpaper.png')
        assert js('uiErrors') == []
        print('PASS: Forest selection/gallery, original artwork hash, lazy wallpaper, per-theme persistence/reset/sync/quota handling, active timers, HUD toggle, empty/large task lists, timer colors, rendered contrast, locales/dialogs, responsive crops, motion/visibility and missing-wallpaper fallback.',flush=True)
    finally:
        client.call('Network.setBlockedURLs',{'urls':[]})
        client.call('Network.setCacheDisabled',{'cacheDisabled':False})
        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        js('localStorage.clear();Object.entries('+json.dumps(saved)+').forEach(([k,v])=>localStorage.setItem(k,v))')
        reload()
