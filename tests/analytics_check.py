"""Dedicated analytics checks, also invoked by browser_check.py.
Run directly to execute the complete isolated-browser regression suite.
"""
import json
import time


def run(client, capture):
    def js(code):
        return client.js(code)

    def reload():
        client.reload()
        time.sleep(.5)
        js('window.$=id=>document.getElementById(id); window.A=PomodoroAnalyticsStore; window.M=PomodoroAnalyticsModel')

    js('$("resetBtn").click(); PomodoroAnalyticsStore.clear(); localStorage.setItem("pomodoro.tasks.v1",JSON.stringify([{id:"analytics-a",text:"Analytics A",category:"Work",priority:"high",estimatedMinutes:1},{id:"analytics-b",text:"Analytics B",category:"Study",priority:"low",estimatedMinutes:2}])); localStorage.removeItem("pomodoro.tasks.preferences.v1")')
    reload()
    assert js('A.getData().events.length') == 0, 'Legacy tasks must not fabricate dated events'
    js('PomodoroI18n.setLanguage("en"); $("settingsBtn").click(); $("focusInput").value=1; $("shortInput").value=1; $("autoStartInput").checked=false; $("soundInput").checked=false; $("saveSettingsBtn").click(); document.querySelector("[data-mode=focus]").click(); document.querySelectorAll(".task-focus")[0].click(); $("startPauseBtn").click(); uiNow+=3500; uiTick(); PomodoroTimer.checkpoint(); PomodoroTimer.checkpoint()')
    assert js('PomodoroTasks.getTask("analytics-a").actualFocusMs') == 4500
    assert js('$("timeDisplay").textContent') == '00:56'
    js('uiNow+=500; $("startPauseBtn").click(); uiNow+=120000; $("startPauseBtn").click(); for(let i=0;i<10;i++)uiTick(); uiNow+=250; document.querySelectorAll(".task-focus")[1].click(); for(let i=0;i<5;i++)uiTick(); uiNow+=500; $("resetBtn").click()')
    assert js('PomodoroTasks.getTask("analytics-a").actualFocusMs') == 15250
    assert js('PomodoroTasks.getTask("analytics-b").actualFocusMs') == 5500
    assert js('A.getData().sessions[0].status') == 'interrupted'
    assert js('A.getData().sessions[0].segments.reduce((n,c)=>n+c.ms,0)') == 20750
    js('document.querySelector("[data-mode=short]").click(); $("startPauseBtn").click(); for(let i=0;i<10;i++)uiTick(); $("resetBtn").click(); document.querySelector("[data-mode=focus]").click(); $("startPauseBtn").click(); uiNow+=59000; uiTick()')
    assert js('PomodoroTasks.getTask("analytics-b").actualFocusMs') == 65500
    assert js('A.getData().sessions.filter(s=>s.status==="completed"&&s.type==="focus").length') == 1
    assert js('A.getData().sessions.filter(s=>s.type!=="focus").flatMap(s=>s.segments).reduce((n,c)=>n+c.ms,0)') == 10000
    # Open, navigate, switch language, and close without touching the timer.
    js('document.querySelector("[data-mode=focus]").click(); $("startPauseBtn").click(); $("analyticsBtn").click()')
    assert js('$("analyticsDialog").open && document.activeElement.id==="analyticsClose"')
    for tab in ['overview', 'time', 'tasks', 'planning', 'history']:
        js(f'$("analyticsTab-{tab}").click(); uiTick()')
        assert js('document.documentElement.dataset.running') == 'true'
    assert js('$("timeDisplay").textContent') == '00:55'
    js('$("analyticsLanguage").value="es"; $("analyticsLanguage").dispatchEvent(new Event("change"))')
    assert js('$("analyticsTitle").textContent === PomodoroI18n.t("analytics.title")')
    js('$("analyticsClose").click()')
    assert js('document.activeElement.id') == 'analyticsBtn'
    js('PomodoroTimer.checkpoint(); window.analyticsBeforeReload=A.getData().sessions.reduce((n,s)=>n+s.segments.reduce((m,c)=>m+c.ms,0),0); sessionStorage.setItem("analyticsExpected",analyticsBeforeReload)')
    reload()
    assert js('A.getData().sessions.at(-1).status') == 'interrupted'
    assert js('A.getData().sessions.reduce((n,s)=>n+s.segments.reduce((m,c)=>m+c.ms,0),0) === Number(sessionStorage.getItem("analyticsExpected"))')
    reload()
    assert js('A.getData().sessions.reduce((n,s)=>n+s.segments.reduce((m,c)=>m+c.ms,0),0) === Number(sessionStorage.getItem("analyticsExpected"))')
    # Calendar boundaries use recorded local buckets, including timezone changes.
    js('window.midnightStart=new Date(2026,9,10,23,59,30).getTime(); window.midnightId=A.begin("focus",PomodoroTasks.getTask("analytics-a"),midnightStart); A.record(midnightId,"focus",PomodoroTasks.getTask("analytics-a"),midnightStart,120000); A.end("interrupted","test",midnightStart+120000)')
    assert js('A.getData().sessions.at(-1).segments.map(c=>c.ms)') == [30000, 90000]
    assert js('M.aggregate(A.getData(),{start:"2026-10-10",end:"2026-10-10"}).focus') == 30000
    assert js('M.aggregate(A.getData(),{start:"2026-10-11",end:"2026-10-11"}).focus') == 90000
    for zone in ['America/New_York', 'Asia/Tokyo', 'America/Sao_Paulo']:
        client.call('Emulation.setTimezoneOverride', {'timezoneId': zone})
        assert js('M.aggregate(A.getData(),{start:"2026-10-10",end:"2026-10-10"}).focus') == 30000
    assert js('M.range("custom","2026-02-30","2026-03-01",A.getData())') is None
    assert js('M.range("custom","2026-03-02","2026-03-01",A.getData())') is None
    assert js('M.range("week","","",A.getData(),new Date(2026,10,23,12)).start') == '2026-11-23'
    assert js('M.days("2026-03-07","2026-03-09")') == 3
    # Completion snapshots are immutable, including after edits and deletion.
    js('window.snap=PomodoroTasks.getTask("analytics-a"); snap={...snap,done:true,text:"=SUM(1,2)",estimatedMinutes:1,actualFocusMs:30000}; A.taskEvent("completed",snap); A.taskEvent("completed",{...snap,id:"plan-exact",actualFocusMs:66000}); A.taskEvent("completed",{...snap,id:"plan-over",actualFocusMs:90000}); A.taskEvent("completed",{...snap,id:"no-estimate",estimatedMinutes:0}); A.taskEvent("updated",{...snap,estimatedMinutes:50}); A.taskEvent("deleted",snap); window.rangeAll={start:"2000-01-01",end:"2099-12-31"}')
    plan = js('M.planning(A.getData(),rangeAll)')
    assert len(plan['rows']) == 3 and plan['below'] == plan['within'] == plan['above'] == 1
    assert plan['estimated'] == 3 and abs(plan['actual']-3.1) < 1e-8
    assert abs(plan['mae']-(.5+.1+.5)/3) < 1e-8
    js('document.querySelectorAll(".task-item > input")[1].click(); document.querySelectorAll(".task-item > input")[1].click(); document.querySelectorAll(".task-delete")[0].click()')
    assert js('A.getData().events.some(e=>e.type==="reopened")')
    assert js('A.getData().sessions.some(s=>s.segments.some(c=>c.task?.text==="Analytics A"))')
    backup = js('A.exportJSON()')
    count = js('A.getData().sessions.length + A.getData().events.length')
    result = js('A.importJSON('+json.dumps(backup)+')')
    assert result == {'count': 0, 'duplicates': count}
    assert js('(()=>{try{A.importJSON("{broken")}catch{return true}})()')
    assert js('(()=>{const d=A.getData();d.sessions[0].segments[0].ms=-1;try{A.importJSON(JSON.stringify(d))}catch{return true}})()')
    assert js('A.getData().sessions.length+A.getData().events.length') == count
    # Explicitly flush only at checkpoints; a burst of ticks must not write each second.
    js('window.analyticsWrites=0; window.taskWrites=0; window.originalAnalyticsSet=Storage.prototype.setItem; Storage.prototype.setItem=function(key,value){if(key==="pomodoro.analytics.v1")analyticsWrites++;if(key==="pomodoro.tasks.v1")taskWrites++;return originalAnalyticsSet.call(this,key,value)}; document.querySelectorAll(".task-focus")[0].click(); $("startPauseBtn").click(); window.writesAtStart=analyticsWrites; for(let i=0;i<10;i++)uiTick()')
    assert js('analyticsWrites-writesAtStart') < 3
    js('$("startPauseBtn").click(); Storage.prototype.setItem=originalAnalyticsSet; window.tasksBeforeClear=localStorage.getItem("pomodoro.tasks.v1"); window.settingsBeforeClear=localStorage.getItem("pomodoro.settings.v1"); window.preferencesBeforeClear=localStorage.getItem("pomodoro.tasks.preferences.v1")')
    # Quota failure preserves memory, allows backup export, and fails import atomically.
    js('Storage.prototype.setItem=function(key,value){if(key==="pomodoro.analytics.v1")throw Error("quota");return originalAnalyticsSet.call(this,key,value)}; A.taskEvent("updated",snap)')
    assert js('A.getWarning()') == 'analytics.storageError'
    assert js('A.exportJSON().includes("=SUM")')
    assert js('(()=>{try{A.importJSON(A.exportJSON())}catch(e){return e.message}})()') == 'storage'
    js('Storage.prototype.setItem=originalAnalyticsSet; A.flush(); $("analyticsBtn").click(); $("analyticsPeriod").value="all"; $("analyticsPeriod").dispatchEvent(new Event("change"))')
    assert "'=SUM" in js('PomodoroAnalytics.exportCSV()'), 'CSV formula injection must be neutralized'
    # Native file import path also validates and reports duplicates.
    js('window.importFile=new File([A.exportJSON()],"backup.json",{type:"application/json"}); window.transfer=new DataTransfer(); transfer.items.add(importFile); $("analyticsImportFile").files=transfer.files; $("analyticsImportFile").dispatchEvent(new Event("change"))')
    time.sleep(.1)
    assert js('$("analyticsMessage").textContent.includes(String(A.getData().sessions.length+A.getData().events.length))')
    # Every tab, theme and language is checked at desktop and mobile widths.
    for locale in ['pt-BR', 'en', 'es']:
        js(f'PomodoroI18n.setLanguage("{locale}")')
        for theme in ['dark', 'light', 'midnight', 'graphite', 'lavender', 'sage', 'coffee', 'ocean', 'ivory', 'rosewood', 'lofi-midnight', 'forest-retreat', 'kawaii-cafe', 'warriors-refuge', 'lunar-dreams', 'cosmic-serenity', 'underwater-sanctuary', 'quiet-library']:
            js(f'PomodoroThemes.setTheme("{theme}")')
            for tab in ['overview', 'time', 'tasks', 'planning', 'history']:
                js(f'$("analyticsTab-{tab}").click()')
                for width in [320, 768, 1440]:
                    client.call('Emulation.setDeviceMetricsOverride', dict(width=width, height=950, deviceScaleFactor=1, mobile=width==320))
                    assert js('$("analyticsDialog").scrollWidth <= $("analyticsDialog").clientWidth'), (locale, theme, tab, width)
                    assert js('document.documentElement.scrollWidth <= innerWidth')
                if locale == 'en':
                    js('$("analyticsDialog").scrollTop=0')
                    capture(f'analytics-{tab}-{theme}.png')
    js('$("analyticsTab-history").click(); $("analyticsCalendarMode").value="year"; $("analyticsCalendarMode").dispatchEvent(new Event("change"))')
    assert js('document.querySelectorAll(".heatmap-cell").length') in [365,366]
    assert js('!!document.querySelector(".heatmap-cell:not(:disabled)")')
    js('document.querySelector(".heatmap-cell:not(:disabled)").click(); $("analyticsSearch").value="no such task"; $("analyticsSearch").dispatchEvent(new Event("input"))')
    assert js('!!document.querySelector(".analytics-empty")')
    client.call('Emulation.setDeviceMetricsOverride', dict(width=320, height=844, deviceScaleFactor=1, mobile=True))
    js('$("analyticsDialog").scrollTop=0')
    capture('analytics-history-mobile.png')
    # Clearing requires confirmation and leaves task/settings/preferences intact.
    js('window.confirm=()=>false; document.querySelector("[data-key=clear]").click()')
    assert js('A.getData().sessions.length') > 0
    js('window.confirm=()=>true; document.querySelector("[data-key=clear]").click()')
    assert js('A.getData().sessions.length===0 && A.getData().events.length===0')
    assert js('localStorage.getItem("pomodoro.tasks.v1")===tasksBeforeClear && localStorage.getItem("pomodoro.settings.v1")===settingsBeforeClear && localStorage.getItem("pomodoro.tasks.preferences.v1")===preferencesBeforeClear')
    js('$("analyticsClose").click(); $("startPauseBtn").click(); $("analyticsBtn").click(); document.querySelector("[data-key=clear]").click(); uiTick()')
    assert js('document.documentElement.dataset.running') == 'true'
    assert js('A.getData().sessions.length') == 1
    js('$("analyticsClose").click(); $("resetBtn").click(); A.clear(); localStorage.setItem("pomodoro.analytics.v1","{broken")')
    reload()
    assert js('A.getWarning()') == 'analytics.storageInvalid'
    assert js('PomodoroTasks.getTasks().length') == 1
    js('$("analyticsBtn").click()')
    assert js('!!document.querySelector(".analytics-empty")')
    assert js('uiErrors') == []
    # A completely unavailable localStorage must not break the timer or analytics.
    blocked=client.call('Page.addScriptToEvaluateOnNewDocument', {'source': "Object.defineProperty(window,'localStorage',{get(){throw new DOMException('Blocked','SecurityError')}})"})['identifier']
    reload()
    js('$("taskInput").value="Memory only"; $("taskForm").requestSubmit(); document.querySelector(".task-focus").click(); $("settingsBtn").click(); $("focusInput").value=1; $("soundInput").checked=false; $("saveSettingsBtn").click(); $("startPauseBtn").click(); for(let i=0;i<60;i++)uiTick(); $("analyticsBtn").click()')
    assert js('$("pomodoroCount").textContent')=='1'
    assert js('A.getData().sessions.some(s=>s.status==="completed")')
    assert js('uiErrors')==[]
    client.call('Page.removeScriptToEvaluateOnNewDocument', {'identifier':blocked})
    assert js('uiErrors') == []
    print('PASS: analytics clock accuracy, pauses/background/reload recovery, midnight/timezones, snapshots, planning, batching, backup validation/deduplication, quota handling, safe CSV, confirmation, themes/locales, responsive charts and timer continuity.')


if __name__ == '__main__':
    import sys, os
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    os.environ['POMODORO_ANALYTICS_ONLY']='1'
    from browser_check import main
    main()
