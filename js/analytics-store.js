/* Local historical ledger. Recorded-local buckets remain stable after timezone changes. */
(() => {
  const KEY='pomodoro.analytics.v1', VERSION=1, MAX=100000;
  const uid=()=>crypto.randomUUID?.()||`${Date.now()}-${Math.random().toString(36).slice(2)}`;
  const day=value=>{const d=new Date(value);return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;};
  const iso=value=>new Date(value).toISOString();
  const fresh=()=>({version:VERSION,recordingSince:iso(Date.now()),sessions:[],events:[]});
  let warning='', data=fresh(), current=null, dirtyMs=0, dirty=false;
  const cleanText=(v,max)=>typeof v==='string'?v.slice(0,max):'';
  function snapshot(task) {
    if(!task)return null;
    return {id:cleanText(task.id,200),text:cleanText(task.text,120),category:cleanText(task.category,80),priority:['low','medium','high'].includes(task.priority)?task.priority:'medium',
      dueDate:cleanText(task.dueDate,10),done:task.done===true,estimatedMinutes:Number.isSafeInteger(task.estimatedMinutes)&&task.estimatedMinutes>=0?Math.min(task.estimatedMinutes,59999):0,
      actualFocusMs:Number.isSafeInteger(task.actualFocusMs)&&task.actualFocusMs>=0?task.actualFocusMs:0};
  }
  const timestamp=v=>typeof v==='string'&&Number.isFinite(Date.parse(v));
  const validDay=v=>typeof v==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(v)&&timestamp(v)&&new Date(v).toISOString().slice(0,10)===v;
  function validate(value) {
    if(!value||value.version!==VERSION||!timestamp(value.recordingSince)||!Array.isArray(value.sessions)||!Array.isArray(value.events)||value.sessions.length+value.events.length>MAX)throw Error('invalid');
    const id=v=>typeof v==='string'&&v.length>0&&v.length<=200;
    const task=v=>v===null||(v&&id(v.id)&&typeof v.text==='string'&&v.text.length<=120&&typeof v.category==='string'&&v.category.length<=80&&typeof v.dueDate==='string'&&(v.dueDate===''||validDay(v.dueDate))&&['low','medium','high'].includes(v.priority)&&typeof v.done==='boolean'&&Number.isSafeInteger(v.estimatedMinutes)&&v.estimatedMinutes>=0&&v.estimatedMinutes<=59999&&Number.isSafeInteger(v.actualFocusMs)&&v.actualFocusMs>=0);
    const validMethod=v=>v===null||window.PomodoroMethods.validSnapshot(v);
    const validRatings=v=>v===null||v&&['concentration','fatigue'].every(k=>v[k]===null||Number.isInteger(v[k])&&v[k]>=1&&v[k]<=5);
    let segments=0;
    for(const s of value.sessions) {
      if(!s||!id(s.id)||!['focus','short','long'].includes(s.type)||!['active','paused','completed','interrupted'].includes(s.status)||!timestamp(s.startAt)||!timestamp(s.endAt)||Date.parse(s.endAt)<Date.parse(s.startAt)||!validDay(s.endDate)||!task(s.task)||!Array.isArray(s.segments))throw Error('invalid');
      if(s.method!==undefined&&!validMethod(s.method)||s.ratings!==undefined&&!validRatings(s.ratings))throw Error('invalid');
      if(s.studyContext!==undefined&&s.studyContext!==null&&(!['reading','review','problem','writing','creative','mixed'].includes(s.studyContext.activity)||!['unknown','light','moderate','demanding'].includes(s.studyContext.difficulty)))throw Error('invalid');
      let last=Date.parse(s.startAt);
      for(const c of s.segments) {
        if(++segments>MAX*5||!timestamp(c.startAt)||!timestamp(c.endAt)||!Number.isSafeInteger(c.ms)||c.ms<=0||c.ms>3600000||Date.parse(c.endAt)-Date.parse(c.startAt)!==c.ms||Date.parse(c.startAt)<last||Date.parse(c.endAt)>Date.parse(s.endAt)||!validDay(c.date)||!Number.isInteger(c.hour)||c.hour<0||c.hour>23||!Number.isInteger(c.offset)||Math.abs(c.offset)>840||!id(c.runId)||!task(c.task))throw Error('invalid');
        const local=new Date(Date.parse(c.startAt)-c.offset*60000);
        if(local.toISOString().slice(0,10)!==c.date||local.getUTCHours()!==c.hour)throw Error('invalid');
        last=Date.parse(c.endAt);
      }
    }
    for(const e of value.events)if(!e||!id(e.id)||!['created','updated','completed','reopened','deleted'].includes(e.type)||!timestamp(e.at)||!validDay(e.date)||!Number.isInteger(e.offset)||Math.abs(e.offset)>840||!e.task||!task(e.task))throw Error('invalid');
    for(const e of value.events)if(e.methods!==undefined&&(!Array.isArray(e.methods)||e.methods.length>1000||!e.methods.every(validMethod)))throw Error('invalid');
    for(const e of value.events)if(new Date(Date.parse(e.at)-e.offset*60000).toISOString().slice(0,10)!==e.date)throw Error('invalid');
    const normalized=JSON.parse(JSON.stringify(value));
    normalized.recordingSince=iso(Date.parse(normalized.recordingSince));
    // Normalize timestamp spellings and deduplicate even manually altered storage.
    const unique=items=>[...new Map(items.map(item=>[item.id,item])).values()];
    normalized.sessions=unique(normalized.sessions);normalized.events=unique(normalized.events);
    for(const s of normalized.sessions){s.method=s.method?window.PomodoroMethods.snapshot(s.method):null;s.ratings=s.ratings||null;s.startAt=iso(Date.parse(s.startAt));s.endAt=iso(Date.parse(s.endAt));for(const c of s.segments){c.startAt=iso(Date.parse(c.startAt));c.endAt=iso(Date.parse(c.endAt));}}
    for(const e of normalized.events)e.at=iso(Date.parse(e.at));
    return normalized;
  }
  try {const raw=localStorage.getItem(KEY);if(raw)data=validate(JSON.parse(raw));}catch{warning='analytics.storageInvalid';}
  // An unfinished record is recovered only to its last durable checkpoint.
  for(const session of data.sessions)if(['active','paused'].includes(session.status)){session.status='interrupted';session.reason='reload';dirty=true;}
  function announce(){document.dispatchEvent(new Event('pomodoro:analyticschange'));}
  function flush() {
    window.PomodoroTasks?.flush();
    if(!dirty)return true;
    try{localStorage.setItem(KEY,JSON.stringify(data));dirty=false;dirtyMs=0;if(warning==='analytics.storageError')warning='';return true;}
    catch{warning='analytics.storageError';return false;}
  }
  function begin(type,task,at=Date.now()) {
    if(current)end('interrupted','replaced',at);
    current={id:uid(),type,status:'active',startAt:iso(at),endAt:iso(at),endDate:day(at),task:snapshot(task),method:window.PomodoroMethods.current(),studyContext:window.PomodoroRecommendationState?.context()||null,ratings:null,reason:'',segments:[]};
    current.runId=uid();data.sessions.push(current);dirty=true;flush();announce();return current.id;
  }
  function record(id,type,task,startAt,ms) {
    if(!Number.isSafeInteger(ms)||ms<=0)return;
    if(!current||current.id!==id)id=begin(type,task,startAt);
    const endAt=startAt+ms;
    while(startAt<endAt) {
      const d=new Date(startAt),next=Math.min(endAt,startAt+3600000-(d.getMinutes()*60000+d.getSeconds()*1000+d.getMilliseconds()));
      const part={startAt:iso(startAt),endAt:iso(next),ms:next-startAt,date:day(startAt),hour:d.getHours(),offset:d.getTimezoneOffset(),runId:current.runId,task:snapshot(task)};
      const previous=current.segments.at(-1);
      if(previous&&previous.endAt===part.startAt&&previous.date===part.date&&previous.hour===part.hour&&previous.offset===part.offset&&previous.runId===part.runId&&JSON.stringify(previous.task&&{...previous.task,actualFocusMs:0})===JSON.stringify(part.task&&{...part.task,actualFocusMs:0})){
        previous.endAt=part.endAt;previous.ms+=part.ms;
      }else current.segments.push(part);
      startAt=next;
    }
    current.endAt=iso(endAt);current.endDate=day(endAt);dirty=true;dirtyMs+=ms;
    if(dirtyMs>=15000){flush();announce();}
    return id;
  }
  function pause(at=Date.now()) {if(!current||current.status!=='active')return;current.status='paused';current.endAt=iso(Math.max(Date.parse(current.endAt),at));current.endDate=day(current.endAt);dirty=true;flush();announce();}
  function resume(at=Date.now()) {if(current?.status==='paused'){current.status='active';current.runId=uid();dirty=true;flush();}return current?.id;}
  function end(status,reason,at=Date.now()) {if(!current)return;current.status=status;current.reason=reason;current.endAt=iso(Math.max(Date.parse(current.endAt),at));current.endDate=day(current.endAt);current=null;dirty=true;flush();announce();}
  function taskEvent(type,task) {
    const now=Date.now(),associated=new Map();
    for(const s of data.sessions)if(s.type==='focus'&&s.method&&s.segments.some(c=>c.task?.id===task.id&&c.ms>0))associated.set(window.PomodoroMethods.key(s.method),s.method);
    data.events.push({id:uid(),type,at:iso(now),date:day(now),offset:new Date(now).getTimezoneOffset(),task:snapshot(task),methods:[...associated.values()]});dirty=true;flush();announce();
  }
  function setRatings(id,ratings){
    if(!window.PomodoroMethods.preferences().ratings)return false;
    const item=data.sessions.find(s=>s.id===id&&s.type==='focus'&&['completed','interrupted'].includes(s.status));
    if(!item||!ratings||!['concentration','fatigue'].every(k=>ratings[k]===null||Number.isInteger(ratings[k])&&ratings[k]>=1&&ratings[k]<=5))return false;
    item.ratings={concentration:ratings.concentration,fatigue:ratings.fatigue};dirty=true;flush();announce();return true;
  }
  function exportJSON(){flush();return JSON.stringify(data,null,2);}
  function importJSON(raw) {
    if(typeof raw!=='string'||raw.length>10000000)throw Error('invalid');
    const incoming=validate(JSON.parse(raw));let count=0,duplicates=0;
    const merged=JSON.parse(JSON.stringify(data));
    for(const field of ['sessions','events']) {
      const ids=new Set(merged[field].map(v=>v.id));
      for(const item of incoming[field]){if(ids.has(item.id)){duplicates++;continue;}ids.add(item.id);if(field==='sessions'&&['active','paused'].includes(item.status)){item.status='interrupted';item.reason='import';}merged[field].push(item);count++;}
    }
    if(merged.sessions.length+merged.events.length>MAX)throw Error('invalid');
    merged.recordingSince=iso(Math.min(Date.parse(merged.recordingSince),Date.parse(incoming.recordingSince)));
    // Import is transactional: storage failure leaves the existing ledger intact.
    try{localStorage.setItem(KEY,JSON.stringify(merged));}catch{warning='analytics.storageError';announce();throw Error('storage');}
    data=merged;if(current)current=data.sessions.find(s=>s.id===current.id);dirty=false;announce();return {count,duplicates};
  }
  function clear() {data=fresh();current=null;dirty=true;warning='';flush();announce();}
  window.PomodoroAnalyticsStore=Object.freeze({day,uid,snapshot,validate,begin,record,pause,resume,end,taskEvent,flush,exportJSON,importJSON,clear,
    setRatings,getData:()=>JSON.parse(JSON.stringify(data)),getWarning:()=>warning});
  flush();
})();
