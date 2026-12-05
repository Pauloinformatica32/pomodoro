"""Expanded appearance coverage, invoked by the regression suite."""
import json
import time


def run(client, capture):
    from theme_architecture_check import run as run_architecture
    run_architecture(client)
    print('Checking appearance matrix: seventeen themes, three locales, three modes and three viewports.', flush=True)
    js = client.js
    ids = js('PomodoroThemes.themes.map(t=>t.id)')
    immersive = set(js('PomodoroThemes.themes.filter(t=>t.kind==="immersive").map(t=>t.id)'))
    js('PomodoroThemes.resetTimer()')
    js('document.querySelectorAll("dialog[open]").forEach(d=>d.close()); if(!$("settingsOverlay").classList.contains("hidden"))$("closeSettingsBtn").click(); $("resetBtn").click(); PomodoroI18n.setLanguage("en")')
    # Real dialog selection persists across reload; pre-CSS bootstrap uses the same registry.
    for theme in ids:
        js('window.$=id=>document.getElementById(id)')
        js(f'$("themeBtn").click(); document.querySelector("#appearanceOptions input[value={theme}]").click(); $("appearanceClose").click()')
        assert js('PomodoroThemes.getTheme()')==theme, (theme,js('PomodoroThemes.getTheme()'))
        assert js('localStorage.getItem("pomodoro.theme.v1")')==theme
        js('window.themeReloadToken=true')
        client.reload()
        for attempt in range(100):
            time.sleep(.05)
            if js('!window.themeReloadToken && document.readyState==="complete"'): break
        else: raise AssertionError('Theme reload did not finish')
        assert js('uiThemeBeforeStyles')==theme, (theme,js('uiThemeBeforeStyles'),js('PomodoroThemes.getTheme()'),js('localStorage.getItem("pomodoro.theme.v1")'))
        assert js('PomodoroThemes.getTheme()')==theme
    js('window.$=id=>document.getElementById(id)')
    js('window.themeContrast = (fg,bg) => { const luminance = color => { const node=document.createElement("canvas");node.width=node.height=1;const canvas=node.getContext("2d");canvas.fillStyle="#ffffff";canvas.fillRect(0,0,1,1);canvas.fillStyle=color;canvas.fillRect(0,0,1,1);const values=[...canvas.getImageData(0,0,1,1).data].slice(0,3).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;}); return values[0]*.2126+values[1]*.7152+values[2]*.0722; }; const a=luminance(fg),b=luminance(bg);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05); }; window.themeStyle = selector => { const s=getComputedStyle(document.querySelector(selector)); return {fg:s.color,bg:s.backgroundColor}; }')
    for locale in ['pt-BR', 'en', 'es']:
        print(f'Appearance locale: {locale}', flush=True)
        js(f'PomodoroI18n.setLanguage("{locale}")')
        for theme in ids:
            js(f'PomodoroThemes.setTheme("{theme}")')
            for width, columns in [(1440,3),(500,2),(320,1)]:
                client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=950,deviceScaleFactor=1,mobile=width<400))
                for mode in ['focus','short','long']:
                    js(f'document.querySelector("[data-mode={mode}]").click()')
                    time.sleep(.4)
                    # Under browser load a transition may start after the fixed
                    # delay. Measure the final palette, never an intermediate frame.
                    for _ in range(100):
                        if not js('document.getAnimations().some(a=>a instanceof CSSTransition && a.playState==="running")'): break
                        time.sleep(.05)
                    else: raise AssertionError('Theme transitions did not settle')
                    assert js('document.documentElement.scrollWidth<=innerWidth'), (theme,locale,width,mode)
                    # Test actual rendered text, including the active mode and primary button.
                    if theme in immersive:
                        from rendered_contrast import check
                        check(client,['.time','.section-description','.session-label','.mode-btn.active','#startPauseBtn'])
                    for selector, background in [('.time','.panel'),('.section-description','.panel'),('.session-label','.panel'),('.mode-btn.active','.mode-btn.active'),('#startPauseBtn','#startPauseBtn')]:
                        if theme in immersive: continue  # Gradient/glass uses rendered pixels above.
                        ratio=js(f'themeContrast(getComputedStyle(document.querySelector({json.dumps(selector)})).color,getComputedStyle(document.querySelector({json.dumps(background)})).backgroundColor)')
                        assert ratio>=4.5, (theme,mode,selector,ratio,js(f"themeStyle({json.dumps(selector)})"),js(f"themeStyle({json.dumps(background)})"))
                js('$("themeBtn").focus(); $("themeBtn").click()')
                assert js('$("appearanceDialog").open && document.activeElement.value===PomodoroThemes.getTheme()')
                assert js('getComputedStyle($("appearanceOptions")).gridTemplateColumns.split(" ").length')==columns
                assert js('$("appearanceDialog").scrollWidth<=$("appearanceDialog").clientWidth')
                assert js('document.querySelectorAll("#appearanceOptions .is-selected").length')==1
                assert js('[...document.querySelectorAll("#appearanceDialog [data-i18n]")].every(n=>n.textContent===PomodoroI18n.t(n.dataset.i18n))')
                if locale=='en': capture(f'theme-selector-{theme}-{width}.png')
                # Native modal Tab confinement, Escape and focus restoration.
                js('$("appearanceReset").focus()')
                client.call('Input.dispatchKeyEvent',{'type':'keyDown','key':'Tab','code':'Tab','windowsVirtualKeyCode':9})
                assert js('$("appearanceDialog").contains(document.activeElement)')
                client.call('Input.dispatchKeyEvent',{'type':'keyDown','key':'Escape','code':'Escape','windowsVirtualKeyCode':27})
                time.sleep(.03)
                assert js('!$("appearanceDialog").open && document.activeElement.id==="themeBtn"')
                if locale=='en': capture(f'theme-page-{theme}-{width}.png')
            # Switch to a different palette before testing a real card-driven change.
            js(f'PomodoroThemes.setTheme("{"light" if theme == "dark" else "dark"}")')
            # Switching during active work must preserve the timer and every productivity key.
            js('document.querySelector("[data-mode=focus]").click(); $("startPauseBtn").click(); uiTick(); window.appearanceClock=$("timeDisplay").textContent; window.appearanceData=Object.fromEntries(Object.keys(localStorage).filter(k=>!k.includes("theme")).map(k=>[k,localStorage[k]])); $("themeBtn").click()')
            js(f'document.querySelector("#appearanceOptions input[value={theme}]").click(); $("appearanceClose").click()')
            assert js('$("timeDisplay").textContent===appearanceClock && document.documentElement.dataset.running==="true"')
            assert js('Object.entries(appearanceData).every(([k,v])=>localStorage[k]===v)')
            js('uiTick(); $("startPauseBtn").click()')
            assert js('$("timeDisplay").textContent!==appearanceClock')
    js('window.$=id=>document.getElementById(id); $("themeBtn").focus(); $("themeBtn").click()')
    for key,expected in [('End','quiet-library'),('Home','dark'),('ArrowRight','light')]:
        client.call('Input.dispatchKeyEvent',{'type':'keyDown','key':key,'code':key,'windowsVirtualKeyCode':{'End':35,'Home':36,'ArrowRight':39}[key]})
        assert js('PomodoroThemes.getTheme()')==expected
    client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-color-scheme','value':'light'},{'name':'prefers-reduced-motion','value':'reduce'}]})
    js('$("appearanceReset").click()')
    assert js('PomodoroThemes.getTheme()==="light" && localStorage.getItem("pomodoro.theme.v1")===null')
    client.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-color-scheme','value':'dark'},{'name':'prefers-reduced-motion','value':'reduce'}]})
    # matchMedia change events are asynchronous; a busy screenshot/compositor
    # queue can exceed 100 ms. Await the actual system event's outcome while
    # retaining the exact theme assertion and a bounded failure timeout.
    for _ in range(100):
        if js('matchMedia("(prefers-color-scheme: dark)").matches && PomodoroThemes.getTheme()==="dark"'):
            break
        time.sleep(.05)
    assert js('PomodoroThemes.getTheme()')=='dark'
    assert js('getComputedStyle($("ringFg")).transitionDuration')=='0s'
    js('$("appearanceClose").click()')
    js('$("settingsBtn").click(); $("focusInput").value=31; $("appearanceOpen").focus(); $("appearanceOpen").click(); document.querySelector("#appearanceOptions input[value=light]").click(); $("appearanceClose").click()')
    assert js('document.activeElement.id==="appearanceOpen" && $("focusInput").value==="31" && document.querySelector("#themeOptions input:checked").value==="light"')
    js('$("closeSettingsBtn").click()')
    assert js('uiErrors')==[]
    print('PASS: seventeen themes, three locales/modes, desktop/mobile, preview grids, rendered text contrast, modal keyboard/focus, active sessions, persistence, system reset and reduced motion.')
