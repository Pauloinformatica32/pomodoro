/* Recommendation-only storage. Reset filters history without modifying analytics. */
(() => {
  const KEY='pomodoro.recommendations.v1',engine=window.PomodoroRecommendationEngine;
  let state={version:1,profile:null,rules:engine.normalizeRules(),resetAt:null,excludedSessions:[],excludedEvents:[],dismissed:null},warning=false;
  try{const raw=JSON.parse(localStorage.getItem(KEY)||'null');if(raw?.version===1){state.profile=engine.validateProfile(raw.profile);state.rules=engine.normalizeRules(raw.rules);state.resetAt=typeof raw.resetAt==='string'&&Number.isFinite(Date.parse(raw.resetAt))?raw.resetAt:null;for(const field of ['excludedSessions','excludedEvents'])if(Array.isArray(raw[field]))state[field]=raw[field].filter(v=>typeof v==='string'&&v.length<=200).slice(0,100000);state.dismissed=typeof raw.dismissed==='string'?raw.dismissed.slice(0,4000):null;}}catch{warning=true;}
  const announce=()=>document.dispatchEvent(new Event('pomodoro:recommendationchange'));
  function save(){try{localStorage.setItem(KEY,JSON.stringify(state));warning=false;}catch{warning=true;}announce();}
  function filter(data){const sessions=new Set(state.excludedSessions),events=new Set(state.excludedEvents),at=state.resetAt?Date.parse(state.resetAt):-Infinity;return {...data,sessions:data.sessions.filter(s=>!sessions.has(s.id)&&Date.parse(s.startAt)>=at),events:data.events.filter(e=>!events.has(e.id)&&Date.parse(e.at)>=at)};}
  function result(data,preferences=window.PomodoroMethods.preferences()){
    if(!preferences.recommendations)return {state:'disabled',count:0};
    const methods=window.PomodoroMethods;return engine.recommend(filter(data),{methods:methods.list().map(v=>methods.config(v.id)),key:methods.key,preferences,profile:state.profile,task:window.PomodoroTasks?.getTask(window.PomodoroTasks.activeId()),rules:state.rules});
  }
  const fingerprint=value=>JSON.stringify([value.state,value.method&&window.PomodoroMethods.key(value.method),value.analyzed,value.count,value.preferred]);
  function reset(data){const at=Date.now();state={...state,profile:null,dismissed:null,resetAt:new Date(at).toISOString(),excludedSessions:data.sessions.filter(s=>Date.parse(s.startAt)>=at).map(s=>s.id),excludedEvents:data.events.filter(e=>Date.parse(e.at)>=at).map(e=>e.id)};save();}
  window.PomodoroRecommendationState=Object.freeze({get:()=>JSON.parse(JSON.stringify(state)),getWarning:()=>warning,filter,result,fingerprint,
    saveProfile(value){const profile=engine.validateProfile(value);if(!profile)return false;state.profile=profile;state.dismissed=null;save();return true;},
    saveRules(value){state.rules=engine.normalizeRules(value);state.dismissed=null;save();},dismiss(value){state.dismissed=fingerprint(value);save();},show(){state.dismissed=null;save();},reset,
    context(){if(!window.PomodoroMethods.preferences().recommendations||!state.profile)return null;return {activity:state.profile.activity,difficulty:state.profile.difficulty};}
  });
})();
