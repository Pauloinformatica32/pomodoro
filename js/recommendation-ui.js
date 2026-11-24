/* Shared recommendation UI; translated labels never replace user-entered drafts. */
(() => {
  const state=window.PomodoroRecommendationState,engine=window.PomodoroRecommendationEngine,methods=window.PomodoroMethods,instances=new Set();
  const t=(key,values)=>window.PomodoroI18n.t('rec.'+key,values);
  const el=(tag,cls='',text)=>{const n=document.createElement(tag);n.className=cls;if(text!==undefined)n.textContent=text;return n;};
  const key=(tag,name,cls='')=>{const n=el(tag,cls);n.dataset.recKey=name;return n;};
  const label=(name,control)=>{const n=el('label');n.append(key('span',name),control);return n;};
  const number=n=>n===null||n===undefined?t('unavailable'):new Intl.NumberFormat(window.PomodoroI18n.getLanguage(),{maximumFractionDigits:1}).format(n);
  function explain(reason){const v={...reason.values};for(const [name,value]of Object.entries(v))if(value===null||value===undefined)v[name]=t('unavailable');else if(typeof value==='number')v[name]=number(value);if(v.style)v.style=t('style.'+v.style);if(v.activity)v.activity=t('activity.'+v.activity);return t(reason.key,v);}
  const configuration=method=>window.PomodoroI18n.t(method.kind==='flowtime'?'methods.flexibleConfig':'methods.config',{...method,ratio:number(method.breakRatio*100)});
  function mount(prefix='method',compact=false){
    const root=el('section','recommendation-section');root.id=prefix+'Recommendation';root.setAttribute('aria-labelledby',prefix+'RecommendationTitle');
    const title=key('h3','heading');title.id=prefix+'RecommendationTitle';const output=el('div','recommendation-result');output.id=prefix+'RecResult';
    const notice=el('p','analytics-note');notice.setAttribute('role','status');root.append(title,key('p','privacy','analytics-note'),output,notice);
    let lastProfile=null,lastRules=null,profileForm=null,rulesForm=null,profileDirty=false,rulesDirty=false;
    const profileFields={},ruleFields={};
    const button=(name,fn)=>{const n=key('button',name,'task-action');n.type='button';n.addEventListener('click',fn);return n;};
    function select(name,values,optional=false){const n=el('select');n.id=prefix+'Rec'+name[0].toUpperCase()+name.slice(1);n.required=!optional;if(!optional){const empty=key('option','choose');empty.value='';n.append(empty);}for(const value of values){const o=key('option',name+'.'+value);o.value=value;n.append(o);}return n;}
    function numeric(name,min,max,step=1){const n=el('input');n.id=prefix+'Rec'+name[0].toUpperCase()+name.slice(1);n.type='number';n.min=String(min);n.max=String(max);n.step=String(step);n.required=true;return n;}
    if(!compact){
      const details=el('details','recommendation-questionnaire');details.id=prefix+'RecOnboarding';details.append(key('summary','questionnaire'),key('p','startingNote','analytics-note'));
      profileForm=el('form','recommendation-form');profileForm.id=prefix+'RecProfile';
      profileFields.attention=select('attention',['short','medium','long','extended','unsure']);profileFields.activity=select('activity',['reading','review','problem','writing','creative','mixed']);profileFields.fatigue=select('fatigue',['low','moderate','high','unsure']);profileFields.availableMinutes=numeric('availableMinutes',2,480);profileFields.structure=select('structure',['countdown','flowtime','any']);
      profileFields.category=el('input');profileFields.category.id=prefix+'RecCategory';profileFields.category.maxLength=80;profileFields.category.autocomplete='off';profileFields.difficulty=select('difficulty',['unknown','light','moderate','demanding'],true);
      for(const [name,control]of Object.entries(profileFields))profileForm.append(label(name,control));
      const submit=key('button','saveProfile','task-action');submit.type='submit';profileForm.append(submit,key('p','contextNote','analytics-note'));details.append(profileForm);root.append(details);
      profileForm.addEventListener('input',()=>{profileDirty=true;});profileForm.addEventListener('change',()=>{profileDirty=true;});
      profileForm.addEventListener('submit',e=>{e.preventDefault();const p=Object.fromEntries(Object.entries(profileFields).map(([name,n])=>[name,name==='availableMinutes'?Number(n.value):n.value]));if(!engine.validateProfile(p))return;profileDirty=false;methods.preferences({...methods.preferences(),recommendations:true});state.saveProfile(p);notice.textContent=t(state.getWarning()?'storageError':'saved');});
      const rules=el('details','recommendation-rules');rules.append(key('summary','rulesHeading'),key('p','rulesNote','analytics-note'));
      rulesForm=el('form','recommendation-form');rulesForm.id=prefix+'RecRules';
      for(const name of Object.keys(engine.DEFAULT_RULES)){let min=3,max=50,step=1;if(name==='minSessions'){min=10;max=200;}else if(name==='minPerMethod'){min=5;max=50;}else if(name==='recentSessions'){min=20;max=500;}else if(name.endsWith('Cap')){min=5;max=60;}else if(name.startsWith('target')){min=1;max=120;}else if(name.endsWith('Weight')){min=0;max=10;step=.25;}const n=numeric(name,min,max,step);ruleFields[name]=n;rulesForm.append(label('rule.'+name,n));}
      const saveRules=key('button','saveRules','task-action');saveRules.type='submit';rulesForm.append(saveRules,button('restoreRules',()=>{rulesDirty=false;state.saveRules(engine.DEFAULT_RULES);notice.textContent=t('rulesSaved');}));rules.append(rulesForm);root.append(rules);
      rulesForm.addEventListener('input',()=>{rulesDirty=true;});rulesForm.addEventListener('submit',e=>{e.preventDefault();rulesDirty=false;state.saveRules(Object.fromEntries(Object.entries(ruleFields).map(([k,n])=>[k,Number(n.value)])));notice.textContent=t(state.getWarning()?'storageError':'rulesSaved');});
    }
    function apply(method){if(methods.apply(method.id,method))document.dispatchEvent(new CustomEvent('pomodoro:recommendationapplied',{detail:{method}}));}
    function refresh(){
      const saved=state.get();root.querySelectorAll('[data-rec-key]').forEach(n=>n.textContent=t(n.dataset.recKey));
      if(!compact){const profileKey=JSON.stringify(saved.profile);if(!profileDirty&&profileKey!==lastProfile){for(const [name,control]of Object.entries(profileFields))control.value=saved.profile?.[name]??(name==='difficulty'?'unknown':'');lastProfile=profileKey;}const rulesKey=JSON.stringify(saved.rules);if(!rulesDirty&&rulesKey!==lastRules){for(const [name,control]of Object.entries(ruleFields))control.value=saved.rules[name];lastRules=rulesKey;}}
      const data=window.PomodoroAnalyticsStore.getData(),value=state.result(data);output.replaceChildren();
      if(value.state==='disabled'){output.append(el('p','analytics-note',t('disabled')),button('enable',()=>methods.preferences({...methods.preferences(),recommendations:true})));}
      else if(saved.dismissed===state.fingerprint(value)){output.append(el('p','analytics-note',t('dismissed')),button('show',()=>state.show()));}
      else if(value.state==='insufficient'){output.append(el('p','analytics-note',t('insufficient',{count:value.count,minimum:value.minimum})));}
      else {
        output.append(el('p','method-evidence',t(value.state==='initial'?'initialLabel':'adaptiveLabel')),el('h4','',methods.name(value.method)),el('p','',configuration(value.method)),el('p','analytics-note',t('samples',{total:value.analyzed,candidate:value.count,window:value.rules.recentSessions})));
        const list=el('ul','recommendation-reasons');value.reasons.forEach(reason=>list.append(el('li','',explain(reason))));output.append(list,button('apply',()=>apply(value.method)));
        const alternatives=el('div','recommendation-alternatives');alternatives.append(el('h4','',t('alternatives')));
        value.alternatives.forEach(v=>{const line=el('div','recommendation-alternative');line.append(el('p','',methods.name(v.method)+' / '+configuration(v.method)),el('p','analytics-note',t(v.experimental?'experiment':'alternativeSamples',{count:v.count})),button('tryAlternative',()=>apply(v.method)));alternatives.append(line);});output.append(alternatives);
      }
      output.append(el('p','analytics-note',t('limits')));
      const actions=el('div','recommendation-actions');
      if(value.state!=='disabled')actions.append(button('dismiss',()=>state.dismiss(value)),button('disable',()=>methods.preferences({...methods.preferences(),recommendations:false})));
      actions.append(button('reset',()=>{if(!confirm(t('resetConfirm')))return;profileDirty=rulesDirty=false;state.reset(window.PomodoroAnalyticsStore.getData());notice.textContent=t(state.getWarning()?'storageError':'resetDone');}));
      if(compact)actions.append(button('setup',()=>{window.PomodoroAnalytics?.close();document.getElementById('methodBtn').click();document.getElementById('methodRecommendation')?.scrollIntoView({block:'start'});}));output.append(actions);
      output.querySelectorAll('[data-rec-key]').forEach(n=>n.textContent=t(n.dataset.recKey));
      if(state.getWarning())notice.textContent=t('storageError');
    }
    const instance={root,refresh};instances.add(instance);refresh();return {element:root,refresh};
  }
  function refreshAll(){for(const item of instances){if(!item.root.isConnected){instances.delete(item);continue;}item.refresh();}}
  for(const event of ['pomodoro:analyticschange','pomodoro:methodpreferences','pomodoro:methodchange','pomodoro:recommendationchange','pomodoro:languagechange','pomodoro:taskchange'])document.addEventListener(event,refreshAll);
  window.PomodoroRecommendationsUI=Object.freeze({mount,explain,configuration});
})();
