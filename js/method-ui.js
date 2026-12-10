/* Accessible method selection and optional feedback; opening this UI never pauses. */
(() => {
  const methods=window.PomodoroMethods,{t}=window.PomodoroI18n,$=id=>document.getElementById(id),m=(key,values)=>t('methods.'+key,values);
  const el=(tag,cls='',text)=>{const n=document.createElement(tag);n.className=cls;if(text!==undefined)n.textContent=text;return n;};
  const keyed=(tag,key,cls='')=>{const n=el(tag,cls);n.dataset.methodKey=key;return n;};
  const button=(key,fn)=>{const n=keyed('button',key,'task-action');n.type='button';n.addEventListener('click',fn);return n;};
  const dialog=el('dialog','method-dialog panel');dialog.id='methodDialog';dialog.setAttribute('aria-labelledby','methodTitle');
  const head=el('div','method-heading'),title=keyed('h2','heading');title.id='methodTitle';head.append(title,button('close',close));dialog.append(head);
  const choice=el('select');choice.id='methodChoice';
  const label=(key,control)=>{const n=el('label');n.append(keyed('span',key),control);return n;};
  dialog.append(label('choose',choice));
  const recommender=window.PomodoroRecommendationsUI.mount('method');dialog.append(recommender.element);
  const info=el('section','method-information');info.id='methodInformation';dialog.append(info);
  const form=el('form','method-editor');form.id='methodEditor';const fields=el('div','method-fields');
  function numeric(id,key,min,max,value){const n=el('input');n.id=id;n.type='number';n.min=String(min);n.max=String(max);n.step='1';n.required=true;n.value=String(value);fields.append(label(key,n));return n;}
  const focus=numeric('methodFocus','focus',1,120,25),short=numeric('methodShort','short',1,60,5),long=numeric('methodLong','long',1,90,15),cycles=numeric('methodCycles','cycles',1,12,4),ratio=numeric('methodRatio','ratio',5,100,20);
  const name=el('input');name.id='methodPresetName';name.maxLength=60;name.autocomplete='off';fields.append(label('presetName',name));
  const notice=keyed('p','modified','analytics-note');form.append(fields,notice);
  const actions=el('div','method-actions'),apply=keyed('button','apply','task-action');apply.type='submit';apply.id='applyMethod';
  actions.append(apply,button('restore',()=>{load(methods.defaults(choice.value));message.textContent=m('restored');}),button('savePreset',()=>{
    if(!form.reportValidity())return;const draft=read();const id=methods.savePreset(name.value,draft);
    if(!id){message.textContent=m('presetInvalid');name.focus();return;}populate(id);load(methods.config(id));message.textContent=m('presetSaved');
  }));form.append(actions);dialog.append(form);
  const preferences=el('form','method-preferences');preferences.id='methodPreferences';preferences.append(keyed('h3','preferences'));
  const recommend=el('input');recommend.id='methodRecommendations';recommend.type='checkbox';const ratings=el('input');ratings.id='methodRatings';ratings.type='checkbox';
  for(const [key,control]of [['recommendations',recommend],['ratings',ratings]]){const wrap=label(key,control);wrap.className='method-toggle';preferences.append(wrap);}
  const preferred=el('input');preferred.id='methodPreferred';preferred.type='number';preferred.min='1';preferred.max='120';preferred.required=true;
  const kind=el('select');kind.id='methodPreferredKind';for(const [value,key]of [['any','anyStyle'],['countdown','fixedStyle'],['flowtime','flexibleStyle']]){const option=keyed('option',key);option.value=value;kind.append(option);}
  preferences.append(label('preferred',preferred),label('preferredKind',kind));const savePreferences=keyed('button','savePreferences','task-action');savePreferences.type='submit';preferences.append(savePreferences,keyed('p','recommendationsCaveat','analytics-note'));dialog.append(preferences);
  const message=el('p','analytics-note');message.id='methodMessage';message.setAttribute('role','status');dialog.append(message);document.body.append(dialog);
  let selectedDraft=null;
  function populate(value=methods.current().id){choice.replaceChildren();for(const item of methods.list()){const option=el('option','',methods.name(item));option.value=item.id;choice.append(option);}choice.value=value;}
  function load(value){selectedDraft=value;focus.value=value.focus;short.value=value.short;long.value=value.long;cycles.value=value.cycles;ratio.value=Math.round(value.breakRatio*100);name.value='';const flow=value.kind==='flowtime';focus.disabled=long.disabled=cycles.disabled=flow;ratio.disabled=!flow;for(const control of [focus,long,cycles])control.parentElement.hidden=flow;ratio.parentElement.hidden=!flow;renderInfo();}
  function read(){return {...selectedDraft,focus:Number(focus.value),short:Number(short.value),long:Number(long.value),cycles:Number(cycles.value),breakRatio:Number(ratio.value)/100};}
  function renderInfo(){
    if(!selectedDraft)return;const base=methods.registry.find(v=>v.id===selectedDraft.baseId)||methods.registry.at(-1);info.replaceChildren();
    const changed=['focus','short','long','cycles','breakRatio'].some(key=>read()[key]!==base[key]);
    info.append(el('p','method-evidence',m(base.kind==='flowtime'?'flexibleEvidence':changed?'adaptation':base.evidence)),el('p','',m(base.id+'.description')),el('p','analytics-note',m('useCases')+': '+m(base.id+'.uses')),el('p','analytics-note',m('limitations')+': '+m(base.id+'.limitations')),el('p','analytics-note',m('noOptimum')));
    const refs=el('details');refs.append(keyed('summary','science'));
    for(const key of base.refs){const ref=methods.references[key],p=el('p','analytics-note'),link=el('a','',ref.label);link.href=ref.url;link.target='_blank';link.rel='noopener noreferrer';p.append(link,el('span','',': '+m('reference.'+key)));refs.append(p);}info.append(refs);
    refs.querySelector('summary').textContent=m('science');
  }
  function refresh(){
    const methodName=methods.name(methods.current());
    $('methodCurrentName').textContent=methodName;
    $('methodBtn').setAttribute('aria-label',m('selected',{method:methodName}));
    $('methodBtn').title=m('selected',{method:methodName});
    document.querySelectorAll('[data-method-key]').forEach(n=>n.textContent=m(n.dataset.methodKey));
    if(dialog.open){const value=choice.value;populate(value);renderInfo();renderRecommendation();}
  }
  function renderRecommendation(){recommender.refresh();}
  function close(){dialog.close();document.body.style.overflow='';$('methodBtn').focus();}
  $('methodBtn').addEventListener('click',()=>{populate();load(methods.current());const pref=methods.preferences();recommend.checked=pref.recommendations;ratings.checked=pref.ratings;preferred.value=pref.preferredMinutes;kind.value=pref.preferredKind;message.textContent=methods.getWarning()?m('storageError'):'';dialog.showModal();document.body.style.overflow='hidden';refresh();choice.focus();});
  form.addEventListener('input',renderInfo);
  dialog.addEventListener('cancel',e=>{e.preventDefault();close();});choice.addEventListener('change',()=>load(methods.config(choice.value)));
  form.addEventListener('submit',e=>{e.preventDefault();if(methods.apply(choice.value,read()))close();});
  preferences.addEventListener('submit',e=>{e.preventDefault();methods.preferences({recommendations:recommend.checked,ratings:ratings.checked,preferredMinutes:Number(preferred.value),preferredKind:kind.value});message.textContent=m(methods.getWarning()?'storageError':'preferencesSaved');renderRecommendation();});
  const flow=el('dialog','method-break-dialog panel');flow.id='flowBreakDialog';flow.setAttribute('aria-labelledby','flowBreakTitle');const flowTitle=keyed('h2','breakHeading');flowTitle.id='flowBreakTitle';
  const flowForm=el('form');flowForm.id='flowBreakForm';const flowMinutes=el('input');flowMinutes.id='flowBreakMinutes';flowMinutes.type='number';flowMinutes.min='1';flowMinutes.max='120';flowMinutes.step='1';flowMinutes.required=true;
  const flowRule=el('p','analytics-note');flowRule.id='flowRule';const start=keyed('button','startBreak','task-action');start.type='submit';
  const closeBreak=()=>{flow.close();$('startPauseBtn').focus();};
  flowForm.append(flowTitle,flowRule,label('breakMinutes',flowMinutes),start,button('notNow',closeBreak));flow.append(flowForm);document.body.append(flow);
  let flowDetails=null;function translateFlow(){if(flowDetails)flowRule.textContent=m('breakRule',{ratio:Math.round(methods.current().breakRatio*100),minutes:flowDetails.minutes});}
  document.addEventListener('pomodoro:flowbreak',e=>{flowDetails=e.detail;flowMinutes.value=e.detail.minutes;translateFlow();refresh();flow.showModal();flowMinutes.focus();});
  flowForm.addEventListener('submit',e=>{e.preventDefault();if(window.PomodoroTimer.setFlowBreak(Number(flowMinutes.value),true))closeBreak();});flow.addEventListener('cancel',e=>{e.preventDefault();closeBreak();});
  const feedback=el('form','method-feedback');feedback.id='sessionFeedback';feedback.hidden=true;const feedbackTitle=keyed('h3','feedbackHeading');
  function score(id,key){const select=el('select');select.id=id;const blank=keyed('option','notRated');blank.value='';select.append(blank);for(let i=1;i<=5;i++){const o=el('option','',String(i));o.value=String(i);select.append(o);}feedback.append(label(key,select));return select;}
  feedback.append(feedbackTitle,keyed('p','ratingScale','analytics-note'));const concentration=score('sessionConcentration','concentration'),fatigue=score('sessionFatigue','fatigue');
  const feedbackSave=keyed('button','saveRatings','task-action');feedbackSave.type='submit';feedback.append(feedbackSave,button('skipRatings',()=>{feedback.hidden=true;}));document.querySelector('.focus-panel').append(feedback);
  let feedbackId=null;
  document.addEventListener('pomodoro:sessionended',e=>{if(!methods.preferences().ratings)return;const session=window.PomodoroAnalyticsStore.getData().sessions.find(s=>s.id===e.detail.id);if(!session||session.type!=='focus'||!session.segments.length)return;feedbackId=session.id;concentration.value=fatigue.value='';feedback.hidden=false;});
  feedback.addEventListener('submit',e=>{e.preventDefault();const values={concentration:concentration.value?Number(concentration.value):null,fatigue:fatigue.value?Number(fatigue.value):null};if(window.PomodoroAnalyticsStore.setRatings(feedbackId,values))feedback.hidden=true;});
  document.addEventListener('pomodoro:recommendationapplied',()=>{if(dialog.open)close();});
  document.addEventListener('pomodoro:methodpreferences',()=>{recommend.checked=methods.preferences().recommendations;if(!methods.preferences().ratings)feedback.hidden=true;});
  document.addEventListener('pomodoro:methodchange',refresh);document.addEventListener('pomodoro:languagechange',()=>{refresh();translateFlow();});refresh();
})();
