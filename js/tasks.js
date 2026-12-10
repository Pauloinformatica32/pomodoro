/* Task persistence, migration and UI. No timer state is owned here. */
(() => {
  const { t, getLanguage } = window.PomodoroI18n;
  const KEY = 'pomodoro.tasks.v1', PREFS = 'pomodoro.tasks.preferences.v1';
  const $ = id => document.getElementById(id);
  const read = (key, fallback) => { try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; } };
  const uid = () => globalThis.crypto?.randomUUID?.() || `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
  const text = (v, max) => typeof v === 'string' ? v.trim().slice(0, max) : '';
  const count = (v, fallback, max) => Number.isSafeInteger(v) && v >= 0 ? Math.min(v, max) : fallback;
  const date = v => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v) && !Number.isNaN(Date.parse(v)) && new Date(v).toISOString().slice(0,10) === v ? v : '';
  const ids = new Set();
  const raw = read(KEY, []);
  let tasks = (Array.isArray(raw) ? raw : []).filter(v => v && typeof v === 'object' && text(v.text ?? v.title,120)).map(v => {
    let id = typeof v.id === 'string' && v.id ? v.id : uid();
    if (ids.has(id)) id = uid();
    ids.add(id);
    return { id, text: text(v.text ?? v.title,120), done: v.done === true || v.completed === true,
      description: text(v.description,2000), priority: ['low','medium','high'].includes(v.priority) ? v.priority : 'medium',
      dueDate: date(v.dueDate), category: text(v.category,80), estimatedPomodoros: Math.max(1,count(v.estimatedPomodoros,1,9999)),
      completedPomodoros: count(v.completedPomodoros,0,999999),
      estimatedMinutes: count(v.estimatedMinutes,0,59999),
      actualFocusMs: count(v.actualFocusMs,0,Number.MAX_SAFE_INTEGER),
      originalEstimatedMinutes: Number.isSafeInteger(v.originalEstimatedMinutes) && v.originalEstimatedMinutes > 0 && v.originalEstimatedMinutes <= 59999 ? v.originalEstimatedMinutes : null,
      createdAt: typeof v.createdAt === 'string' && Number.isFinite(Date.parse(v.createdAt)) ? new Date(v.createdAt).toISOString() : new Date().toISOString() };
  });
  const saved = read(PREFS, {});
  let active = tasks.some(v => v.id === saved?.active) ? saved.active : null;
  let filter = ['all','pending','completed'].includes(saved?.filter) ? saved.filter : 'all';
  let sort = ['created','priority','due','title'].includes(saved?.sort) ? saved.sort : 'created';
  let editing = null, returnFocus = null;
  const dialog = $('taskDialog');
  const presets = [0,15,25,30,45,60,90,120];
  let durationEditor = null;
  function timeComparison(task) {
    const estimated = task.estimatedMinutes ? (task.originalEstimatedMinutes ?? task.estimatedMinutes) : 0;
    const actual = task.actualFocusMs || 0;
    const difference = estimated ? actual / 60000 - estimated : null;
    return { estimated, actual, difference, percent: estimated ? difference / estimated * 100 : null,
      state: !estimated || actual === estimated*60000 ? 'exact' : actual < estimated*60000 ? 'under' : 'over' };
  }
  const number = value => new Intl.NumberFormat(getLanguage(), {maximumFractionDigits:2}).format(value);
  function comparisonLabel(stats) {
    return stats.state==='exact' ? t('tracking.exact') : t('tracking.'+stats.state,{minutes:number(Math.abs(stats.difference)),percent:number(Math.abs(stats.percent))});
  }
  function refreshTimeStats() {
    $('taskList').querySelectorAll('.task-time-stats').forEach(container=>{
      const task=tasks.find(v=>v.id===container.dataset.taskId); if(!task)return;
      const stats=timeComparison(task); container.replaceChildren();
      container.append(node('span','task-actual',t('tracking.actual',{minutes:number(stats.actual/60000)})));
      if(stats.estimated) {
        if(task.done) container.append(node('span','task-time-comparison time-'+stats.state,comparisonLabel(stats)));
        else {
          const bar=node('progress','task-progress task-time-progress time-'+stats.state);
          bar.max=stats.estimated*60000;bar.value=Math.min(stats.actual,bar.max);
          bar.setAttribute('aria-label',t('tracking.progress',{actual:number(stats.actual/60000),estimated:number(stats.estimated)}));container.append(bar);
        }
      }
    });
    const detail=$('taskTimeDetails'),task=tasks.find(v=>v.id===editing);
    detail.hidden=!task; if(!task)return;
    const stats=timeComparison(task);detail.replaceChildren(node('h3','',t('tracking.heading')));
    detail.append(node('p','',t('tracking.actual',{minutes:number(stats.actual/60000)})));
    if(stats.estimated) {
      detail.append(node('p','',t('tracking.estimate',{minutes:number(stats.estimated)})),node('p','time-'+stats.state,comparisonLabel(stats)));
    }
    detail.append(node('p','tracking-note',t('tracking.note')));
  }
  function willChange() { document.dispatchEvent(new Event('pomodoro:taskwillchange')); }
  function didChange() { document.dispatchEvent(new Event('pomodoro:taskchange')); }
  function formatDuration(value) {
    const hours=Math.floor(value/60), minutes=value%60;
    return t(hours ? (minutes ? 'duration.mixedFormat' : 'duration.hourFormat') : 'duration.minuteFormat', {hours,minutes});
  }
  function durationPicker(container, prefix, value=0) {
    const select=node('select','duration-select'); select.id=prefix+'Select';
    presets.forEach(minutes=>{const option=node('option','');option.value=String(minutes);select.append(option);});
    const custom=node('option','');custom.value='custom';select.append(custom);
    select.value=presets.includes(value)?String(value):'custom';
    const fields=node('div','duration-custom'); fields.hidden=select.value!=='custom';
    function input(unit,max,value) {
      const label=node('label',''),caption=node('span','');caption.dataset.durationKey='duration.'+unit;
      const control=node('input','');control.type='number';control.id=prefix+(unit==='hours'?'Hours':'Minutes');
      control.min='0';control.max=String(max);control.step='1';control.value=String(value);control.required=true;
      label.append(caption,control);fields.append(label);return control;
    }
    const hours=input('hours',999,Math.floor(value/60)), minutes=input('minutes',59,value%60);
    function visibility() { fields.hidden=select.value!=='custom'; hours.disabled=minutes.disabled=fields.hidden; }
    select.addEventListener('change',visibility);visibility();container.append(select,fields);
    return { container, select, value() {
      if(select.value!=='custom') return Number(select.value);
      for(const control of [hours,minutes]) if(!control.reportValidity()) return null;
      return Number(hours.value)*60+Number(minutes.value);
    }};
  }
  function translateDurations() {
    document.querySelectorAll('.duration-picker').forEach(container=>{
      const select=container.querySelector('select'); select.setAttribute('aria-label',t('duration.label'));
      [...select.options].forEach(option=>{option.textContent=option.value==='custom'?t('duration.custom'):Number(option.value)===0?t('duration.none'):formatDuration(Number(option.value));});
    });
    document.querySelectorAll('[data-duration-key]').forEach(n=>n.textContent=t(n.dataset.durationKey));
    $('pendingDuration').textContent=t('duration.total',{duration:formatDuration(tasks.reduce((sum,task)=>sum+(task.done?0:task.estimatedMinutes),0))});
  }
  const quickDuration=durationPicker($('quickDuration'),'quickDuration');
  function editDuration(task) {
    const container=node('form','duration-inline');
    const pickerContainer=node('div','duration-picker');
    const picker=durationPicker(pickerContainer,'editDuration',task.estimatedMinutes);
    const save=button('duration-save','duration.save',()=>{});save.type='submit';
    const cancel=button('duration-cancel','duration.cancel',()=>{durationEditor=null;render(task.id,'.task-duration');});
    save.dataset.durationKey='duration.save';cancel.dataset.durationKey='duration.cancel';
    container.append(pickerContainer,save,cancel);
    container.addEventListener('submit',e=>{
      e.preventDefault();const value=picker.value();if(value===null)return;
      willChange();const current=tasks.find(v=>v.id===task.id);if(current)current.estimatedMinutes=value;
      durationEditor=null;persist();render(task.id,'.task-duration');
    });
    container.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();cancel.click();}});
    durationEditor={id:task.id,container};render();picker.select.focus();
  }
  let taskDirty=false;
  let knownTasks=new Map(tasks.map(task=>[task.id,JSON.stringify(task)]));
  const metadata=task=>JSON.stringify([task.text,task.category,task.priority,task.dueDate,task.estimatedMinutes]);
  function persist(immediate=true) {
    const next=new Map(tasks.map(task=>[task.id,JSON.stringify(task)]));
    for(const task of tasks){
      const before=knownTasks.get(task.id),old=before?JSON.parse(before):null;
      const kind=!old?'created':old.done!==task.done?(task.done?'completed':'reopened'):metadata(old)!==metadata(task)?'updated':null;
      if(kind)window.PomodoroAnalyticsStore.taskEvent(kind,task);
    }
    for(const [id,value] of knownTasks)if(!next.has(id))window.PomodoroAnalyticsStore.taskEvent('deleted',JSON.parse(value));
    knownTasks=next;taskDirty=true;
    if(immediate)flushTasks();
  }
  function flushTasks() {
    if(!taskDirty)return;
    try {
      localStorage.setItem(KEY, JSON.stringify(tasks));
      localStorage.setItem(PREFS, JSON.stringify({active, filter, sort}));
      $('taskStorageError').hidden = true;taskDirty=false;
    } catch { $('taskStorageError').hidden = false; }
  }
  function node(tag, cls, value) {
    const n = document.createElement(tag); n.className = cls; if (value !== undefined) n.textContent = value; return n;
  }
  function button(cls, key, action) {
    const n = node('button', 'task-action '+cls, t(key)); n.type='button'; n.dataset.label=key; n.addEventListener('click',action); return n;
  }
  function activeLabel() {
    const task = tasks.find(v => v.id === active);
    $('activeTask').textContent = task ? t('tasks.active',{task:task.text}) : t('tasks.noActive');
  }
  function translate() {
    activeLabel();
    translateDurations();
    refreshTimeStats();
    $('taskDialogTitle').textContent=t(editing ? 'tasks.editHeading' : 'tasks.advanced');
    $('taskList').querySelectorAll('.task-item').forEach(row => {
      const task=tasks.find(v => v.id===row.dataset.id); if (!task) return;
      row.querySelector('input').setAttribute('aria-label',t(task.done?'tasks.incomplete':'tasks.complete',{task:task.text}));
      row.querySelectorAll('[data-label]').forEach(n => n.textContent=t(n.dataset.label));
      row.querySelector('.task-delete').setAttribute('aria-label',t('tasks.delete',{task:task.text}));
      row.querySelector('.task-edit').setAttribute('aria-label',`${t('tasks.edit')}: ${task.text}`);
      const duration=row.querySelector('.task-duration');
      duration.querySelector('span').textContent=task.estimatedMinutes?formatDuration(task.estimatedMinutes):t('duration.none');
      duration.setAttribute('aria-label',t('duration.edit',{task:task.text}));
      duration.title=t('duration.edit',{task:task.text});
      const focus=row.querySelector('.task-focus');
      focus.textContent=t(task.id===active?'tasks.selected':'tasks.focus');
      focus.setAttribute('aria-label',`${focus.textContent}: ${task.text}`);
      row.querySelector('.task-progress-label').textContent=t('tasks.progress',{done:task.completedPomodoros,total:task.estimatedPomodoros});
      row.querySelector('progress').setAttribute('aria-label',`${task.text}: ${t('tasks.progress',{done:task.completedPomodoros,total:task.estimatedPomodoros})}`);
      const due=row.querySelector('time');
      if(due) due.textContent=new Intl.DateTimeFormat(getLanguage()).format(new Date(task.dueDate+'T12:00:00'));
    });
    const empty=$('taskList').querySelector('.task-empty'); if(empty) empty.textContent=t(tasks.length?'tasks.noMatches':'tasks.empty');
  }
  function render(focusId, focusClass) {
    $('taskList').replaceChildren();
    const visible=tasks.filter(v => filter==='all' || (filter==='completed'?v.done:!v.done));
    const priority={high:0,medium:1,low:2};
    visible.sort((a,b) => {
      if(sort==='priority') return priority[a.priority]-priority[b.priority];
      if(sort==='due') return (a.dueDate||'9999').localeCompare(b.dueDate||'9999');
      if(sort==='title') return a.text.localeCompare(b.text,getLanguage());
      return a.createdAt.localeCompare(b.createdAt);
    });
    const now=new Date(), today=`${now.getFullYear()}-${String(now.getMonth()+1).padStart(2,'0')}-${String(now.getDate()).padStart(2,'0')}`;
    visible.forEach(task => {
      const row=node('li','task-item'+(task.done?' done':'')+(task.id===active?' is-active':'')); row.dataset.id=task.id;
      const check=node('input',''); check.type='checkbox'; check.checked=task.done;
      check.addEventListener('change',()=>{willChange();task.done=check.checked;didChange(); persist(); render(task.id,'input');});
      const body=node('div','task-body');
      const heading=node('div','task-title-line');
      const duration=node('button','task-duration');duration.type='button';
      const clock=document.createElementNS('http://www.w3.org/2000/svg','svg');clock.setAttribute('viewBox','0 0 24 24');clock.setAttribute('aria-hidden','true');
      const face=document.createElementNS(clock.namespaceURI,'circle');face.setAttribute('cx','12');face.setAttribute('cy','12');face.setAttribute('r','9');
      const hands=document.createElementNS(clock.namespaceURI,'path');hands.setAttribute('d','M12 7v5l3 2');clock.append(face,hands);
      duration.append(clock,node('span',''));duration.addEventListener('click',()=>editDuration(task));
      heading.append(node('span','task-text',task.text),duration);body.append(heading);
      if(durationEditor?.id===task.id)body.append(durationEditor.container);
      const details=node('details','task-details');
      const detailSummary=node('summary','task-details-toggle','•••'); details.append(detailSummary);
      if(task.description) details.append(node('p','task-description',task.description));
      const meta=node('div','task-meta'); const pr=node('span','task-priority'); pr.dataset.label='tasks.'+task.priority; meta.append(pr);
      if(task.category) meta.append(node('span','task-category',task.category));
      if(task.dueDate) { const due=node('time',''); due.dateTime=task.dueDate; meta.append(due);
        if(!task.done && task.dueDate<today) { const late=node('span','task-overdue'); late.dataset.label='tasks.overdue'; meta.append(late); }
      }
      details.append(meta,node('span','task-progress-label'));
      const progress=node('progress','task-progress'); progress.max=task.estimatedPomodoros; progress.value=Math.min(task.completedPomodoros,task.estimatedPomodoros); details.append(progress);
      const timeStats=node('div','task-time-stats');timeStats.dataset.taskId=task.id;details.append(timeStats);
      const actions=node('div','task-actions');
      const focus=button('task-focus','tasks.focus',()=>{willChange();active=active===task.id?null:task.id;didChange();persist();render(task.id,'.task-focus');}); focus.setAttribute('aria-pressed',String(active===task.id));
      actions.append(focus,button('task-edit','tasks.edit',()=>open(task)),button('task-delete','tasks.delete',()=>{
        willChange();tasks=tasks.filter(v=>v.id!==task.id); if(active===task.id) active=null;didChange(); persist();render();
        ($('taskList').querySelector('button')||$('taskInput')).focus();
      }));
      // Deletion labels contain the task name, while the visible action stays compact.
      actions.lastChild.dataset.label='tasks.remove';
      details.append(actions); body.append(details); row.append(check,body); $('taskList').append(row);
    });
    if(!visible.length) $('taskList').append(node('li','task-empty'));
    translate();
    if(focusId) [...$('taskList').children].find(v=>v.dataset.id===focusId)?.querySelector(focusClass)?.focus();
  }
  function open(task) {
    willChange();editing=task?.id||null; returnFocus=document.activeElement;
    $('taskTitle').value=task?.text||$('taskInput').value;
    $('taskDescription').value=task?.description||''; $('taskPriority').value=task?.priority||'medium';
    $('taskDue').value=task?.dueDate||''; $('taskCategory').value=task?.category||'';
    $('taskEstimate').value=task?.estimatedPomodoros||1; $('taskCompleted').value=task?.completedPomodoros||0;
    translate(); dialog.showModal(); $('taskTitle').focus();
  }
  function close() { dialog.close(); if(returnFocus?.isConnected) returnFocus.focus(); else $('taskAdvanced').focus(); }
  $('taskClose').addEventListener('click',close);
  dialog.addEventListener('cancel',e=>{e.preventDefault();close();});
  $('taskAdvanced').addEventListener('click',()=>open());
  $('taskEditor').addEventListener('submit',e=>{
    e.preventDefault(); const title=$('taskTitle').value.trim(); if(!title) { $('taskTitle').focus();return; }
    willChange();const task=tasks.find(v=>v.id===editing);
    const values={text:title,description:$('taskDescription').value.trim(),priority:$('taskPriority').value,dueDate:date($('taskDue').value),category:$('taskCategory').value.trim(),estimatedPomodoros:Number($('taskEstimate').value),completedPomodoros:Number($('taskCompleted').value)};
    if(task) Object.assign(task,values); else tasks.push({id:uid(),done:false,actualFocusMs:0,originalEstimatedMinutes:null,estimatedMinutes:0,createdAt:new Date().toISOString(),...values});
    persist();render();close();
  });
  $('taskForm').addEventListener('submit',e=>{
    e.preventDefault(); const title=$('taskInput').value.trim(); if(!title)return;
    const estimatedMinutes=quickDuration.value();if(estimatedMinutes===null)return;
    tasks.push({id:uid(),text:title,estimatedMinutes,actualFocusMs:0,originalEstimatedMinutes:null,done:false,description:'',priority:'medium',dueDate:'',category:'',estimatedPomodoros:1,completedPomodoros:0,createdAt:new Date().toISOString()});
    $('taskInput').value='';persist();render();
  });
  $('taskFilter').value=filter; $('taskSort').value=sort;
  $('taskFilter').addEventListener('change',e=>{filter=e.target.value;persist();render();});
  $('taskSort').addEventListener('change',e=>{sort=e.target.value;persist();render();});
  document.addEventListener('pomodoro:languagechange',translate);
  window.PomodoroTasks=Object.freeze({activeId:()=>active, getTasks:()=>JSON.parse(JSON.stringify(tasks)), getTask:id=>tasks.find(v=>v.id===id)||null, flush:flushTasks,
    addFocusTime(id, milliseconds) {
      const task=tasks.find(v=>v.id===id);
      if(!task || task.done || !Number.isSafeInteger(milliseconds) || milliseconds<=0)return;
      if(task.originalEstimatedMinutes===null && task.estimatedMinutes>0)task.originalEstimatedMinutes=task.estimatedMinutes;
      task.actualFocusMs=Math.min(Number.MAX_SAFE_INTEGER,task.actualFocusMs+milliseconds);
      persist(false);refreshTimeStats();
    },credit(id){
    const task=tasks.find(v=>v.id===id); if(!task)return;
    task.completedPomodoros=Math.min(999999,task.completedPomodoros+1);persist();render();
  }});
  persist();render();
})();
