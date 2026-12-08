"""Environment-specific regressions using the existing isolated CDP harness."""
import json
import re
import time


def run(client, capture):
    js = client.js
    def settle():
        # Style must be resolved before checking transitions: a background tab
        # can defer starting the ring's existing 250 ms stroke transition.
        js('getComputedStyle($("ringFg")).stroke')
        for _ in range(100):
            if not js('document.getAnimations().some(a=>a instanceof CSSTransition && a.playState==="running")'): return
            time.sleep(.05)
        raise AssertionError('Appearance transitions did not settle')
    def reload():
        js('window.environmentReloadToken=true')
        client.reload()
        for _ in range(100):
            time.sleep(.05)
            if js('!window.environmentReloadToken && document.readyState==="complete"'): break
        else: raise AssertionError('Environment reload did not finish')
        js('window.$=id=>document.getElementById(id)')

    js('document.querySelectorAll("dialog[open]").forEach(d=>d.close()); if(!$("settingsOverlay").classList.contains("hidden"))$("closeSettingsBtn").click(); $("resetBtn").click(); document.querySelector("[data-mode=focus]").click(); PomodoroThemes.setTheme("dark")')
    js('localStorage.removeItem("pomodoro.environment.v1")')
    reload()
    assert js('PomodoroThemes.getEnvironmentSettings()') == dict(panelOpacity=55,dim=18,blur=16,intensity='low')
    assert js('!performance.getEntriesByType("resource").some(r=>/background(?:-mobile)?\\.webp/.test(r.name))'), 'Minimalist theme fetched immersive artwork'
    client.call('Emulation.setEmulatedMedia', {'features': [{'name':'prefers-reduced-motion','value':'no-preference'}]})
    js('$("startPauseBtn").click();uiTick();window.environmentClock=$("timeDisplay").textContent;window.environmentData=Object.fromEntries(Object.keys(localStorage).filter(k=>!k.includes("theme")&&!k.includes("Appearance")&&!k.includes("environment")).map(k=>[k,localStorage[k]]));$("themeBtn").click();document.querySelector("#appearanceOptions input[value=lofi-midnight]").click()')
    assert js('PomodoroThemes.themes.filter(t=>t.kind==="immersive").map(t=>t.id)') == ['lofi-midnight', 'forest-retreat', 'kawaii-cafe', 'warriors-refuge', 'lunar-dreams', 'cosmic-serenity', 'underwater-sanctuary', 'quiet-library']
    assert js('!$("environmentControls").hidden && getComputedStyle($("immersiveEnvironment")).display==="block"')
    assert js('$("immersiveEnvironment").querySelectorAll(".midnight-effects").length===1 && !$("immersiveEnvironment").querySelector(".midnight-room,.ambient-cat,#room,#desk,#citylights")'), 'Old decorative objects remain'
    assert js('$("immersiveEnvironment").hasAttribute("inert") && $("immersiveEnvironment").getAttribute("aria-hidden")==="true"')
    backgrounds=[]
    for control, value, key in [('environmentOpacity',40,'panelOpacity'),('environmentDim',80,'dim'),('environmentOpacity',100,'panelOpacity'),('environmentDim',0,'dim'),('environmentOpacity',55,'panelOpacity'),('environmentBlur',0,'blur'),('environmentBlur',30,'blur'),('environmentBlur',16,'blur')]:
        js(f'$("{control}").value={value};$("{control}").dispatchEvent(new Event("input"))')
        assert js(f'PomodoroThemes.getEnvironmentSettings().{key}') == value
        assert js(f'$("{control}Value").textContent') == f'{value}{"px" if key=="blur" else "%"}'
        if key=='panelOpacity':
            backgrounds.append(js('getComputedStyle(document.querySelector(".focus-panel")).backgroundImage'))
            assert 'linear-gradient' in backgrounds[-1]
        elif key=='blur':
            assert js('getComputedStyle(document.querySelector(".focus-panel")).backdropFilter').startswith(f'blur({value}px) saturate(1.15)')
            assert js('getComputedStyle(document.querySelector(".header")).backdropFilter').startswith(f'blur({value}px) saturate(1.15)')
        else:
            assert abs(float(js('getComputedStyle(document.querySelector(".environment-dim")).opacity'))-value/100)<.001
    assert len(set(backgrounds))==3, 'Opacity did not change the actual gradient'
    assert js('getComputedStyle(document.querySelector(".focus-panel")).backgroundColor') == 'rgba(0, 0, 0, 0)', 'An opaque layer hides the wallpaper'
    assert js('getComputedStyle(document.querySelector(".environment-dim")).opacity') == '0'
    for intensity in ['off','low','full']:
        js(f'document.querySelector("[name=environment-intensity][value={intensity}]").click()')
        assert js('PomodoroThemes.getEnvironmentSettings().intensity') == intensity
        for effect, name in [('rain','midnight-rain'),('steam','midnight-steam'),('lamp','midnight-lamp')]:
            assert js(f'getComputedStyle(document.querySelector(".ambient-{effect}")).animationName') == ('none' if intensity=='off' else name)
    assert js('$("timeDisplay").textContent===environmentClock && Object.entries(environmentData).every(([k,v])=>localStorage[k]===v)')
    # Visibility handler stops only decorations. Simulated hidden state uses the
    # real DOM event, including the timer's existing checkpoint handler.
    js('Object.defineProperty(document,"hidden",{configurable:true,get:()=>true});document.dispatchEvent(new Event("visibilitychange"))')
    assert js('[...document.querySelectorAll(".ambient-rain,.ambient-steam,.ambient-lamp")].every(n=>getComputedStyle(n).animationPlayState==="paused")')
    assert js('document.documentElement.dataset.running') == 'true'
    js('delete document.hidden;document.dispatchEvent(new Event("visibilitychange"))')
    assert js('[...document.querySelectorAll(".ambient-rain,.ambient-steam,.ambient-lamp")].every(n=>getComputedStyle(n).animationPlayState==="running")')
    assert js('$("timeDisplay").textContent===environmentClock')
    js('uiTick()')
    assert js('$("timeDisplay").textContent!==environmentClock && document.documentElement.dataset.running==="true"')
    js('$("appearanceClose").click();$("startPauseBtn").click(); PomodoroThemes.setTimerSettings({mode:"single",single:"#ddb59a"})')
    for theme in ['lofi-midnight','light','sage','dark','lofi-midnight']:
        js(f'PomodoroThemes.setTheme("{theme}")')
        settle()
        assert js('getComputedStyle($("ringFg")).stroke') == 'rgb(221, 181, 154)', (theme,js('getComputedStyle($("ringFg")).stroke'),js('PomodoroThemes.getTimerSettings()'))
        assert js('$("environmentControls").hidden') == (theme!='lofi-midnight')
        assert js('getComputedStyle($("immersiveEnvironment")).display') == ('block' if theme=='lofi-midnight' else 'none')
        if theme!='lofi-midnight':
            assert js('getComputedStyle(document.querySelector(".midnight-wallpaper")).backgroundImage') == 'none'
    filters=[]
    for glow in [0,60,100]:
        js(f'PomodoroThemes.setTimerSettings({{glow:{glow}}})')
        filters.append(js('getComputedStyle($("ringFg")).filter'))
        assert js('getComputedStyle($("ringFg")).stroke') == 'rgb(221, 181, 154)'
    assert len(set(filters))==3
    assert len(re.findall(r'(?:rgba\(0, 0, 0, 0\)|color\(srgb[^)]*/ 0\))',filters[0]))==2, filters[0]
    js('PomodoroThemes.setTimerSettings({glow:24});PomodoroThemes.setEnvironmentSettings({blur:23})')
    expected=js('PomodoroThemes.getEnvironmentSettings()')
    from rendered_contrast import check
    # Sample the real composited wallpaper/gradient at the least protected setting
    # and with a dark custom timer color; retain the existing 4.5:1 threshold.
    js('PomodoroThemes.setEnvironmentSettings({panelOpacity:40,dim:0,blur:0});PomodoroThemes.setTimerSettings({single:"#111111"})')
    settle()
    check(client,['.time','.section-description','.session-label','.mode-btn.active','#startPauseBtn','.brand p','.intro > p:last-child','.timer-note'])
    js('PomodoroThemes.setTimerSettings({single:"#ddb59a"});PomodoroThemes.setEnvironmentSettings('+json.dumps(expected)+')')
    reload()
    assert js('PomodoroThemes.getEnvironmentSettings()') == expected
    assert js('$("environmentBlur").value') == '23'
    assert js('PomodoroThemes.getTheme()') == 'lofi-midnight'
    js('PomodoroThemes.resetEnvironment()')
    client.call('Emulation.setDeviceMetricsOverride',dict(width=1440,height=1000,deviceScaleFactor=1,mobile=False))
    capture('lofi-midnight-desktop.png')
    client.call('Emulation.setDeviceMetricsOverride',dict(width=390,height=844,deviceScaleFactor=1,mobile=True))
    capture('lofi-midnight-mobile.png')
    for language in ['pt-BR','en','es']:
        js(f'PomodoroI18n.setLanguage("{language}");$("themeBtn").click()')
        assert js('[...$("environmentControls").querySelectorAll("[data-i18n]")].every(n=>n.textContent===PomodoroI18n.t(n.dataset.i18n)&&!n.textContent.startsWith("environment."))')
        for width,height in [(280,850),(320,568),(390,844),(600,280),(768,850),(1440,1000),(2560,900)]:
            client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=height,deviceScaleFactor=1,mobile=width<601))
            assert js('(()=>{const scene=document.querySelector(".midnight-scene").getBoundingClientRect(),effects=document.querySelector(".midnight-effects").getBoundingClientRect();return Math.abs(scene.width/scene.height-1672/941)<.002 && scene.left<=.1 && scene.right>=document.documentElement.clientWidth-.1 && scene.top<=.1 && scene.bottom>=innerHeight-.1 && Math.abs(scene.width-effects.width)<.1 && Math.abs(scene.height-effects.height)<.1})()'), (width,height,'scene/effect alignment',js('[document.querySelector(".midnight-scene").getBoundingClientRect().toJSON(),document.querySelector(".midnight-effects").getBoundingClientRect().toJSON(),innerWidth,innerHeight,document.documentElement.clientWidth]'))
            background=js('getComputedStyle(document.querySelector(".midnight-wallpaper")).backgroundImage')
            assert ('background-mobile.webp' if width<=600 else 'background.webp') in background
            assert js('getComputedStyle(document.querySelector(".midnight-wallpaper")).backgroundSize') == 'cover'
            js('window.wallpaperProbe=new Image();wallpaperProbe.src=getComputedStyle(document.querySelector(".midnight-wallpaper")).backgroundImage.slice(5,-2)')
            for _ in range(100):
                if js('wallpaperProbe.complete && wallpaperProbe.naturalWidth>0'): break
                time.sleep(.05)
            else: raise AssertionError(('Wallpaper failed to load',background))
            assert js('wallpaperProbe.naturalWidth') == (960 if width<=600 else 1672)
            js('$("environmentTitle").scrollIntoView({block:"start"})')
            assert js('document.documentElement.scrollWidth<=innerWidth && $("appearanceDialog").scrollWidth<=$("appearanceDialog").clientWidth')
            if width in [390,1440]: capture(f'environment-{language}-{width}.png')
        js('$("appearanceClose").click()')
    client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
    for intensity in ['low','full']:
        js(f'PomodoroThemes.setEnvironmentSettings({{intensity:"{intensity}"}})')
        assert js('[...document.querySelectorAll(".ambient-rain,.ambient-steam,.ambient-lamp")].every(n=>getComputedStyle(n).animationName==="none")')
        assert js('PomodoroThemes.getEnvironmentSettings().intensity') == intensity
    client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'no-preference'}]})
    for raw in ['broken','null','[]','{"panelOpacity":-90,"dim":200,"intensity":"invalid"}','{"panelOpacity":"90","dim":null}','{"blur":-5}','{"blur":99}','{"blur":"invalid"}']:
        js('localStorage.setItem("pomodoro.environment.v1",'+json.dumps(raw)+')')
        reload()
        settings=js('PomodoroThemes.getEnvironmentSettings()')
        assert 40<=settings['panelOpacity']<=100 and 0<=settings['dim']<=80 and 0<=settings['blur']<=30 and settings['intensity']=='low'
    # Legacy explicit preferences remain byte-for-byte unchanged on load; the new
    # field is filled in memory without resetting opacity, dimming or intensity.
    legacy='{"panelOpacity":86,"dim":30,"intensity":"off"}'
    js('localStorage.setItem("pomodoro.environment.v1",'+json.dumps(legacy)+')')
    reload()
    assert js('localStorage.getItem("pomodoro.environment.v1")') == legacy
    assert js('PomodoroThemes.getEnvironmentSettings()') == dict(panelOpacity=86,dim=30,blur=16,intensity='off')
    js('$("themeBtn").click();window.glassTimerPreferences=JSON.stringify(PomodoroThemes.getTimerSettings());$("environmentReset").click()')
    assert js('PomodoroThemes.getEnvironmentSettings()') == dict(panelOpacity=55,dim=18,blur=16,intensity='low')
    assert js('JSON.stringify(PomodoroThemes.getTimerSettings())===glassTimerPreferences')
    js('$("appearanceClose").click()')
    # Exercise the real opaque base rules by omitting the supported-blur block.
    js('window.glassSheet=[...document.styleSheets].find(s=>s.href?.endsWith("/immersive.css"));window.glassFallback=document.createElement("style");glassFallback.textContent=[...glassSheet.cssRules].filter(r=>!(r instanceof CSSSupportsRule)).map(r=>r.cssText).join("\\n");glassSheet.disabled=true;document.head.append(glassFallback)')
    assert js('getComputedStyle(document.querySelector(".focus-panel")).backgroundImage') == 'none'
    fallback=js('getComputedStyle(document.querySelector(".focus-panel")).backgroundColor')
    assert fallback.startswith('rgba(45, 41, 72, ') and float(fallback.rstrip(')').split(',')[-1])>=.95, fallback
    check(client,['.time','.section-description','.session-label'])
    js('glassFallback.remove();glassSheet.disabled=false')
    js('window.environmentNativeSet=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k==="pomodoro.environment.v1")throw new Error("quota");return environmentNativeSet.call(this,k,v)};PomodoroThemes.setEnvironmentSettings({dim:40})')
    assert js('!$("environmentError").hidden && PomodoroThemes.getEnvironmentSettings().dim===40')
    js('Storage.prototype.setItem=environmentNativeSet;PomodoroThemes.resetEnvironment();PomodoroThemes.resetTimer();PomodoroThemes.setTheme("dark");PomodoroI18n.setLanguage("en")')
    # Other tabs synchronize validated preferences without affecting theme choice.
    js('dispatchEvent(new StorageEvent("storage",{key:"pomodoro.environment.v1",newValue:JSON.stringify({panelOpacity:90,dim:50,intensity:"off"})}))')
    assert js('PomodoroThemes.getEnvironmentSettings()') == dict(panelOpacity=90,dim=50,blur=16,intensity='off')
    js('dispatchEvent(new StorageEvent("storage",{key:"pomodoro.environment.v1",newValue:"invalid"}))')
    assert js('PomodoroThemes.getEnvironmentSettings()') == dict(panelOpacity=55,dim=18,blur=16,intensity='low')
    assert js('uiErrors') == []
    print('PASS: proportional/lazy responsive wallpapers, effect alignment/clipping, immersive controls, persistence/invalid settings/storage failure/sync, contrast, timer continuity, custom colors, locales/mobile/landscape/ultrawide, visibility and reduced motion.',flush=True)
