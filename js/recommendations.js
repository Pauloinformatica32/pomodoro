/* Pure deterministic rules. No DOM, storage, networking or inferred learning scores. */
(() => {
  const DEFAULT_RULES=Object.freeze({minSessions:10,minPerMethod:5,minContext:3,minRatings:3,minPlanning:3,recentSessions:100,highFatigueCap:12,moderateFatigueCap:24,targetShort:12,targetMedium:25,targetLong:50,targetExtended:90,lengthWeight:3,styleWeight:3,behaviorWeight:.5,ratingWeight:.75,planningWeight:.5});
  const finite=(v,min,max)=>typeof v==='number'&&Number.isFinite(v)&&v>=min&&v<=max;
  const number=(v,fallback,min,max)=>finite(v,min,max)?v:fallback;
  function normalizeRules(input={}) {
    const r={...DEFAULT_RULES};if(!input||typeof input!=='object')return r;
    for(const key of ['minSessions','minPerMethod','minContext','minRatings','minPlanning','recentSessions','highFatigueCap','moderateFatigueCap','targetShort','targetMedium','targetLong','targetExtended']){
      const [min,max]=key==='minSessions'?[10,200]:key==='minPerMethod'?[5,50]:key==='recentSessions'?[20,500]:key.endsWith('Cap')?[5,60]:key.startsWith('target')?[1,120]:[3,50];
      if(Number.isInteger(input[key])&&finite(input[key],min,max))r[key]=input[key];
    }
    for(const key of ['lengthWeight','styleWeight','behaviorWeight','ratingWeight','planningWeight'])r[key]=number(input[key],r[key],0,10);
    r.recentSessions=Math.max(r.recentSessions,r.minSessions,r.minPerMethod*2);return r;
  }
  function validateProfile(p) {
    if(!p||!['short','medium','long','extended','unsure'].includes(p.attention)||!['reading','review','problem','writing','creative','mixed'].includes(p.activity)||!['low','moderate','high','unsure'].includes(p.fatigue)||!Number.isInteger(p.availableMinutes)||!finite(p.availableMinutes,2,480)||!['any','countdown','flowtime'].includes(p.structure))return null;
    return {attention:p.attention,activity:p.activity,fatigue:p.fatigue,availableMinutes:p.availableMinutes,structure:p.structure,category:typeof p.category==='string'?p.category.trim().slice(0,80):'',difficulty:['light','moderate','demanding','unknown'].includes(p.difficulty)?p.difficulty:'unknown'};
  }
  const median=list=>{const n=[...list].sort((a,b)=>a-b);return n.length?n.length%2?n[(n.length-1)/2]:(n[n.length/2-1]+n[n.length/2])/2:null;};
  const mean=list=>list.length?list.reduce((n,v)=>n+v,0)/list.length:null;
  const size=minutes=>!finite(minutes,1,59999)?'unknown':minutes<=30?'small':minutes<=90?'medium':'large';
  const reason=(key,values={})=>({key,values});
  function context(profile,preferences,task,rules) {
    let target=profile?{short:rules.targetShort,medium:rules.targetMedium,long:rules.targetLong,extended:rules.targetExtended,unsure:number(preferences.preferredMinutes,25,1,120)}[profile.attention]:number(preferences.preferredMinutes,25,1,120);
    const cap=profile?.fatigue==='high'?rules.highFatigueCap:profile?.fatigue==='moderate'?rules.moderateFatigueCap:120;
    target=Math.min(target,cap,profile?Math.max(1,Math.floor(profile.availableMinutes*.8)):120);
    if(profile?.difficulty==='demanding')target=Math.min(target,24);
    return {target,cap,structure:profile?.structure||preferences.preferredKind||'any',available:profile?.availableMinutes||480,activity:profile?.activity||'mixed',difficulty:profile?.difficulty||'unknown',category:task?.category||profile?.category||'',size:size(task?.estimatedMinutes),task};
  }
  function fit(method,c,rules,observed=null) {
    const length=method.kind==='flowtime'?observed||c.target:method.focus;
    const breakMinutes=method.kind==='flowtime'?Math.max(1,Math.round(c.target*method.breakRatio)):Math.max(method.short,method.cycles===1?method.long:method.short);
    let score=Math.abs(Math.log2(Math.max(1,length)/Math.max(1,c.target)))*rules.lengthWeight;
    if(c.structure!=='any'&&method.kind!==c.structure)score+=rules.styleWeight;
    if(method.kind==='countdown'&&method.focus>c.cap)score+=2;
    if((method.kind==='flowtime'?c.target:method.focus)+breakMinutes>c.available)score+=100;
    if(c.activity==='creative'&&method.kind==='flowtime')score-=.4;
    if(c.activity==='review'&&method.baseId==='microfocus')score-=.4;
    if(['reading','problem','writing'].includes(c.activity)&&method.baseId==='structured')score-=.3;
    return score;
  }
  function initial(candidates,c,rules) {
    const eligible=candidates.filter(v=>v.kind==='flowtime'||v.focus+Math.max(v.short,v.cycles===1?v.long:v.short)<=c.available);
    if(!eligible.some(v=>v.kind==='countdown')){
      const focus=Math.min(120,Math.max(1,Math.floor(Math.min(c.available*.8,c.target))));
      eligible.push({id:'custom',baseId:'custom',kind:'countdown',focus,short:Math.min(60,Math.max(1,c.available-focus)),long:Math.min(90,Math.max(1,c.available-focus)),cycles:1,breakRatio:.2});
    }
    return eligible.map(method=>({method,score:fit(method,c,rules),count:0})).sort(tie);
  }
  const tie=(x,y)=>x.score-y.score||x.method.id.localeCompare(y.method.id)||JSON.stringify(x.method).localeCompare(JSON.stringify(y.method));
  function analyze(data,{methods,key,profile=null,preferences={},task=null,rules:input={}}) {
    const rules=normalizeRules(input),p=validateProfile(profile),c=context(p,preferences,task,rules),groups=new Map();
    const all=[...new Map((Array.isArray(data?.sessions)?data.sessions:[]).filter(s=>s?.type==='focus'&&s.method&&['completed','interrupted'].includes(s.status)&&Array.isArray(s.segments)&&s.segments.some(c=>finite(c.ms,1,Number.MAX_SAFE_INTEGER))).map(s=>[s.id,s])).values()].sort((x,y)=>Date.parse(y.endAt)-Date.parse(x.endAt)||String(x.id).localeCompare(String(y.id))).slice(0,rules.recentSessions);
    const ids=new Set(methods.map(v=>v.id));
    for(const s of all){if(!ids.has(s.method.id))continue;const k=key(s.method);if(!groups.has(k))groups.set(k,{method:s.method,key:k,sessions:[],matched:[],planning:[]});const g=groups.get(k);g.sessions.push(s);
      const total=s.segments.reduce((n,v)=>n+v.ms,0),categoryMatch=!c.category||s.segments.filter(v=>v.task?.category===c.category).reduce((n,v)=>n+v.ms,0)>=total/2,sizeMatch=c.size==='unknown'||s.segments.filter(v=>size(v.task?.estimatedMinutes)===c.size).reduce((n,v)=>n+v.ms,0)>=total/2;
      const demandMatch=c.difficulty==='unknown'||s.studyContext?.difficulty===c.difficulty;
      const activityMatch=c.activity==='mixed'||!s.studyContext?.activity||s.studyContext.activity===c.activity;
      if(categoryMatch&&sizeMatch&&demandMatch&&activityMatch)g.matched.push(s);
    }
    const timelines=new Map();
    for(const s of data.sessions||[])if(s.type==='focus')for(const c of s.segments||[])if(c.task?.id){if(!timelines.has(c.task.id))timelines.set(c.task.id,[]);timelines.get(c.task.id).push([Date.parse(c.endAt),c.ms]);}
    for(const points of timelines.values()){points.sort((a,b)=>a[0]-b[0]);for(let i=1;i<points.length;i++)points[i][1]+=points[i-1][1];}
    const recordedBefore=(id,at)=>{const points=timelines.get(id)||[];let low=0,high=points.length;while(low<high){const mid=(low+high)>>1;if(points[mid][0]<=at)low=mid+1;else high=mid;}return low?points[low-1][1]:0;};
    const windowStart=all.length?Math.min(...all.map(s=>Date.parse(s.startAt))):Infinity;
    const completions=new Map();
    for(const event of data?.events||[])if(event?.type==='completed'&&Date.parse(event.at)>=windowStart&&finite(event.task?.estimatedMinutes,1,59999)&&Number.isSafeInteger(event.task.actualFocusMs)&&event.task.actualFocusMs>=0&&(!completions.has(event.task.id)||Date.parse(completions.get(event.task.id).at)<=Date.parse(event.at)))completions.set(event.task.id,event);
    for(const event of completions.values()){
      const unique=[...new Map((event.methods||[]).filter(Boolean).map(v=>[key(v),v])).keys()];
      if(unique.length!==1||!groups.has(unique[0]))continue;
      const recorded=recordedBefore(event.task.id,Date.parse(event.at));
      if(event.task.actualFocusMs>recorded)continue;
      if(c.category&&event.task.category!==c.category||c.size!=='unknown'&&size(event.task.estimatedMinutes)!==c.size)continue;
      groups.get(unique[0]).planning.push({estimated:event.task.estimatedMinutes,actual:event.task.actualFocusMs/60000,error:Math.abs(event.task.actualFocusMs/60000-event.task.estimatedMinutes)/event.task.estimatedMinutes*100});
    }
    const eligible=[...groups.values()].filter(g=>g.sessions.length>=rules.minPerMethod).map(g=>{
      const scope=g.matched.length>=rules.minContext?g.matched:g.sessions;
      const durations=scope.map(s=>s.segments.reduce((n,v)=>n+v.ms,0)/60000);
      const concentrations=scope.filter(s=>finite(s.ratings?.concentration,1,5)).map(s=>s.ratings.concentration),fatigues=scope.filter(s=>finite(s.ratings?.fatigue,1,5)).map(s=>s.ratings.fatigue);
      const completed=scope.filter(s=>s.status==='completed').length;
      return {...g,count:g.sessions.length,contextCount:g.matched.length,scopeCount:scope.length,completed,interrupted:scope.length-completed,rate:completed/scope.length*100,medianMinutes:median(durations),concentrationN:concentrations.length,fatigueN:fatigues.length,concentration:mean(concentrations),fatigue:mean(fatigues),planningN:g.planning.length,planningError:mean(g.planning.map(v=>v.error)),estimated:g.planning.reduce((n,v)=>n+v.estimated,0),actual:g.planning.reduce((n,v)=>n+v.actual,0)};
    });
    for(const g of eligible){
      const peers=eligible.filter(v=>v.contextCount>=rules.minContext&&g.contextCount>=rules.minContext&&v.method.kind===g.method.kind&&Math.max(v.method.kind==='flowtime'?v.medianMinutes:v.method.focus,g.method.kind==='flowtime'?g.medianMinutes:g.method.focus)/Math.max(.01,Math.min(v.method.kind==='flowtime'?v.medianMinutes:v.method.focus,g.method.kind==='flowtime'?g.medianMinutes:g.method.focus))<=1.25);
      g.behaviorUsed=peers.length>=2;
      g.score=fit(g.method,c,rules,g.method.kind==='flowtime'?g.medianMinutes:null);
      const shrink=g.scopeCount/(g.scopeCount+10);
      if(g.behaviorUsed)g.score-=rules.behaviorWeight*(g.rate-mean(peers.map(v=>v.rate)))/100*shrink;
      g.ratingsUsed=preferences.ratings===true&&g.contextCount>=rules.minContext&&(g.concentrationN>=rules.minRatings||g.fatigueN>=rules.minRatings);
      if(g.ratingsUsed){if(g.concentrationN>=rules.minRatings)g.score-=rules.ratingWeight*(g.concentration-3)/2*shrink;if(g.fatigueN>=rules.minRatings)g.score+=rules.ratingWeight*(g.fatigue-3)/2*shrink;}
      g.planningUsed=g.contextCount>=rules.minContext&&g.planningN>=rules.minPlanning;
      if(g.planningUsed)g.score+=rules.planningWeight*Math.min(2,g.planningError/100)*shrink;
    }
    eligible.sort(tie);return {count:all.length,rules,context:c,eligible,profile:p};
  }
  function recommend(data,options) {
    if(!options.preferences?.recommendations)return {state:'disabled',count:0};
    const analysis=analyze(data,options),{count,rules,context:c,eligible,profile}=analysis;
    const fitting=eligible.filter(g=>g.method.kind==='flowtime'||g.method.focus<=c.cap&&g.method.focus+Math.max(g.method.short,g.method.cycles===1?g.method.long:g.method.short)<=c.available);
    const historical=count>=rules.minSessions&&fitting.length>0;
    if(!historical&&!profile)return {state:'insufficient',count,minimum:rules.minSessions,rules,analysis};
    const choices=historical?fitting:initial(options.methods,c,rules),best=choices[0];
    if(!best)return {state:'insufficient',count,minimum:rules.minSessions,rules,analysis};
    const reasons=[reason(historical?'historyReason':'startingReason',{target:c.target}),reason('fitReason',{target:c.target,style:c.structure})];
    if(profile){reasons.push(reason('availableReason',{minutes:c.available}));reasons.push(reason('activityReason',{activity:profile.activity}));if(['high','moderate'].includes(profile.fatigue))reasons.push(reason('fatigueReason',{cap:c.cap}));}
    if(historical){
      reasons.push(reason('durationReason',{minutes:best.medianMinutes,count:best.count}));
      reasons.push(reason('experienceReason',{completed:best.completed,interrupted:best.interrupted,total:best.scopeCount,rate:best.rate}));
      if(c.category)reasons.push(reason('categoryReason',{category:c.category,count:best.contextCount}));
      reasons.push(reason(best.behaviorUsed?'matchedReason':'unmatchedReason',{count:best.contextCount}));
      if(best.ratingsUsed)reasons.push(reason('ratingsReason',{concentration:best.concentration,fatigue:best.fatigue,concentrationN:best.concentrationN,fatigueN:best.fatigueN}));
      if(best.planningUsed)reasons.push(reason('planningReason',{count:best.planningN,error:best.planningError,estimated:best.estimated,actual:best.actual}));
      reasons.push(reason('difficultyReason'));
    }
    const alternatives=choices.slice(1,3).map(v=>({method:v.method,count:v.count,experimental:!historical}));
    if(alternatives.length<2)for(const v of initial(options.methods,c,rules))if(alternatives.length<2&&options.key(v.method)!==options.key(best.method)&&!alternatives.some(a=>options.key(a.method)===options.key(v.method)))alternatives.push({method:v.method,count:0,experimental:true});
    return {state:historical?'ready':'initial',method:best.method,count:best.count,analyzed:count,rate:best.rate??null,preferred:c.target,reasons,alternatives,rules,analysis};
  }
  window.PomodoroRecommendationEngine=Object.freeze({DEFAULT_RULES,normalizeRules,validateProfile,analyze,recommend});
})();
