/* Pure aggregation: dates use immutable recorded-local calendar buckets. */
(() => {
  const day=window.PomodoroAnalyticsStore.day;
  const plus=(date,n)=>new Date(Date.parse(date+'T12:00:00Z')+n*86400000).toISOString().slice(0,10);
  const days=(start,end)=>Math.round((Date.parse(end)-Date.parse(start))/86400000)+1;
  const valid=v=>typeof v==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(v)&&!Number.isNaN(Date.parse(v))&&new Date(v).toISOString().slice(0,10)===v;
  function range(kind,from,to,data,now=new Date()) {
    const end=day(now),year=now.getFullYear(),month=String(now.getMonth()+1).padStart(2,'0');let start=end,finish=end;
    if(kind==='week')start=plus(end,-(now.getDay()+6)%7);
    if(kind==='month')start=`${year}-${month}-01`;
    if(kind==='year')start=`${year}-01-01`;
    if(kind==='all')start=day(data.recordingSince);
    if(kind==='custom'){start=from;finish=to;}
    if(!valid(start)||!valid(finish)||start>finish||days(start,finish)>36600)return null;
    return {start,end:finish};
  }
  function aggregate(data,r) {
    const within=d=>d>=r.start&&d<=r.end;
    const selected=data.sessions.map(s=>({...s,segments:s.segments.filter(c=>within(c.date))})).filter(s=>s.segments.length||within(s.endDate));
    const daily=Object.create(null),hourly=Array(24).fill(0),weekdays=Array(7).fill(0),categories=Object.create(null),tasks=Object.create(null),runs=Object.create(null);let focus=0,rest=0;
    for(const s of selected)for(const c of s.segments){
      const d=daily[c.date]??={focus:0,rest:0};if(s.type!=='focus'){rest+=c.ms;d.rest+=c.ms;continue;}
      focus+=c.ms;d.focus+=c.ms;hourly[c.hour]+=c.ms;weekdays[new Date(c.date+'T12:00:00Z').getUTCDay()]+=c.ms;
      const cat=c.task?.category||'';categories[cat]=(categories[cat]||0)+c.ms;
      const id=c.task?.id||'';tasks[id]??={task:c.task,ms:0};tasks[id].ms+=c.ms;const runKey=s.id+":"+c.runId;runs[runKey]=(runs[runKey]||0)+c.ms;
    }
    const events=data.events.filter(e=>within(e.date)),completed=new Set(events.filter(e=>e.type==='completed').map(e=>e.task.id)).size;
    const ended=selected.filter(s=>within(s.endDate)),completedSessions=ended.filter(s=>s.status==='completed'&&s.type==='focus'&&s.method?.kind!=='flowtime').length,interrupted=ended.filter(s=>s.status==='interrupted').length;
    const sampled=selected.filter(s=>s.segments.length),focusSessions=sampled.filter(s=>s.type==='focus');
    return {focus,rest,daily,hourly,weekdays,categories,tasks,events,sessions:selected,completed,completedSessions,interrupted,
      sessionAverage:sampled.length?(focus+rest)/sampled.length:null,runAverage:Object.keys(runs).length?focus/Object.keys(runs).length:null,
      longest:Object.values(runs).reduce((n,v)=>Math.max(n,v),0),focusAverage:focusSessions.length?focus/focusSessions.length:null};
  }
  function planning(data,r) {
    const last=new Map();for(const e of data.events)if(e.type==='completed'&&e.date>=r.start&&e.date<=r.end){if(!last.has(e.task.id)||last.get(e.task.id).at<e.at)last.set(e.task.id,e);}
    const rows=[...last.values()].filter(e=>e.task.estimatedMinutes>0).map(e=>{const estimated=e.task.estimatedMinutes,actual=e.task.actualFocusMs/60000,delta=actual-estimated,percent=delta/estimated*100;return {...e,estimated,actual,delta,percent,state:Math.abs(e.task.actualFocusMs-estimated*60000)<=estimated*6000?'within':percent<0?'below':'above'};});
    const estimated=rows.reduce((n,v)=>n+v.estimated,0),actual=rows.reduce((n,v)=>n+v.actual,0);
    return {rows,estimated,actual,delta:actual-estimated,absolute:Math.abs(actual-estimated),percent:estimated?(actual-estimated)/estimated*100:null,
      mae:rows.length?rows.reduce((n,v)=>n+Math.abs(v.delta),0)/rows.length:null,below:rows.filter(v=>v.state==='below').length,within:rows.filter(v=>v.state==='within').length,above:rows.filter(v=>v.state==='above').length};
  }
  function streaks(data,today=day(Date.now())) {
    const dates=[...new Set(data.sessions.filter(s=>s.type==='focus').flatMap(s=>s.segments.filter(c=>c.ms>0).map(c=>c.date)))].sort();let longest=0,count=0,previous=null;
    for(const date of dates){count=previous&&plus(previous,1)===date?count+1:1;longest=Math.max(longest,count);previous=date;}
    const set=new Set(dates);let date=set.has(today)?today:plus(today,-1),current=0;while(set.has(date)){current++;date=plus(date,-1);}return {current,longest};
  }
  window.PomodoroAnalyticsModel=Object.freeze({plus,days,valid,range,aggregate,planning,streaks});
})();
