"""Independent timer appearance regression checks, using the existing CDP harness."""
import json
import time


def run(client, capture):
    js=client.js
    print('Checking independent timer colors, validation, persistence and live sessions.',flush=True)
    def reload():
        client.call('Page.reload')
        time.sleep(.6)
        js('window.$=id=>document.getElementById(id)')
    def choose(mode):
        js(f'document.querySelector("[name=timer-color-mode][value={mode}]").click()')
    def edit(key,color):
        js(f'$("timerHex-{key}").focus(); $("timerHex-{key}").value={json.dumps(color)}; $("timerHex-{key}").dispatchEvent(new Event("input",{{bubbles:true}}))')
    def stroke():
        js('getComputedStyle($("ringFg")).stroke')
        time.sleep(.35)
        return js('getComputedStyle($("ringFg")).stroke')
    def rgb(color):
        return 'rgb('+', '.join(str(int(color[i:i+2],16)) for i in (1,3,5))+')'
    js('window.$=id=>document.getElementById(id); document.querySelectorAll("dialog[open]").forEach(d=>d.close()); if(!$("settingsOverlay").classList.contains("hidden"))$("closeSettingsBtn").click(); $("resetBtn").click(); PomodoroThemes.resetTimer(); PomodoroThemes.setTheme("sage"); document.querySelector("[data-mode=focus]").click()')
    time.sleep(.3)
    js('window.timerUnrelated=()=>JSON.stringify([getComputedStyle(document.documentElement).getPropertyValue("--accent"),getComputedStyle(document.querySelector(".tasks")).backgroundColor,getComputedStyle(document.querySelector(".brand-mark")).color,getComputedStyle($("analyticsDialog")).backgroundColor,getComputedStyle(document.querySelector(".task-form button")).color,getComputedStyle(document.querySelector(".time")).color]);window.unrelatedBefore=timerUnrelated();$("startPauseBtn").click();uiTick();window.timerData=Object.fromEntries(Object.keys(localStorage).filter(k=>!k.includes("Appearance")&&!k.includes("theme")).map(k=>[k,localStorage[k]])); window.timerClock=$("timeDisplay").textContent; $("themeBtn").focus();$("themeBtn").click()')
    choose('single'); edit('single','#ABC')
    assert js('PomodoroThemes.getTimerSettings().single')=='#aabbcc'
    assert stroke()==rgb('#aabbcc')
    for mode in ['focus','short','long']:
        js(f'document.querySelector("[data-preview-mode={mode}]").click()')
        assert js('document.documentElement.dataset.sessionMode')=='focus'
        assert js('$("timeDisplay").textContent')==js('timerClock')
        assert js('getComputedStyle(document.querySelector(".timer-preview-ring")).stroke')==rgb('#aabbcc')
    assert js('document.documentElement.dataset.running')=='true'
    assert js('timerUnrelated()===unrelatedBefore'), (js('unrelatedBefore'),js('timerUnrelated()'))
    assert js('Object.entries(timerData).every(([k,v])=>localStorage[k]===v)')
    for invalid in ['','#12','#12xz90','red','#12345678','<svg>']:
        before=js('localStorage.getItem("pomodoro.timerAppearance.v1")')
        edit('single',invalid)
        assert js('$("timerHex-single").getAttribute("aria-invalid")')=='true'
        assert not js('$("timerValidation-single").hidden')
        assert stroke()==rgb('#aabbcc')
        assert js('localStorage.getItem("pomodoro.timerAppearance.v1")')==before
    edit('single','#234567')
    assert js('$("timerHex-single").getAttribute("aria-invalid")')=='false'
    assert js('$("timerValidation-single").hidden')
    choose('individual')
    colors={'focus':'#91b5d6','short':'#a3c9b1','long':'#ddb59a'}
    for mode,color in colors.items():edit(mode,color)
    for mode,color in colors.items():
        js(f'document.querySelector("[data-preview-mode={mode}]").click()')
        assert js('getComputedStyle(document.querySelector(".timer-preview-ring")).stroke')==rgb(color)
    assert stroke()==rgb(colors['focus'])
    choose('theme'); choose('single')
    assert stroke()==rgb('#234567'), (stroke(),js('PomodoroThemes.getTimerSettings()'),js('getComputedStyle(document.documentElement).getPropertyValue("--timer-focus")'))
    choose('individual')
    assert js('PomodoroThemes.getTimerSettings().long')==colors['long']
    # Native picker and curated buttons take exactly the same validated application path.
    js('$("timerPicker-focus").value="#ffffff"; $("timerPicker-focus").dispatchEvent(new Event("input"))')
    assert stroke()==rgb('#ffffff')
    js('PomodoroThemes.setTimerSettings({focus:"#777777"})')
    assert js('getComputedStyle($("startPauseBtn")).color')=='rgb(0, 0, 0)'
    js('document.querySelector("#timerEditor-focus [data-color=\\"#91b5d6\\"]").click()')
    assert stroke()==rgb(colors['focus'])
    for value,expected in [(-10,0),(0,0),(100,100),(150,100),(37,37)]:
        assert js(f'PomodoroThemes.setTimerSettings({{glow:{value}}})')
        assert js('PomodoroThemes.getTimerSettings().glow')==expected
        assert js('$("timerGlowValue").textContent')==str(expected)+'%'
    for expression in ['{glow:NaN}','{glow:Infinity}','{glow:"50"}','{focus:"purple"}','{mode:"other"}']:
        assert not js(f'PomodoroThemes.setTimerSettings({expression})')
    js('$("timerGlow").value=60;$("timerGlow").dispatchEvent(new Event("input"))')
    assert js('PomodoroThemes.getTimerSettings().glow')==60
    assert js('timerUnrelated()===unrelatedBefore'), (js('unrelatedBefore'),js('timerUnrelated()'))
    assert js('$("timeDisplay").textContent')==js('timerClock')
    js('$("appearanceClose").click();uiTick();$("startPauseBtn").click()')
    assert js('$("timeDisplay").textContent')!=js('timerClock')
    # Each real mode receives its own color. Mode changes happen only in this test setup.
    for mode,color in colors.items():
        js(f'document.querySelector("[data-mode={mode}]").click()')
        assert stroke()==rgb(color)
    for theme in js('PomodoroThemes.themes.map(t=>t.id)'):
        js(f'PomodoroThemes.setTheme("{theme}")')
        assert stroke()==rgb(colors['long'])
    # Every localized editor remains usable at narrow/mobile and desktop sizes.
    js('$("themeBtn").click();$("timerColorsTitle").scrollIntoView({block:"start"})')
    for locale in ['pt-BR','en','es']:
        js(f'PomodoroI18n.setLanguage("{locale}")')
        for width in [280,320,500,1440]:
            client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=950,deviceScaleFactor=1,mobile=width<400))
            assert js('$("appearanceDialog").scrollWidth<=$("appearanceDialog").clientWidth && document.documentElement.scrollWidth<=innerWidth')
            assert js('[...document.querySelectorAll(".timer-appearance [data-i18n]")].every(n=>n.textContent===PomodoroI18n.t(n.dataset.i18n))')
        js('$("timerColorsTitle").scrollIntoView({block:"start"})')
        capture(f'timer-colors-{locale}.png')
        js('$("timerColorPreview").scrollIntoView({block:"center"})')
        capture(f'timer-preview-{locale}.png')
    # Last control loops to Close; Shift+Tab loops back.
    js('$("timerColorsReset").focus()')
    client.call('Input.dispatchKeyEvent',{'type':'keyDown','key':'Tab','code':'Tab','windowsVirtualKeyCode':9})
    assert js('document.activeElement.id')=='appearanceClose'
    client.call('Input.dispatchKeyEvent',{'type':'keyDown','key':'Tab','code':'Tab','windowsVirtualKeyCode':9,'modifiers':8})
    assert js('document.activeElement.id')=='timerColorsReset'
    js('$("appearanceClose").click()')
    expected=js('PomodoroThemes.getTimerSettings()'); saved_theme=js('PomodoroThemes.getTheme()')
    reload()
    assert js('PomodoroThemes.getTimerSettings()')==expected
    assert js('PomodoroThemes.getTheme()')==saved_theme
    js('$("themeBtn").click();$("timerColorsReset").click()')
    assert js('PomodoroThemes.getTimerSettings().mode')=='theme'
    assert js('PomodoroThemes.getTimerSettings().glow')==24
    assert js('PomodoroThemes.getTheme()')==saved_theme
    assert js('PomodoroThemes.getTimerSettings().single')==expected['single']
    js('$("appearanceClose").click()')
    for raw in ['{broken','[]','null',json.dumps({'mode':'individual','focus':'bad','short':'#ABC','long':None,'glow':999}),json.dumps({'mode':'bad','single':12,'glow':'50'})]:
        js('localStorage.setItem("pomodoro.timerAppearance.v1",'+json.dumps(raw)+')')
        reload()
        settings=js('PomodoroThemes.getTimerSettings()')
        assert settings['mode'] in ['theme','single','individual']
        assert 0<=settings['glow']<=100
        assert all(len(settings[k])==7 and settings[k].startswith('#') for k in ['single','focus','short','long'])
        assert js('uiErrors')==[]
    js('window.nativeTimerSet=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k==="pomodoro.timerAppearance.v1")throw Error("blocked");return nativeTimerSet.call(this,k,v)};PomodoroThemes.setTimerSettings({mode:"single",single:"#a3bea5"})')
    assert not js('$("timerColorError").hidden')
    assert stroke()==rgb('#a3bea5')
    js('PomodoroThemes.setTheme("ocean")')
    assert not js('$("timerColorError").hidden')
    assert js('$("themeError").hidden')
    js('Storage.prototype.setItem=nativeTimerSet;PomodoroThemes.resetTimer()')
    assert js('$("timerColorError").hidden')
    assert js('uiErrors')==[]
    print('PASS: timer-only modes/colors, HEX validation, curated/native pickers, preview independence, glow limits, active sessions, global color isolation, persistence/corruption, reset, locales and mobile keyboard layout.',flush=True)
