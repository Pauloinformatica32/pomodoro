"""Warrior's Refuge: original dark art, shared engine, inert animated HUD and state."""
import hashlib
import json
from pathlib import Path
import time


def run(client, capture):
    js = client.js
    saved = js('Object.fromEntries(Object.entries(localStorage))')
    folder = Path(__file__).resolve().parents[1] / 'assets/themes/warriors-refuge'
    source = folder / 'Cavaleiro Solitário no Pântano Sombrio.webp'
    digest = 'e3f3fda98c5df241566a3dbdef41199050c30a7f1f6d6179314688548c5bf420'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == digest
    defaults = dict(panelOpacity=50, dim=3, blur=14, intensity='low', decorativeHUD=True)

    def reload():
        client.reload()
        js('window.$=id=>document.getElementById(id)')

    def settle():
        js('getComputedStyle($("ringFg")).stroke')
        for _ in range(100):
            if not js('document.getAnimations().some(a=>a.playState==="running" && (a instanceof CSSTransition || a.effect?.getComputedTiming().iterations!==Infinity))'):
                return
            time.sleep(.05)
        raise AssertionError('Refuge transitions did not settle')

    from rendered_contrast import check
    print('Checking Refuge: unmodified dark art, independent settings, functional continuity and HUD.', flush=True)
    try:
        # Exercise the same static initial state left by preceding theme suites.
        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        js('localStorage.clear();localStorage.setItem("pomodoro.theme.v1","dark")')
        reload()
        assert js('!performance.getEntriesByType("resource").some(r=>/warriors-refuge.*(?:background|thumbnail).*webp/.test(r.name))')
        js('$("themeBtn").click();document.querySelector("#appearanceOptions input[value=warriors-refuge]").click()')
        assert js('PomodoroThemes.getEnvironmentSettings()') == defaults
        assert js('!$("environmentControls").hidden && !$("environmentDecorativeRow").hidden')
        assert 'thumbnail.webp' in js('getComputedStyle(document.querySelector(".appearance-card[data-theme-id=warriors-refuge] .theme-preview")).backgroundImage')
        js('$("appearanceClose").click()')
        assert js('!performance.getEntriesByType("resource").some(r=>/(lofi-midnight|forest-retreat|kawai-cafe).*background.*webp/.test(r.name))')
        assert js('getComputedStyle(document.querySelector(".warriors-wallpaper")).filter') == 'none'
        assert js('getComputedStyle(document.querySelector(".warriors-wallpaper")).opacity') == '1'
        # Confirm display encoding did not brighten the supplied composition.
        result = client.call('Runtime.evaluate', {'expression': '''(async()=>{
          const values=[];for(const name of ['Cavaleiro Solitário no Pântano Sombrio.webp','background.webp']){
            const image=new Image();image.src=new URL('assets/themes/warriors-refuge/'+name,location.href);await image.decode();
            const canvas=document.createElement('canvas');canvas.width=image.naturalWidth;canvas.height=image.naturalHeight;
            const c=canvas.getContext('2d');c.drawImage(image,0,0);const p=c.getImageData(0,0,canvas.width,canvas.height).data;
            let light=0;for(let i=0;i<p.length;i+=4)light+=(.2126*p[i]+.7152*p[i+1]+.0722*p[i+2])/255;
            values.push({width:canvas.width,height:canvas.height,light:light/(p.length/4)});
          }return values;})()''', 'awaitPromise':True,'returnByValue':True})
        assert 'exceptionDetails' not in result, result
        images = result['result']['value']
        assert all((v['width'],v['height']) == (1671,941) for v in images)
        assert abs(images[0]['light']-images[1]['light']) < .005, images

        js('$("startPauseBtn").click();uiTick();window.refugeClock=$("timeDisplay").textContent;window.refugeNode=$("timeDisplay");PomodoroThemes.setEnvironmentSettings({panelOpacity:53,dim:7,blur:12,intensity:"full",decorativeHUD:false})')
        expected = js('PomodoroThemes.getEnvironmentSettings()')
        other_settings = {}
        for i, theme in enumerate(['lofi-midnight','forest-retreat','kawaii-cafe']):
            js(f'PomodoroThemes.setTheme({json.dumps(theme)});PomodoroThemes.setEnvironmentSettings({{panelOpacity:{63+i},dim:{20+i},blur:{4+i},intensity:"off"}})')
            other_settings[theme] = js('PomodoroThemes.getEnvironmentSettings()')
            assert js('getComputedStyle(document.querySelector(".warriors-timer-decoration")).display') == 'none'
            assert js('getComputedStyle(document.querySelector(".warriors-hud-flame")).animationPlayState') == 'paused'
        for theme in ['dark','warriors-refuge',*other_settings,'warriors-refuge']:
            js(f'PomodoroThemes.setTheme({json.dumps(theme)})')
            assert js('$("timeDisplay")===refugeNode && $("timeDisplay").textContent===refugeClock && document.documentElement.dataset.running==="true"')
            if theme in other_settings:
                assert js('PomodoroThemes.getEnvironmentSettings()') == other_settings[theme]
        assert js('PomodoroThemes.getEnvironmentSettings()') == expected
        js('$("startPauseBtn").click()')
        reload()
        assert js('PomodoroThemes.getTheme()') == 'warriors-refuge'
        assert js('PomodoroThemes.getEnvironmentSettings()') == expected
        js('$("resetBtn").click();PomodoroThemes.resetEnvironment()')
        for width,height in [(1440,1000),(390,844)]:
            client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=height,deviceScaleFactor=1,mobile=width<601))
            for enabled in [False,True]:
                js('$("themeBtn").click();$("environmentDecorativeHUD").checked='+str(enabled).lower()+';$("environmentDecorativeHUD").dispatchEvent(new Event("change"));$("appearanceClose").click()')
                for selector in ['.warriors-timer-decoration','.warriors-task-decoration']:
                    assert js(f'getComputedStyle(document.querySelector("{selector}")).display') == ('block' if enabled else 'none')
                assert js('[...document.querySelectorAll(".warriors-timer-decoration,.warriors-task-decoration")].every(n=>n.inert && n.getAttribute("aria-hidden")==="true" && getComputedStyle(n).pointerEvents==="none")')
                assert js('document.documentElement.scrollWidth<=innerWidth')
                capture(f'warriors-{width}-hud-{"on" if enabled else "off"}.png')

        js('for(let i=0;i<24;i++){$("taskInput").value="Reading notes "+i;$("taskForm").requestSubmit()}')
        for width in [1440,768,390,320,280]:
            client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=950,deviceScaleFactor=1,mobile=width<601))
            assert js('document.documentElement.scrollWidth<=innerWidth'), width
            assert js('$("taskList").scrollHeight>$("taskList").clientHeight')
            js('window.refugeForm=$("taskForm").getBoundingClientRect().toJSON();window.refugeHeight=document.querySelector(".tasks").getBoundingClientRect().height;PomodoroThemes.setEnvironmentSettings({decorativeHUD:false})')
            assert js('JSON.stringify($("taskForm").getBoundingClientRect().toJSON())===JSON.stringify(refugeForm)')
            assert js('refugeHeight-document.querySelector(".tasks").getBoundingClientRect().height') >= 100
            js('PomodoroThemes.setEnvironmentSettings({decorativeHUD:true})')
            assert js('(()=>{const s=document.querySelector(".warriors-scene").getBoundingClientRect(),e=document.querySelector(".warriors-effects").getBoundingClientRect();return Math.abs(s.width/s.height-1671/941)<.002 && s.left<=.1 && s.right>=document.documentElement.clientWidth-.1 && s.top<=.1 && s.bottom>=innerHeight-.1 && Math.abs(s.width-e.width)<.1 && Math.abs(s.height-e.height)<.1})()')
        capture('warriors-mobile-populated.png')

        print('Checking Refuge composited contrast, custom timer colors, dialogs and motion.', flush=True)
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
            assert js('getComputedStyle(document.querySelector(".warriors-timer-decoration")).color') == stroke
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
            assert js('document.querySelector("#appearanceOptions-warriors-refuge-description").textContent===PomodoroI18n.t("appearance.warriors-refugeDescription")')
            check(client,['#appearanceTitle','.theme-description'])
            if locale=='en': capture('warriors-appearance-mobile.png')
            js('$("appearanceClose").click();$("methodBtn").click()')
            settle()
            check(client,['#methodTitle','.method-dialog label'])
            if locale=='en': capture('warriors-methods-mobile.png')
            js('$("methodDialog").close();$("analyticsBtn").click()')
            settle()
            assert js('$("analyticsDialog").scrollWidth<=$("analyticsDialog").clientWidth')
            assert js('[...$("analyticsDialog").querySelectorAll(".panel")].every(n=>getComputedStyle(n).backdropFilter==="none")')
            if locale=='en': capture('warriors-analytics-mobile.png')
            js('$("analyticsDialog").close();$("settingsBtn").click()')
            settle()
            check(client,['#settingsTitle','.settings-panel .setting-row > span'])
            js('$("closeSettingsBtn").click()')

        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'no-preference'}]})
        effects = [('.warriors-ember','refuge-ember'),('.warriors-firefly','refuge-firefly'),('.warriors-mist','refuge-mist'),('.warriors-steam','refuge-steam'),('.warriors-hud-flame','refuge-hud-flame'),('.warriors-hud-firefly','refuge-firefly')]
        for intensity in ['off','low','full']:
            js('PomodoroThemes.setEnvironmentSettings({intensity:'+json.dumps(intensity)+'})')
            for selector,name in effects:
                assert js(f'getComputedStyle(document.querySelector("{selector}")).animationName') == ('none' if intensity=='off' else name)
        js('$("startPauseBtn").click();uiTick();window.refugeClock=$("timeDisplay").textContent;Object.defineProperty(document,"hidden",{configurable:true,get:()=>true});document.dispatchEvent(new Event("visibilitychange"))')
        for selector,_ in effects:
            assert js(f'getComputedStyle(document.querySelector("{selector}")).animationPlayState') == 'paused'
        assert js('document.documentElement.dataset.running') == 'true'
        js('delete document.hidden;document.dispatchEvent(new Event("visibilitychange"));uiTick();$("startPauseBtn").click()')
        assert js('$("timeDisplay").textContent!==refugeClock')
        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        for selector,_ in effects:
            assert js(f'getComputedStyle(document.querySelector("{selector}")).animationName') == 'none'
        js('dispatchEvent(new StorageEvent("storage",{key:"pomodoro.environment.warriors-refuge.v1",newValue:"corrupt"}))')
        assert js('PomodoroThemes.getEnvironmentSettings()') == defaults
        client.call('Network.enable')
        client.call('Network.setCacheDisabled',{'cacheDisabled':True})
        client.call('Network.setBlockedURLs',{'urls':['*assets/themes/warriors-refuge/background*.webp']})
        reload()
        assert 'radial-gradient' in js('getComputedStyle(document.querySelector(".warriors-scene")).backgroundImage')
        check(client,['.time','.section-description','.session-label'])
        js('$("resetBtn").click();$("startPauseBtn").click();uiTick();$("startPauseBtn").click()')
        assert js('$("timeDisplay").textContent') == '24:59'
        capture('warriors-missing-wallpaper.png')
        assert js('uiErrors') == [], js('uiErrors')
        assert hashlib.sha256(source.read_bytes()).hexdigest() == digest
        print('PASS: Refuge source hash/darkness/lazy loading, independent preferences, active timer, inert toggleable animated HUD, empty/large lists, custom colors/glow, minimum-opacity contrast, locales/dialogs, normalized crops, hidden/reduced-motion/static mode and missing-wallpaper fallback.',flush=True)
    finally:
        client.call('Network.setBlockedURLs',{'urls':[]})
        client.call('Network.setCacheDisabled',{'cacheDisabled':False})
        client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        js('localStorage.clear();Object.entries('+json.dumps(saved)+').forEach(([k,v])=>localStorage.setItem(k,v))')
        reload()
