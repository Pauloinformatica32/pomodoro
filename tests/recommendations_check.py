# Pure recommendation rules plus browser integration. Fixtures stay in tests.
import time


def run(client, capture):
    js=client.js
    fixture_code=r'''window.baseProfile={attention:'short',activity:'review',fatigue:'high',availableMinutes:20,structure:'countdown',category:'Work',difficulty:'unknown'};
      window.opts=p=>({methods:P.list().map(m=>P.defaults(m.id)),key:P.key,profile:p,preferences:{recommendations:true,ratings:true,preferredMinutes:25,preferredKind:'any'},task:null});
      window.emptyData={version:1,recordingSince:new Date().toISOString(),sessions:[],events:[]};
      window.makeData=()=>{
        const sessions=[],events=[],base=Date.now()-86400000;
        for(let i=0;i<12;i++){
          const method={...P.defaults(i<6?'classic':'structured')},ms=method.focus*60000,at=base+i*3600000;
          const task={id:'rec-task-'+i,text:'Task '+i,category:'Work',priority:'medium',dueDate:'',done:false,estimatedMinutes:25,actualFocusMs:ms};
          const startAt=new Date(at).toISOString(),endAt=new Date(at+ms).toISOString(),d=new Date(at);
          const segment={startAt,endAt,ms,date:A.day(at),hour:d.getHours(),offset:d.getTimezoneOffset(),runId:'run-'+i,task};
          sessions.push({id:'rec-session-'+i,type:'focus',task,status:i<2?'interrupted':'completed',method,ratings:{concentration:i<6?2:5,fatigue:i<6?4:1},studyContext:{activity:'reading',difficulty:'unknown'},startAt,endAt,endDate:A.day(at+ms),segments:[segment]});
          events.push({id:'rec-completed-'+i,type:'completed',at:new Date(at+ms+1).toISOString(),date:A.day(at+ms),offset:d.getTimezoneOffset(),task:{...task,done:true},methods:[method]});
        }
        return {version:1,recordingSince:new Date(base).toISOString(),sessions,events};
      };window.historyData=makeData();'''
    def reload():
        client.reload();time.sleep(.5)
        js('window.$=id=>document.getElementById(id);window.P=PomodoroMethods;window.A=PomodoroAnalyticsStore;window.E=PomodoroRecommendationEngine;window.S=PomodoroRecommendationState')
        js(fixture_code)
    reload()
    js('if($("analyticsDialog").open)PomodoroAnalytics.close();$("resetBtn").click();P.apply("classic");localStorage.removeItem("pomodoro.recommendations.v1");P.preferences({recommendations:false,ratings:false,preferredMinutes:25,preferredKind:"any"});localStorage.setItem("pomodoro.tasks.v1","[]");localStorage.removeItem("pomodoro.tasks.preferences.v1");A.clear()')
    reload()
    js('PomodoroI18n.setLanguage("en");window.confirm=()=>true')
    js(fixture_code)
    assert js('E.recommend(emptyData,opts(baseProfile)).method.id')=='microfocus'
    assert js('E.recommend(emptyData,opts(baseProfile)).state')=='initial'
    assert js('E.recommend(emptyData,opts({...baseProfile,attention:"long",activity:"creative",fatigue:"low",availableMinutes:120,structure:"flowtime"})).method.id')=='flowtime'
    tiny=js('E.recommend(emptyData,opts({...baseProfile,availableMinutes:5})).method')
    assert tiny['id']=='custom' and tiny['focus']+tiny['short']<=5
    assert js('E.validateProfile({...baseProfile,availableMinutes:-1})') is None
    assert js('E.normalizeRules({minSessions:1,minPerMethod:1,minRatings:1}).minSessions')==10
    assert js('E.recommend({...historyData,sessions:historyData.sessions.slice(0,9)},opts(null)).state')=='insufficient'
    js('window.historicalOptions={...opts(null),task:{category:"Work",estimatedMinutes:25},preferences:{recommendations:true,ratings:true,preferredMinutes:25,preferredKind:"countdown"}};window.result=E.recommend(historyData,historicalOptions)')
    assert js('result.state')=='ready'
    assert js('result.analyzed')==12
    assert js('result.method.id')=='structured'
    assert js('result.analysis.eligible.every(g=>g.behaviorUsed && g.ratingsUsed && g.planningUsed)')
    assert js('result.reasons.some(r=>r.key==="planningReason") && result.reasons.some(r=>r.key==="ratingsReason")')
    assert js('result.reasons.every(r=>!/[{][a-zA-Z]+[}]/.test(PomodoroRecommendationsUI.explain(r)))')
    assert js('JSON.stringify(E.recommend(historyData,historicalOptions))===JSON.stringify(E.recommend(historyData,historicalOptions))')
    # No completion-rate ranking across unlike styles, lengths or insufficient contexts.
    js('window.incomparable=structuredClone(historyData);incomparable.sessions.filter((s,i)=>i>=6).forEach(s=>s.method={...P.defaults("immersion")})')
    assert js('E.analyze(incomparable,historicalOptions).eligible.every(g=>!g.behaviorUsed)')
    js('incomparable.sessions.filter((s,i)=>i>=6).forEach(s=>s.method={...P.defaults("flowtime")})')
    assert js('E.analyze(incomparable,historicalOptions).eligible.every(g=>!g.behaviorUsed)')
    assert js('E.analyze(historyData,{...historicalOptions,task:{category:"Unrelated",estimatedMinutes:240}}).eligible.every(g=>g.contextCount===0&&!g.behaviorUsed&&!g.ratingsUsed)')
    assert js('E.analyze(historyData,{...historicalOptions,profile:{...baseProfile,activity:"reading",difficulty:"demanding"}}).eligible.every(g=>g.contextCount===0)')
    js('window.incomplete=structuredClone(historyData);incomplete.sessions.forEach(s=>s.ratings=null);incomplete.events.forEach(e=>e.task.actualFocusMs+=60000)')
    assert js('E.analyze(incomplete,historicalOptions).eligible.every(g=>!g.ratingsUsed&&!g.planningUsed)')
    js('incomplete=structuredClone(historyData);incomplete.events.forEach(e=>e.methods.push(P.defaults("microfocus")))')
    assert js('E.analyze(incomplete,historicalOptions).eligible.every(g=>!g.planningUsed)')
    assert js('E.analyze(historyData,{...historicalOptions,preferences:{...historicalOptions.preferences,ratings:false}}).eligible.every(g=>!g.ratingsUsed)')
    assert js('E.analyze({...historyData,sessions:[...historyData.sessions,...historyData.sessions]},historicalOptions).count')==12
    js('window.split=structuredClone(historyData);split.sessions.forEach((s,i)=>{s.method={...s.method,focus:10+i}})')
    assert js('E.recommend(split,opts(null)).state')=='insufficient'
    assert js('E.recommend(historyData,{...historicalOptions,rules:{minSessions:20}}).state')=='insufficient'
    # Onboarding saves explicit answers without changing or stopping the active method.
    js('$("startPauseBtn").click();uiTick();$("methodBtn").click();window.methodBefore=P.current();$("methodRecOnboarding").open=true;$("methodRecAttention").value="short";$("methodRecActivity").value="review";$("methodRecFatigue").value="high";$("methodRecAvailableMinutes").value=20;$("methodRecStructure").value="countdown";$("methodRecCategory").value="Work";$("methodRecDifficulty").value="unknown";$("methodRecProfile").requestSubmit()')
    assert js('P.preferences().recommendations && S.get().profile.attention==="short"')
    assert js('JSON.stringify(P.current())===JSON.stringify(methodBefore) && document.documentElement.dataset.running==="true"')
    assert js('S.result(A.getData()).method.id')=='microfocus'
    assert js('$("methodRecResult").textContent.includes("Starting suggestion")')
    js('window.confirm=()=>false;document.querySelector("#methodRecResult [data-rec-key=apply]").click()')
    assert js('P.current().id')=='classic'
    js('window.confirm=()=>true;document.querySelector("#methodRecResult [data-rec-key=apply]").click()')
    assert js('P.current().id')=='microfocus'
    assert js('$("methodDialog").open') is False
    assert js('A.getData().sessions.at(-1).reason')=='method'
    reload()
    assert js('S.get().profile.availableMinutes')==20
    assert js('P.current().id')=='microfocus'
    js('$("methodBtn").click();document.querySelector("#methodRecResult [data-rec-key=dismiss]").click()')
    assert js('!!document.querySelector("#methodRecResult [data-rec-key=show]")')
    js('document.querySelector("#methodRecResult [data-rec-key=show]").click();P.preferences({...P.preferences(),ratings:true});document.querySelector("#methodRecResult [data-rec-key=disable]").click()')
    assert js('!P.preferences().recommendations && P.preferences().ratings')
    js('document.querySelector("#methodRecResult [data-rec-key=enable]").click();$("methodRecMinSessions").value=15;$("methodRecRules").requestSubmit()')
    assert js('S.get().rules.minSessions')==15
    # Live translation preserves unfinished answers and all controls fit narrow screens.
    js('$("methodRecOnboarding").open=true;$("methodRecAvailableMinutes").value=35;$("methodRecAvailableMinutes").dispatchEvent(new Event("input"))')
    for locale in ['pt-BR','en','es']:
        js(f'PomodoroI18n.setLanguage("{locale}")')
        assert js('$("methodRecAvailableMinutes").value')=='35'
        assert js('[...document.querySelectorAll("#methodRecommendation [data-rec-key]")].every(n=>n.textContent===PomodoroI18n.t("rec."+n.dataset.recKey))')
        for theme in ['dark', 'light', 'midnight', 'graphite', 'lavender', 'sage', 'coffee', 'ocean', 'ivory', 'rosewood', 'lofi-midnight', 'forest-retreat', 'kawaii-cafe', 'warriors-refuge', 'lunar-dreams', 'cosmic-serenity', 'underwater-sanctuary', 'quiet-library']:
            js(f'PomodoroThemes.setTheme("{theme}")')
            for width in [320,375,768,1440]:
                client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=950,deviceScaleFactor=1,mobile=width<400))
                assert js('$("methodDialog").scrollWidth<=$("methodDialog").clientWidth && document.documentElement.scrollWidth<=innerWidth')
            if locale=='en':
                js('$("methodDialog").scrollTop=0');capture(f'recommendations-onboarding-{theme}.png')
    js('$("methodRecProfile").requestSubmit();document.querySelector(".method-heading button").click();$("startPauseBtn").click();uiTick();$("startPauseBtn").click()')
    assert js('A.getData().sessions.at(-1).studyContext.activity')=='review'
    reload()
    assert js('S.get().profile.availableMinutes')==35
    assert js('S.get().rules.minSessions')==15
    # Enough imported test history upgrades the UI; it never auto-applies a method.
    js('S.saveRules(E.DEFAULT_RULES);S.saveProfile({...baseProfile,attention:"medium",activity:"reading",fatigue:"low",availableMinutes:60});window.uiFixture=makeData();A.importJSON(JSON.stringify(uiFixture));PomodoroI18n.setLanguage("en");$("methodBtn").click()')
    assert js('S.result(A.getData()).state')=='ready'
    assert js('$("methodRecResult").textContent.includes("History-informed")')
    assert js('P.current().id')=='microfocus'
    js('PomodoroI18n.setLanguage("en");$("methodDialog").scrollTop=0');capture('recommendations-adaptive-desktop.png')
    client.call('Emulation.setDeviceMetricsOverride',dict(width=375,height=844,deviceScaleFactor=1,mobile=True))
    capture('recommendations-adaptive-mobile.png')
    js('document.querySelector(".method-heading button").click()')
    # Reset learning without changing any task, rating, analytics or timer setting.
    js('window.beforeProductivity=A.exportJSON();window.beforeTasks=localStorage.getItem("pomodoro.tasks.v1");window.beforeSettings=localStorage.getItem("pomodoro.settings.v1");window.beforeMethods=P.current();window.confirm=()=>true;$("methodBtn").click();document.querySelector("#methodRecResult [data-rec-key=reset]").click()')
    assert js('A.exportJSON()===beforeProductivity && localStorage.getItem("pomodoro.tasks.v1")===beforeTasks && localStorage.getItem("pomodoro.settings.v1")===beforeSettings && JSON.stringify(P.current())===JSON.stringify(beforeMethods)')
    assert js('S.get().profile') is None
    assert js('S.result(A.getData()).count')==0
    assert js('S.filter(A.getData()).sessions.length')==0
    js('document.querySelector(".method-heading button").click();$("startPauseBtn").click();uiTick();$("resetBtn").click()')
    assert js('S.filter(A.getData()).sessions.length')==1
    js('$("analyticsBtn").click();$("analyticsTab-studyMethods").click()')
    assert js('!!document.querySelector("#analyticsRecommendation [data-rec-key=setup]")')
    js('document.querySelector("#analyticsRecommendation [data-rec-key=setup]").click()')
    assert js('!$("analyticsDialog").open && $("methodDialog").open')
    js('document.querySelector(".method-heading button").click();localStorage.setItem("pomodoro.recommendations.v1","{broken")')
    reload()
    assert js('S.get().profile') is None
    assert js('S.getWarning()')
    js('window.originalRecommendationSet=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k==="pomodoro.recommendations.v1")throw Error("quota");return originalRecommendationSet.call(this,k,v)};S.saveProfile(baseProfile)')
    assert js('S.get().profile.attention')=='short'
    assert js('S.getWarning()')
    js('Storage.prototype.setItem=originalRecommendationSet')
    assert js('uiErrors')==[]
    print('PASS: deterministic onboarding/adaptive rules, context/length/sample gates, optional ratings, planning attribution, duplicate prevention, explicit application, persistence, independent reset, translations and responsive recommendation UI.')


if __name__=='__main__':
    import os,sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parent));os.environ['POMODORO_RECOMMENDATIONS_ONLY']='1'
    from browser_check import main
    main()
