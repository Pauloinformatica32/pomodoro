"""Underwater Sanctuary, responsive navigation and reduced-motion regressions."""
import json


def run(client, capture):
    js = client.js
    original_theme = js('PomodoroThemes.getTheme()')
    original_language = js('PomodoroI18n.getLanguage()')
    original_underwater_environment = js('localStorage.getItem("pomodoro.environment.underwater-sanctuary.v1")')
    original_viewport = js('({width:innerWidth,height:innerHeight,deviceScaleFactor:devicePixelRatio,mobile:matchMedia("(pointer:coarse)").matches})')
    original_data = js('Object.fromEntries(Object.entries(localStorage).filter(([k])=>["pomodoro.settings.v1","pomodoro.tasks.v1","pomodoro.methods.v1"].includes(k)))')
    js('document.querySelectorAll("dialog[open]").forEach(d=>d.close());if(!$("settingsOverlay").classList.contains("hidden"))$("closeSettingsBtn").click();PomodoroI18n.setLanguage("en");PomodoroThemes.setTheme("dark");localStorage.removeItem("pomodoro.environment.underwater-sanctuary.v1");PomodoroThemes.setTheme("underwater-sanctuary")')

    assert js('PomodoroThemes.themes.find(t=>t.id==="underwater-sanctuary").kind') == 'immersive'
    assert js('PomodoroThemes.getEnvironmentSettings().intensity') == 'low'
    assert js('getComputedStyle(document.querySelector(".underwater-scene")).display') == 'block'
    assert js('getComputedStyle(document.querySelector(".underwater-wallpaper")).backgroundImage.includes("/assets/themes/underwater-sanctuary/background.svg")')
    assert js('getComputedStyle(document.querySelector(".midnight-wallpaper")).backgroundImage') == 'none'
    assert js('[...document.querySelectorAll("[data-theme-decoration], [data-theme-decoration] *")].every(n=>getComputedStyle(n).pointerEvents==="none")')
    assert js('getComputedStyle(document.querySelector(".underwater-fish-a")).animationName') == 'underwater-fish-drift'

    background = js('getComputedStyle(document.querySelector(".underwater-wallpaper")).backgroundImage')
    url = background[5:-2]
    decoded = client.call('Runtime.evaluate', {'expression': '(async()=>{const r=await fetch('+json.dumps(url)+');const i=new Image();i.src='+json.dumps(url)+';await i.decode();return {status:r.status,width:i.naturalWidth,height:i.naturalHeight}})()', 'returnByValue': True, 'awaitPromise': True})['result']['value']
    assert decoded == {'status': 200, 'width': 1672, 'height': 941}, decoded

    for locale, expected in [('pt-BR', ['Foco','Tarefas','Métodos','Estatísticas']), ('en', ['Focus','Tasks','Methods','Insights']), ('es', ['Enfoque','Tareas','Métodos','Estadísticas'])]:
        js(f'PomodoroI18n.setLanguage({json.dumps(locale)})')
        assert js('[...document.querySelectorAll("#primaryNav .nav-link span")].map(n=>n.textContent)') == expected
        assert js('Array.from(document.querySelectorAll("[data-i18n]")).every(n=>n.textContent===PomodoroI18n.t(n.dataset.i18n))')
        for attribute in ['aria-label', 'title', 'placeholder', 'content']:
            assert js(f'Array.from(document.querySelectorAll("[data-i18n-{attribute}]")).every(n=>n.getAttribute("{attribute}")===PomodoroI18n.t(n.getAttribute("data-i18n-{attribute}")))')
        assert js('document.querySelector(".sidebar").getAttribute("aria-label")==PomodoroI18n.t("nav.label")')
    js('PomodoroI18n.setLanguage("en")')

    js('$("sidebarToggle").click()')
    assert js('$("sidebarToggle").getAttribute("aria-expanded")==="false" && document.querySelector(".app").classList.contains("nav-collapsed")')
    js('$("sidebarToggle").click()')
    assert js('$("sidebarToggle").getAttribute("aria-expanded")==="true"')
    js('document.querySelector("[data-nav-action=methods]").click()')
    assert js('$("methodDialog").open')
    js('document.querySelector(".method-heading button").click();$("analyticsBtn").click()')
    assert js('$("analyticsDialog").open')
    assert js('PomodoroAnalyticsStore.getData().sessions.length===0 && PomodoroAnalyticsStore.getData().events.length===0')
    js('$("analyticsClose").click()')

    for width, height, mobile in [(1440, 960, False), (768, 900, False), (390, 844, True), (320, 740, True)]:
        client.call('Emulation.setDeviceMetricsOverride', dict(width=width, height=height, deviceScaleFactor=1, mobile=mobile))
        assert js('document.documentElement.scrollWidth<=innerWidth'), (width, js('document.documentElement.scrollWidth'), js('innerWidth'))
        assert js('document.querySelector(".sidebar").getBoundingClientRect().right<=innerWidth+1')
        if width in (1440, 390):
            capture(f'underwater-sanctuary-{width}.png')

    client.call('Emulation.setEmulatedMedia', {'features': [{'name':'prefers-reduced-motion','value':'reduce'}]})
    assert js('getComputedStyle(document.querySelector(".underwater-fish-a")).animationName') == 'none'
    assert js('getComputedStyle(document.querySelector(".underwater-bubble-a")).animationName') == 'none'
    assert js('getComputedStyle(document.querySelector(".underwater-timer-wave")).animationName') == 'none'
    client.call('Emulation.setEmulatedMedia', {'features': [{'name':'prefers-reduced-motion','value':'no-preference'}]})

    js('PomodoroThemes.setTheme("dark")')
    assert js('getComputedStyle(document.querySelector(".underwater-scene")).display') == 'none'
    assert js('getComputedStyle(document.querySelector(".underwater-wallpaper")).backgroundImage') == 'none'
    assert js('Object.fromEntries(Object.entries(localStorage).filter(([k])=>["pomodoro.settings.v1","pomodoro.tasks.v1","pomodoro.methods.v1"].includes(k)))') == original_data
    assert js('uiErrors') == []

    if original_underwater_environment is None:
        js('localStorage.removeItem("pomodoro.environment.underwater-sanctuary.v1")')
    else:
        js('localStorage.setItem("pomodoro.environment.underwater-sanctuary.v1",'+json.dumps(original_underwater_environment)+')')
    js(f'PomodoroThemes.setTheme({json.dumps(original_theme)});PomodoroI18n.setLanguage({json.dumps(original_language)})')
    client.call('Emulation.setDeviceMetricsOverride', original_viewport)
    print('PASS: underwater artwork loading, theme isolation, navigation actions, 3 locales, desktop/tablet/mobile overflow and reduced motion.', flush=True)
