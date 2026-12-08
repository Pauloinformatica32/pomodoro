"""Study method, Flowtime and observational comparison browser checks."""
import time


def run(client, capture):
    js=client.js
    def reload():
        client.reload();time.sleep(.5)
        js('window.$=id=>document.getElementById(id);window.P=PomodoroMethods;window.A=PomodoroAnalyticsStore')
    reload()
    js('if($("analyticsDialog").open)PomodoroAnalytics.close();$("resetBtn").click();localStorage.removeItem("pomodoro.methods.v1");localStorage.removeItem("pomodoro.settings.v1");localStorage.removeItem("pomodoro.tasks.preferences.v1");localStorage.setItem("pomodoro.tasks.v1","[]");A.clear()')
    reload()
    assert js('P.current().id')=='classic'
    assert js('$("timeDisplay").textContent')=='25:00'
    assert js('P.list().length')==7
    assert js('P.preferences().ratings || P.preferences().recommendations') is False
    js('$("settingsBtn").click();$("soundInput").checked=false;$("saveSettingsBtn").click();PomodoroI18n.setLanguage("en");window.confirm=()=>true')
    for method,focus,short,long,cycles in [('classic',25,5,15,4),('microfocus',12,3,3,1),('structured',24,6,6,1),('extended',50,10,10,1),('immersion',90,20,20,1),('custom',25,5,15,4)]:
        assert js(f'P.apply("{method}")')
        for mode,minutes in [('focus',focus),('short',short),('long',long)]:
            js(f'document.querySelector("[data-mode={mode}]").click()')
            assert js('$("timeDisplay").textContent')==f'{minutes:02}:00'
        assert js('P.current().cycles')==cycles
    js('P.apply("classic")')
    for index in range(4):
        js('$("startPauseBtn").click();uiNow+=1499000;uiTick()')
        assert js('document.querySelector(".mode-btn.active").dataset.mode')==('long' if index==3 else 'short')
        js(f'$("startPauseBtn").click();uiNow+={899000 if index==3 else 299000};uiTick()')
        assert js('document.querySelector(".mode-btn.active").dataset.mode')=='focus'
    assert js('A.getData().sessions[0].method.focus')==25
    js('P.apply("classic",{focus:26})')
    assert js('A.getData().sessions[0].method.focus')==25
    # Confirmation must be cancellable without interrupting focus or losing partial work.
    js('$("quickDurationSelect").value="25";$("taskInput").value="Study task";$("taskForm").requestSubmit();document.querySelector(".task-focus").click();P.apply("microfocus");$("startPauseBtn").click();uiNow+=1250;uiTick();window.confirmCalls=0;window.confirm=()=>{confirmCalls++;return false};window.beforeSwitch=$("timeDisplay").textContent')
    assert js('P.apply("extended")') is False
    assert js('document.documentElement.dataset.running==="true" && $("timeDisplay").textContent===beforeSwitch && P.current().id==="microfocus"')
    js('window.confirm=()=>{confirmCalls++;return true};P.apply("extended")')
    assert js('PomodoroTasks.getTasks()[0].actualFocusMs')==2250
    assert js('A.getData().sessions.at(-1).reason')=='method'
    assert js('A.getData().sessions.at(-1).status')=='interrupted'
    assert js('A.getData().sessions.at(-1).method.id')=='microfocus'
    js('$("startPauseBtn").click();uiTick();$("startPauseBtn").click();window.confirm=()=>false')
    assert js('P.apply("structured")') is False
    js('window.confirm=()=>true;P.apply("structured",{focus:21,short:7,long:8,cycles:3});$("methodBtn").click();$("methodPresetName").value="My <b>literal</b> preset";document.querySelectorAll(".method-actions button")[2].click();window.savedMethod=$("methodChoice").value;$("methodEditor").requestSubmit()')
    assert js('P.current().id.startsWith("user-") && P.current().focus===21 && !document.querySelector("#methodBtn b")')
    saved=js('P.current()')
    reload()
    assert js('P.current()')==saved
    assert js('$("timeDisplay").textContent')=='21:00'
    # Default restoration edits the draft; applying it updates the selected preset.
    js('$("methodBtn").click();$("methodChoice").value="classic";$("methodChoice").dispatchEvent(new Event("change"));document.querySelectorAll(".method-actions button")[1].click()')
    assert js('$("methodFocus").value')=='25'
    js('$("methodEditor").requestSubmit();P.apply("flowtime")')
    assert js('$("timeDisplay").textContent')=='00:00'
    assert js('document.querySelector("[data-mode=long]").hidden')
    assert js('$("flowFinish").disabled')
    js('window.beforePomodoros=$("pomodoroCount").textContent;window.beforeTaskPomodoros=PomodoroTasks.getTasks()[0].completedPomodoros;$("startPauseBtn").click();window.oldFlowTick=uiTick;uiNow+=500;uiTick()')
    assert js('$("timeDisplay").textContent')=='00:01'
    js('uiNow+=250;$("startPauseBtn").click();window.partialFlow=PomodoroTasks.getTasks()[0].actualFocusMs;oldFlowTick();uiNow+=60000;$("startPauseBtn").click();window.beforeFlowSwitch=PomodoroTasks.getTasks()[0].actualFocusMs;$("taskInput").value="Another study task";$("taskForm").requestSubmit();document.querySelectorAll(".task-focus")[1].click();uiNow+=6000000;uiTick();$("flowFinish").click()')
    assert js('PomodoroTasks.getTasks()[0].actualFocusMs===beforeFlowSwitch && PomodoroTasks.getTasks()[1].actualFocusMs===6001000')
    assert js('$("flowBreakDialog").open')
    assert js('$("flowBreakMinutes").value')=='20'
    assert js('A.getData().sessions.at(-1).status==="completed" && A.getData().sessions.at(-1).reason==="manual" && A.getData().sessions.at(-1).method.kind==="flowtime"')
    assert js('$("pomodoroCount").textContent===beforePomodoros && PomodoroTasks.getTasks()[0].completedPomodoros===beforeTaskPomodoros')
    assert js('$("sessionFeedback").hidden')
    assert js('PomodoroAnalyticsModel.aggregate(A.getData(),{start:"2000-01-01",end:"2099-12-31"}).completedSessions')==4
    assert js('P.suggestBreak(1,.2)===1 && P.suggestBreak(60000,1)===120')
    js('$("flowBreakMinutes").value=7;PomodoroI18n.setLanguage("es")')
    assert js('$("flowBreakMinutes").value')=='7'
    assert '?' not in js('$("flowRule").textContent')
    js('$("flowBreakForm").requestSubmit();$("flowFinish").click()')
    assert js('$("timeDisplay").textContent')=='07:00'
    js('uiNow+=419000;uiTick()')
    assert js('$("timeDisplay").textContent')=='00:00'
    # Optional ratings are explicit, bounded, and retained after opting out.
    js('P.preferences({ratings:true,recommendations:false,preferredMinutes:25,preferredKind:"any"});$("startPauseBtn").click();uiTick();uiTick();$("startPauseBtn").click();$("flowFinish").click();document.querySelector("#flowBreakForm button[type=button]").click()')
    assert js('$("sessionFeedback").hidden') is False
    js('$("sessionConcentration").value=4;$("sessionFatigue").value=3;$("sessionFeedback").requestSubmit();window.ratedId=A.getData().sessions.at(-1).id')
    assert js('A.getData().sessions.at(-1).ratings')=={'concentration':4,'fatigue':3}
    assert js('A.setRatings(ratedId,{concentration:6,fatigue:2})') is False
    js('P.preferences({ratings:false,recommendations:false,preferredMinutes:25,preferredKind:"any"})')
    assert js('A.setRatings(ratedId,{concentration:2,fatigue:2})') is False
    assert js('A.getData().sessions.at(-1).ratings.concentration')==4
    # Reset, skip, task switching and reload keep actual time without manual completions.
    js('document.querySelector("[data-mode=focus]").click();$("startPauseBtn").click();uiTick();$("skipBtn").click()')
    assert js('A.getData().sessions.at(-1).status==="interrupted" && A.getData().sessions.at(-1).reason==="skip"')
    js('document.querySelector("[data-mode=focus]").click();$("startPauseBtn").click();uiTick();PomodoroTimer.checkpoint();window.recordedActual=PomodoroTasks.getTasks()[0].actualFocusMs;sessionStorage.setItem("methodActual",recordedActual)')
    reload()
    assert js('P.current().id')=='flowtime'
    assert js('$("timeDisplay").textContent')=='00:00'
    assert js('A.getData().sessions.at(-1).status')=='interrupted'
    assert js('PomodoroTasks.getTasks()[0].actualFocusMs===Number(sessionStorage.getItem("methodActual"))')
    js('document.querySelector(".task-item > input").click();window.methodRows=PomodoroStudyAnalytics.compare(A.getData(),{start:"2000-01-01",end:"2099-12-31"})')
    assert js('methodRows.filter(v=>v.method?.id==="flowtime")[0].manual')==2
    assert js('methodRows.some(v=>v.taskCompletions>0 && v.planningSamples>0)')
    js('window.legacy=A.getData();legacy.sessions=[{...legacy.sessions[0],id:"legacy-session"}];delete legacy.sessions[0].method;delete legacy.sessions[0].ratings;legacy.events=[]')
    assert js('A.validate(legacy).sessions[0].method') is None
    assert js('(()=>{let d=A.getData();d.sessions[0].method.focus=-1;try{A.validate(d)}catch{return true}})()')
    # Suggestions use minimum sample sizes and preferences, never total time ranking.
    js('window.prototypeSession=A.getData().sessions.find(s=>s.type==="focus"&&s.segments.length);window.synthetic={...A.getData(),sessions:Array.from({length:9},(_,i)=>({...prototypeSession,id:"suggest-"+i,status:"completed",method:P.config("microfocus")})),events:[]};window.pref={recommendations:true,preferredMinutes:12,preferredKind:"countdown"}')
    assert js('PomodoroStudyAnalytics.suggest(synthetic,pref).state')=='insufficient'
    js('synthetic.sessions=Array.from({length:10},(_,i)=>({...prototypeSession,id:"suggest-"+i,status:i===0?"interrupted":"completed",method:P.config(i<5?"microfocus":"immersion")}))')
    assert js('PomodoroStudyAnalytics.suggest(synthetic,pref).method.id')=='microfocus'
    assert js('PomodoroStudyAnalytics.suggest(synthetic,{...pref,recommendations:false}).state')=='disabled'
    # Dialog translations retain drafts and preserve the running timer.
    js('window.confirm=()=>true;P.apply("classic");$("startPauseBtn").click();$("methodBtn").click();$("methodFocus").value=31;window.methodClock=$("timeDisplay").textContent')
    for locale in ['pt-BR','en','es']:
        js(f'PomodoroI18n.setLanguage("{locale}")')
        assert js('$("methodFocus").value')=='31'
        for theme in ['dark', 'light', 'midnight', 'graphite', 'lavender', 'sage', 'coffee', 'ocean', 'ivory', 'rosewood', 'lofi-midnight', 'forest-retreat', 'kawaii-cafe', 'warriors-refuge', 'lunar-dreams', 'cosmic-serenity', 'underwater-sanctuary', 'quiet-library']:
            js(f'PomodoroThemes.setTheme("{theme}")')
            for width in [320,375,768,1440]:
                client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=950,deviceScaleFactor=1,mobile=width<400))
                assert js('$("methodDialog").scrollWidth <= $("methodDialog").clientWidth && document.documentElement.scrollWidth<=innerWidth')
            if locale=='en':capture(f'method-dialog-{theme}.png')
        assert js('document.documentElement.dataset.running')=='true'
    js('uiTick()')
    assert js('$("timeDisplay").textContent')=='24:59'
    client.call('Input.dispatchKeyEvent',{'type':'keyDown','key':'Escape','code':'Escape','windowsVirtualKeyCode':27});time.sleep(.1)
    assert js('!$("methodDialog").open && document.activeElement.id==="methodBtn"')
    js('$("analyticsBtn").click();$("analyticsTab-studyMethods").click()')
    assert js('!!document.querySelector("#analyticsContent table")')
    for locale in ['pt-BR','en','es']:
        js(f'PomodoroI18n.setLanguage("{locale}")')
        assert js('$("analyticsTab-studyMethods").textContent===PomodoroI18n.t("analytics.studyMethods")')
        for width in [320,768,1440]:
            client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=950,deviceScaleFactor=1,mobile=width==320))
            assert js('$("analyticsDialog").scrollWidth<=$("analyticsDialog").clientWidth')
    js('PomodoroI18n.setLanguage("en");$("analyticsDialog").scrollTop=0')
    capture('method-analytics-desktop.png')
    js('$("analyticsClose").click();$("resetBtn").click();P.apply("flowtime");$("startPauseBtn").click();uiNow+=89000;uiTick()')
    client.call('Emulation.setDeviceMetricsOverride',dict(width=375,height=844,deviceScaleFactor=1,mobile=True))
    capture('method-flowtime-mobile.png')
    # Method-local long-break progress survives reloads and excludes other presets.
    js('$("resetBtn").click();window.confirm=()=>true;P.apply("microfocus");$("startPauseBtn").click();uiNow+=719000;uiTick();P.apply("classic");$("startPauseBtn").click();uiNow+=1499000;uiTick();$("skipBtn").click()')
    reload()
    assert js('P.cycleProgress()')==1
    for completed in [2,3,4]:
        js('$("startPauseBtn").click();uiNow+=1499000;uiTick()')
        assert js('document.querySelector(".mode-btn.active").dataset.mode')==('long' if completed==4 else 'short')
        if completed<4:js('$("skipBtn").click()')
    js('$("resetBtn").click();localStorage.setItem("pomodoro.methods.v1","{broken");localStorage.setItem("pomodoro.settings.v1",JSON.stringify({focus:37,short:7,long:17,cycles:3,sound:false}))')
    reload()
    assert js('P.current().id==="custom" && P.current().focus===37 && P.current().short===7 && P.current().cycles===3')
    assert js('$("timeDisplay").textContent')=='37:00'
    assert js('P.apply("classic",{kind:"flowtime"})') is False
    assert js('uiErrors')==[]
    print('PASS: all method defaults/cycles, editable snapshots, confirmation, custom presets, Flowtime timing/breaks, optional ratings, legacy migration, recommendations, translations, responsive dialogs and method analytics.')


if __name__=='__main__':
    import os,sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parent));os.environ['POMODORO_METHODS_ONLY']='1'
    from browser_check import main
    main()
