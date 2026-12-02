/* Analytics workspace. Navigation never owns timer state. */
(() => {
  const store=window.PomodoroAnalyticsStore,model=window.PomodoroAnalyticsModel;
  const {t,getLanguage,setLanguage}=window.PomodoroI18n;
  const $=id=>document.getElementById(id),a=(key,values)=>t('analytics.'+key,values);
  const el=(tag,cls='',text)=>{const n=document.createElement(tag);n.className=cls;if(text!==undefined)n.textContent=text;return n;};
  const number=n=>n===null?a('unavailable'):new Intl.NumberFormat(getLanguage(),{maximumFractionDigits:1}).format(n);
  const minutes=ms=>a('minutes',{value:number(ms/60000)});
  const dateLabel=date=>new Intl.DateTimeFormat(getLanguage(),{dateStyle:'medium'}).format(new Date(date+'T12:00:00'));
  const timestamp=value=>new Intl.DateTimeFormat(getLanguage(),{dateStyle:'short',timeStyle:'short'}).format(new Date(value));
  const tabs=['overview','time','tasks','planning','history','studyMethods'];
  let tab='overview',period='week',search='',taskSort='time',sessionType='all',status='all',order='newest',trend='daily',message='';
  let calendar=new Date(),calendarMode='month',selectedDay=store.day(Date.now());
  const dialog=el('dialog','analytics-workspace theme-surface');dialog.id='analyticsDialog';dialog.setAttribute('aria-labelledby','analyticsTitle');
  const head=el('header','analytics-header'),heading=el('div'),title=el('h2');title.id='analyticsTitle';heading.append(title);
  const close=el('button','task-action');close.id='analyticsClose';close.type='button';
  const language=el('select');language.id='analyticsLanguage';
  for(const [value,label]of [['pt-BR','Portugu\u00eas (Brasil)'],['en','English'],['es','Espa\u00f1ol']]){const option=el('option','',label);option.value=value;language.append(option);}
  language.addEventListener('change',()=>setLanguage(language.value));
  const headActions=el('div','analytics-actions');headActions.append(language,close);head.append(heading,headActions);
  const nav=el('nav','analytics-tabs');nav.setAttribute('role','tablist');
  tabs.forEach(key=>{const b=el('button','task-action');b.type='button';b.id='analyticsTab-'+key;b.dataset.tab=key;b.setAttribute('role','tab');b.setAttribute('aria-controls','analyticsContent');b.addEventListener('click',()=>{tab=key;search='';$('analyticsSearch').value='';render();});nav.append(b);});
  nav.addEventListener('keydown',e=>{if(!['ArrowRight','ArrowLeft','Home','End'].includes(e.key))return;e.preventDefault();let i=tabs.indexOf(tab);i=e.key==='Home'?0:e.key==='End'?tabs.length-1:(i+(e.key==='ArrowRight'?1:tabs.length-1))%tabs.length;nav.children[i].click();nav.children[i].focus();});
  function select(id,options,change){const n=el('select');n.id=id;options.forEach(([value,key])=>{const o=el('option');o.value=value;o.dataset.key=key;n.append(o);});n.addEventListener('change',change);return n;}
  function label(key,control){const l=el('label'),span=el('span');span.dataset.key=key;l.append(span,control);return l;}
  const filters=el('div','analytics-filters');
  const periodSelect=select('analyticsPeriod',['today','week','month','year','all','custom'].map(v=>[v,v]),()=>{period=periodSelect.value;render();});periodSelect.value=period;
  const from=el('input'),to=el('input');from.type=to.type='date';from.id='analyticsFrom';to.id='analyticsTo';from.value=to.value=selectedDay;
  from.addEventListener('change',render);to.addEventListener('change',render);
  const fromLabel=label('from',from),toLabel=label('to',to);filters.append(label('period',periodSelect),fromLabel,toLabel);
  const note=el('p','analytics-note');note.id='analyticsCoverage';
  const alert=el('p','analytics-alert');alert.id='analyticsMessage';alert.setAttribute('role','status');
  const controls=el('div','analytics-controls');
  const input=el('input');input.type='search';input.id='analyticsSearch';input.addEventListener('input',()=>{search=input.value;renderContent();});
  const sortSelect=select('analyticsTaskSort',[['time','actual'],['title','task'],['priority','priority'],['estimate','estimated']],()=>{taskSort=sortSelect.value;renderContent();});
  const typeSelect=select('analyticsType',[['all','allTypes'],['focus','focus'],['short','short'],['long','long']],()=>{sessionType=typeSelect.value;renderContent();});
  const statusSelect=select('analyticsStatus',[['all','allStatuses'],['completed','completed'],['interrupted','interrupted'],['paused','paused'],['active','active']],()=>{status=statusSelect.value;renderContent();});
  const orderSelect=select('analyticsOrder',[['newest','newest'],['oldest','oldest']],()=>{order=orderSelect.value;renderContent();});
  const trendSelect=select('analyticsTrend',[['daily','daily'],['weekly','weekly'],['monthly','monthly']],()=>{trend=trendSelect.value;renderContent();});
  const searchLabel=label('search',input),sortLabel=label('sort',sortSelect),typeLabel=label('type',typeSelect),statusLabel=label('status',statusSelect),orderLabel=label('order',orderSelect),trendLabel=label('trend',trendSelect);
  controls.append(searchLabel,sortLabel,typeLabel,statusLabel,orderLabel,trendLabel);
  const content=el('section');content.id='analyticsContent';content.setAttribute('role','tabpanel');content.tabIndex=0;
  const footer=el('footer','analytics-footer');
  function action(key,fn){const b=el('button','task-action');b.type='button';b.dataset.key=key;b.addEventListener('click',fn);return b;}
  function download(name,text,type){const blob=new Blob([text],{type}),url=URL.createObjectURL(blob),link=el('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
  const file=el('input');file.type='file';file.accept='application/json,.json';file.id='analyticsImportFile';file.hidden=true;
  file.addEventListener('change',async()=>{try{const selected=file.files[0];if(!selected)return;if(selected.size>10000000)throw Error('invalid');window.PomodoroTimer.checkpoint();const result=store.importJSON(await selected.text());message=a('imported',result);}catch(e){message=a(e.message==='storage'?'storageError':'invalidImport');}finally{file.value='';render();}});
  footer.append(action('csv',()=>{window.PomodoroTimer.checkpoint();download('pomodoro-statistics.csv',exportCSV(),'text/csv;charset=utf-8');}),action('json',()=>{window.PomodoroTimer.checkpoint();download('pomodoro-history.json',store.exportJSON(),'application/json');}),action('import',()=>file.click()),action('clear',()=>{if(!confirm(a('confirmClear')))return;window.PomodoroTimer.checkpoint();store.clear();message=a('cleared');render();}),file);
  dialog.append(head,nav,filters,note,alert,controls,content,footer);document.body.append(dialog);
  function closeDialog(){dialog.close();document.body.style.overflow='';$('analyticsBtn').focus();}
  close.addEventListener('click',closeDialog);dialog.addEventListener('cancel',e=>{e.preventDefault();closeDialog();});
  $('analyticsBtn').addEventListener('click',()=>{window.PomodoroTimer.checkpoint();render();dialog.showModal();document.body.style.overflow='hidden';close.focus();});
  document.addEventListener('pomodoro:languagechange',()=>{message='';if(dialog.open)render();});
  document.addEventListener('pomodoro:analyticschange',()=>{if(dialog.open)renderContent();});
  function getRange(data=store.getData()){return model.range(period,from.value,to.value,data);}
  function render(){
    title.textContent=a('title');close.textContent=a('back');language.value=getLanguage();language.setAttribute('aria-label',t('language.label'));
    dialog.querySelectorAll('[data-key]').forEach(n=>n.textContent=a(n.dataset.key));
    tabs.forEach((key,i)=>{nav.children[i].textContent=a(key);nav.children[i].setAttribute('aria-selected',String(tab===key));nav.children[i].tabIndex=tab===key?0:-1;});
    nav.setAttribute('aria-label',a('navigation'));content.setAttribute('aria-labelledby','analyticsTab-'+tab);
    fromLabel.hidden=toLabel.hidden=period!=='custom';searchLabel.hidden=!['tasks','history'].includes(tab);sortLabel.hidden=tab!=='tasks';
    typeLabel.hidden=statusLabel.hidden=orderLabel.hidden=tab!=='history';trendLabel.hidden=tab!=='time';input.placeholder=a('search');renderContent();
  }
  function card(key,value,detail){const c=el('article','analytics-card panel');c.append(el('h3','',a(key)),el('strong','',value));if(detail)c.append(el('p','analytics-note',detail));return c;}
  function grid(items){const n=el('div','analytics-metrics');items.forEach(v=>n.append(card(...v)));content.append(n);}
  function section(key){const s=el('section','analytics-chart panel');s.append(el('h3','',a(key)));content.append(s);return s;}
  function empty(target=content){target.append(el('p','analytics-empty',a('empty')));}
  function bars(target,entries,unit='minutes'){
    if(!entries.length||entries.every(v=>!v[1])){empty(target);return;}
    const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox',`0 0 700 ${Math.max(80,entries.length*30)}`);svg.setAttribute('role','img');svg.setAttribute('aria-label',a('chartDescription'));
    const description=document.createElementNS(ns,'desc');description.textContent=entries.map(([key,value])=>`${key}: ${unit==='count'?number(value):minutes(value)}`).join('; ');svg.append(description);
    const max=entries.reduce((n,v)=>Math.max(n,v[1]),1);
    entries.forEach(([key,value],i)=>{const g=document.createElementNS(ns,'g'),rect=document.createElementNS(ns,'rect'),text=document.createElementNS(ns,'text'),num=document.createElementNS(ns,'text'),tip=document.createElementNS(ns,'title');
      text.textContent=String(key).length>24?String(key).slice(0,23)+'\u2026':key;text.setAttribute('x','0');text.setAttribute('y',String(i*30+19));
      rect.setAttribute('x','210');rect.setAttribute('y',String(i*30+5));rect.setAttribute('width',String(value/max*350));rect.setAttribute('height','18');rect.setAttribute('rx','3');
      const result=unit==='count'?number(value):minutes(value);num.textContent=result;num.setAttribute('x','570');num.setAttribute('y',String(i*30+19));tip.textContent=`${key}: ${result}`;g.append(tip,text,rect,num);svg.append(g);});target.append(svg);
  }
  function table(target,columns,rows){
    if(!rows.length){empty(target);return;}
    const wrap=el('div','analytics-table-wrap'),table=el('table'),head=el('thead'),tr=el('tr');columns.forEach(key=>{const th=el('th','',a(key));th.scope='col';tr.append(th);});head.append(tr);table.append(head);
    const body=el('tbody');rows.forEach(row=>{const tr=el('tr');row.forEach(value=>{const td=el('td');if(value instanceof Node)td.append(value);else td.textContent=String(value);tr.append(td);});body.append(tr);});table.append(body);wrap.append(table);target.append(wrap);
  }
  function focusTrend(summary,kind){
    const grouped=Object.create(null);for(const [date,item]of Object.entries(summary.daily).sort()){let key=date;if(kind==='monthly')key=date.slice(0,7);if(kind==='weekly'){const weekday=new Date(date+'T12:00:00Z').getUTCDay();key=model.plus(date,-(weekday+6)%7);}grouped[key]=(grouped[key]||0)+item.focus;}
    return Object.entries(grouped).map(([date,value])=>[date.length===7?new Intl.DateTimeFormat(getLanguage(),{month:'short',year:'numeric'}).format(new Date(date+'-15T12:00:00')):dateLabel(date),value]);
  }
  function renderContent(){
    const data=store.getData(),r=getRange(data);content.replaceChildren();const warning=store.getWarning();alert.textContent=message||(warning?t(warning):'');alert.hidden=!alert.textContent;
    note.textContent=a('coverage',{date:dateLabel(store.day(data.recordingSince))})+' '+a('localDates');
    if(!r){content.append(el('p','analytics-alert',a('invalidRange')));return;}
    if(selectedDay<r.start||selectedDay>r.end){selectedDay=r.end;calendar=new Date(selectedDay+'T12:00:00');}
    const summary=model.aggregate(data,r),current=window.PomodoroTasks.getTasks(),plan=model.planning(data,r);
    if(r.start<store.day(data.recordingSince))content.append(el('p','analytics-note',a('partialCoverage')));
    if(r.end<store.day(data.recordingSince)&&!['tasks','history'].includes(tab)){content.append(el('p','analytics-empty',a('unavailable')));return;}
    if(tab==='overview')overview(data,r,summary,current);if(tab==='time')timeAnalysis(summary);if(tab==='tasks')taskAnalysis(summary,current);if(tab==='planning')planning(plan);if(tab==='history')history(data,r,summary);if(tab==='studyMethods')window.PomodoroStudyAnalytics.render({data,r,content,section,table,bars,grid,minutes,number,el});
  }

  function overview(data,r,s,current){
    const covered=r.end>=store.day(data.recordingSince),value=ms=>covered?minutes(ms):a('unavailable');const streak=model.streaks(data),done=current.filter(v=>v.done).length;
    grid([['totalFocus',value(s.focus)],['totalBreak',value(s.rest)],['completedTasks',covered?number(s.completed):a('unavailable')],['pomodoros',covered?number(s.completedSessions):a('unavailable')],
      ['dailyAverage',value(s.focus/Math.max(1,model.days(r.start<store.day(data.recordingSince)?store.day(data.recordingSince):r.start,r.end)))],['sessionAverage',s.sessionAverage===null?a('unavailable'):minutes(s.sessionAverage)],
      ['completionRate',current.length?number(done/current.length*100)+'%':a('unavailable'),a('denominator',{done,total:current.length})],['currentStreak',number(streak.current),a('allRecorded')],['longestStreak',number(streak.longest),a('allRecorded')]]);
    const length=model.days(r.start,r.end),previous={start:model.plus(r.start,-length),end:model.plus(r.start,-1)},old=model.aggregate(data,previous);
    section('previous').append(el('p','',previous.start<store.day(data.recordingSince)?a('noBaseline'):a('previousValue',{duration:minutes(old.focus),difference:minutes(Math.abs(s.focus-old.focus)),direction:a(s.focus>=old.focus?'more':'less'),percent:old.focus?number((s.focus-old.focus)/old.focus*100)+'%':a('unavailable')})));
    bars(section('focusTrend'),focusTrend(s,length>62?'monthly':length>14?'weekly':'daily'));
    bars(section('distribution'),[[a('focus'),s.focus],[a('break'),s.rest]]);
    bars(section('categories'),Object.entries(s.categories).sort((a,b)=>b[1]-a[1]).map(([key,value])=>[key||a('uncategorized'),value]));
  }
  function timeAnalysis(s){
    grid([['totalFocus',minutes(s.focus)],['totalBreak',minutes(s.rest)],['completed',number(s.sessions.filter(v=>v.status==='completed').length)],['interrupted',number(s.interrupted)],['uninterruptedAverage',s.runAverage===null?a('unavailable'):minutes(s.runAverage)],['longestSession',minutes(s.longest)]]);
    const peak=s.hourly.indexOf(Math.max(...s.hourly));section('activePeriods').append(el('p','',s.focus?a('peak',{hour:new Intl.DateTimeFormat(getLanguage(),{hour:'numeric'}).format(new Date(2020,0,1,peak))}):a('empty')));
    bars(section('hourly'),s.hourly.map((value,hour)=>[new Intl.DateTimeFormat(getLanguage(),{hour:'numeric'}).format(new Date(2020,0,1,hour)),value]));
    bars(section('weekdays'),[1,2,3,4,5,6,0].map(day=>[new Intl.DateTimeFormat(getLanguage(),{weekday:'long'}).format(new Date(2024,0,7+day)),s.weekdays[day]]));
    bars(section('focusTrend'),focusTrend(s,trend));bars(section('perTask'),Object.values(s.tasks).sort((a,b)=>b.ms-a.ms).map(v=>[v.task?.text||a('unassigned'),v.ms]));
    bars(section('categories'),Object.entries(s.categories).map(([key,value])=>[key||a('uncategorized'),value]));
  }
  function taskAnalysis(s,current){
    const done=current.filter(v=>v.done).length,today=store.day(Date.now()),overdue=current.filter(v=>!v.done&&v.dueDate&&v.dueDate<today).length;
    grid([['pending',number(current.length-done),a('currentStatus')],['completedTasks',number(done),a('currentStatus')],['periodCompletions',number(s.completed)],['overdue',number(overdue),a('currentStatus')],['completionRate',current.length?number(done/current.length*100)+'%':a('unavailable'),a('denominator',{done,total:current.length})]]);
    const snapshots=new Map(s.events.map(e=>[e.task.id,e.task]));for(const v of Object.values(s.tasks))if(v.task)snapshots.set(v.task.id,v.task);
    current.forEach(v=>snapshots.set(v.id,v));
    const rows=[...snapshots.values()].filter(v=>(v.text+' '+v.category).toLowerCase().includes(search.toLowerCase()));const priorities={high:0,medium:1,low:2};
    rows.sort((x,y)=>taskSort==='title'?x.text.localeCompare(y.text,getLanguage()):taskSort==='priority'?priorities[x.priority]-priorities[y.priority]:taskSort==='estimate'?y.estimatedMinutes-x.estimatedMinutes:(s.tasks[y.id]?.ms||0)-(s.tasks[x.id]?.ms||0));
    table(section('taskStatistics'),['task','category','priority','status','estimated','actual'],rows.map(v=>[v.text+(current.some(c=>c.id===v.id)?'':' ('+a('deleted')+')'),v.category||a('uncategorized'),t('tasks.'+v.priority),a(v.done?'completed':'pending'),v.estimatedMinutes?minutes(v.estimatedMinutes*60000):t('duration.none'),minutes(s.tasks[v.id]?.ms||0)]));
    const cats=Object.create(null),prior=Object.create(null);for(const task of current){cats[task.category||'']=(cats[task.category||'']||0)+1;prior[task.priority]=(prior[task.priority]||0)+1;}
    const c=section('currentDistribution');c.append(el('p','analytics-note',a('currentStatus')));bars(c,Object.entries(cats).map(([key,value])=>[key||a('uncategorized'),value]),'count');bars(c,Object.entries(prior).map(([key,value])=>[t('tasks.'+key),value]),'count');
  }
  function planning(plan){
    content.append(el('p','analytics-note',a('tolerance')));
    grid([['estimated',minutes(plan.estimated*60000)],['actual',minutes(plan.actual*60000)],['absoluteDifference',minutes(plan.absolute*60000)],['percentage',plan.percent===null?a('unavailable'):number(plan.percent)+'%'],['mae',plan.mae===null?a('unavailable'):minutes(plan.mae*60000)],['below',number(plan.below)],['within',number(plan.within)],['above',number(plan.above)]]);
    bars(section('estimateComparison'),[[a('estimated'),plan.estimated*60000],[a('actual'),plan.actual*60000]]);
    table(section('individualResults'),['task','completedAt','estimated','actual','difference','percentage','classification'],plan.rows.map(v=>{const badge=el('span',v.state==='below'?'time-under':v.state==='above'?'time-over':'time-exact',a(v.state));return [v.task.text,timestamp(v.at),minutes(v.estimated*60000),minutes(v.actual*60000),(v.delta>=0?'+':'')+minutes(v.delta*60000),(v.percent>=0?'+':'')+number(v.percent)+'%',badge];}));
  }
  function history(data,r,s){
    const calendarSection=section('activity'),calendarControls=el('div','analytics-controls');
    const prev=action('previousCalendar',()=>{calendar.setDate(1);if(calendarMode==='year')calendar.setFullYear(calendar.getFullYear()-1);else calendar.setMonth(calendar.getMonth()-1);renderContent();});
    const next=action('nextCalendar',()=>{calendar.setDate(1);if(calendarMode==='year')calendar.setFullYear(calendar.getFullYear()+1);else calendar.setMonth(calendar.getMonth()+1);renderContent();});
    const mode=select('analyticsCalendarMode',[['month','monthView'],['year','yearView']],()=>{calendarMode=mode.value;renderContent();});mode.value=calendarMode;mode.querySelectorAll('option').forEach(o=>o.textContent=a(o.dataset.key));mode.setAttribute('aria-label',a('calendarView'));
    const ym=el('input');ym.type='month';ym.id='analyticsCalendarMonth';ym.value=`${calendar.getFullYear()}-${String(calendar.getMonth()+1).padStart(2,'0')}`;ym.setAttribute('aria-label',a('calendarDate'));ym.addEventListener('change',()=>{if(/^\d{4}-\d{2}$/.test(ym.value)){calendar=new Date(ym.value+'-01T12:00:00');renderContent();}});
    prev.textContent=a('previousCalendar');next.textContent=a('nextCalendar');calendarControls.append(prev,ym,next,mode);calendarSection.append(calendarControls);
    const year=calendar.getFullYear(),month=calendar.getMonth(),start=store.day(new Date(year,calendarMode==='year'?0:month,1,12)),end=store.day(new Date(year,calendarMode==='year'?12:month+1,0,12));
    const full=model.aggregate(data,{start,end}),scroller=el('div','heatmap-scroll'),map=el('div','heatmap-grid '+(calendarMode==='year'?'heatmap-year':'heatmap-month'));
    const weekdays=el('div','heatmap-weekdays');for(let i=0;i<7;i++)weekdays.append(el('span','',new Intl.DateTimeFormat(getLanguage(),{weekday:'short'}).format(new Date(2024,0,8+i))));if(calendarMode==='month')calendarSection.append(weekdays);
    const offset=(new Date(start+'T12:00:00').getDay()+6)%7;for(let i=0;i<offset;i++)map.append(el('span'));
    const max=Math.max(1,...Object.values(full.daily).map(v=>v.focus));
    for(let date=start;date<=end;date=model.plus(date,1)){
      const ms=full.daily[date]?.focus||0,b=el('button','heatmap-cell',calendarMode==='month'?String(Number(date.slice(-2))):'');b.type='button';b.dataset.date=date;b.dataset.level=ms?String(Math.max(1,Math.ceil(ms/max*4))):'0';b.disabled=date<r.start||date>r.end;b.setAttribute('aria-pressed',String(selectedDay===date));
      b.title=dateLabel(date)+': '+(date<store.day(data.recordingSince)?a('unavailable'):minutes(ms));b.setAttribute('aria-label',b.title);b.addEventListener('click',()=>{selectedDay=date;renderContent();});map.append(b);
    }
    scroller.append(map);calendarSection.append(scroller,el('p','analytics-note',a('heatmapLegend')));
    const d=model.aggregate(data,{start:selectedDay,end:selectedDay}),detail=section('selectedDay');detail.append(el('h4','',dateLabel(selectedDay)));detail.append(el('p','',selectedDay<store.day(data.recordingSince)?a('unavailable'):a('daySummary',{focus:minutes(d.focus),rest:minutes(d.rest),tasks:d.completed,pomodoros:d.completedSessions})));sessionTable(detail,d.sessions,true);
    sessionTable(section('sessionHistory'),s.sessions,false);
  }
  function sessionTable(target,sessions,dayOnly){
    const visible=sessions.filter(v=>(dayOnly||(sessionType==='all'||v.type===sessionType)&&(status==='all'||v.status===status))&&([v.task?.text,v.task?.category,...v.segments.flatMap(c=>[c.task?.text,c.task?.category])].filter(Boolean).join(' ')).toLowerCase().includes(search.toLowerCase())).sort((x,y)=>order==='oldest'?x.startAt.localeCompare(y.startAt):y.startAt.localeCompare(x.startAt));
    table(target,['started','ended','type','status','task','actual'],visible.map(v=>[timestamp(v.startAt),timestamp(v.endAt),a(v.type),a(v.status),[...new Set(v.segments.map(c=>c.task?.text||a('unassigned')))].join(', ')||v.task?.text||a('unassigned'),minutes(v.segments.reduce((n,c)=>n+c.ms,0))]));
  }
  function exportCSV(){
    const data=store.getData(),r=getRange(data);if(!r)return '';const s=model.aggregate(data,r),p=model.planning(data,r);
    const rows=[['record_type','date','task','focus_minutes','break_minutes','status','estimate_minutes','actual_minutes','difference_minutes','difference_percent'],['total',r.start+' / '+r.end,'',s.focus/60000,s.rest/60000]];
    for(const [date,v]of Object.entries(s.daily))rows.push(['day',date,'',v.focus/60000,v.rest/60000]);
    for(const v of p.rows)rows.push(['planning',v.date,v.task.text,'','','completed',v.estimated,v.actual,v.delta,v.percent]);
    for(const v of s.sessions)rows.push(['session',v.startAt,v.task?.text||'',v.type==='focus'?v.segments.reduce((n,c)=>n+c.ms,0)/60000:0,v.type!=='focus'?v.segments.reduce((n,c)=>n+c.ms,0)/60000:0,v.status]);
    return '\uFEFF'+rows.map(row=>row.map(value=>{let str=String(value??'');if(typeof value==='string'&&/^[=+\-@\t\r]/.test(str))str="'"+str;return '"'+str.replaceAll('"','""')+'"';}).join(',')).join('\r\n');
  }
  window.PomodoroAnalytics=Object.freeze({exportCSV,open:()=>$('analyticsBtn').click(),close:closeDialog});render();
})();
