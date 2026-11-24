/* Method comparisons are descriptive and grouped by immutable configuration. */
(() => {
  const methods=window.PomodoroMethods,within=(d,r)=>d>=r.start&&d<=r.end;
  function compare(data,r) {
    const groups=new Map();
    const group=method=>{const key=methods.key(method);if(!groups.has(key))groups.set(key,{key,method,focusMs:0,samples:0,completed:0,interrupted:0,manual:0,taskCompletions:0,estimated:0,actual:0,planningSamples:0,concentration:0,fatigue:0,concentrationN:0,fatigueN:0});return groups.get(key);};
    for(const session of data.sessions){if(session.type!=='focus')continue;const segments=session.segments.filter(c=>within(c.date,r)),ended=within(session.endDate,r)&&['completed','interrupted'].includes(session.status);
      if(!segments.length&&!ended)continue;
      const item=group(session.method||null),ms=segments.reduce((n,c)=>n+c.ms,0);item.focusMs+=ms;if(ms>0)item.samples++;
      if(ended){item[session.status]++;if(session.status==='completed'&&session.reason==='manual'&&session.method?.kind==='flowtime')item.manual++;
        for(const key of ['concentration','fatigue'])if(Number.isInteger(session.ratings?.[key])){item[key]+=session.ratings[key];item[key+'N']++;}
      }
    }
    const completed=new Map();for(const event of data.events)if(event.type==='completed'&&within(event.date,r)&&(!completed.has(event.task.id)||completed.get(event.task.id).at<=event.at))completed.set(event.task.id,event);
    for(const event of completed.values())for(const method of event.methods?.length?event.methods:[null]){const g=group(method);g.taskCompletions++;
      if(event.task.estimatedMinutes>0){g.estimated+=event.task.estimatedMinutes;g.actual+=event.task.actualFocusMs/60000;g.planningSamples++;}
    }
    return [...groups.values()].map(g=>({...g,average:g.samples?g.focusMs/g.samples:null,completionRate:g.completed+g.interrupted?g.completed/(g.completed+g.interrupted)*100:null,
      concentrationAverage:g.concentrationN?g.concentration/g.concentrationN:null,fatigueAverage:g.fatigueN?g.fatigue/g.fatigueN:null}));
  }
  function suggest(data,preferences=methods.preferences()) {return window.PomodoroRecommendationState.result(data,preferences);}
  function render({data,r,content,section,table,bars,minutes,number,el}) {
    const t=window.PomodoroI18n.t,m=(key,values)=>t('methods.'+key,values);
    content.append(el('p','analytics-note',m('comparisonNote')));
    const rows=compare(data,r);
    const summary=v=>v?(v.kind==='flowtime'?m('flexibleConfig',{ratio:number(v.breakRatio*100)}):m('config',{focus:v.focus,short:v.short,long:v.long,cycles:v.cycles})):m('unknown');
    const mean=(value,n)=>value===null?m('unavailable'):m('ratingMean',{value:number(value),count:n});
    const summarySection=section('studyMethods');summarySection.classList.add('method-comparisons');
    const planningSection=section('methodPlanning');planningSection.classList.add('method-comparisons');
    table(summarySection,['method','configuration','totalFocus','sessionAverage','completed','interrupted','manualFlow','methodRate','associatedTasks'],rows.map(v=>[methods.name(v.method),summary(v.method),minutes(v.focusMs),v.average===null?m('unavailable'):minutes(v.average),v.completed,v.interrupted,v.manual,v.completionRate===null?m('unavailable'):number(v.completionRate)+'%',v.taskCompletions]));
    table(planningSection,['method','configuration','planningTasks','estimated','actual','difference','concentration','fatigue'],rows.map(v=>[methods.name(v.method),summary(v.method),v.planningSamples,v.planningSamples?minutes(v.estimated*60000):m('unavailable'),v.planningSamples?minutes(v.actual*60000):m('unavailable'),v.planningSamples?minutes((v.actual-v.estimated)*60000):m('unavailable'),mean(v.concentrationAverage,v.concentrationN),mean(v.fatigueAverage,v.fatigueN)]));
    bars(section('methodFocus'),rows.map(v=>[methods.name(v.method)+(v.method?.kind==='countdown'?' '+v.method.focus+'/'+v.method.short:''),v.focusMs]));
    const recommendation=section('methodSuggestion');recommendation.append(window.PomodoroRecommendationsUI.mount('analytics',true).element);
  }
  window.PomodoroStudyAnalytics=Object.freeze({compare,suggest,render});
})();
