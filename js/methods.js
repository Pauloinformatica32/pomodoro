/* Study-method registry, validated local presets and opt-in preferences. */
(() => {
  const KEY='pomodoro.methods.v1';
  const entry=(id,focus,short,long,cycles,evidence,refs,kind='countdown')=>Object.freeze({id,baseId:id,kind,focus,short,long,cycles,breakRatio:.2,evidence,refs});
  const registry=Object.freeze([
    entry('classic',25,5,15,4,'studied',['smits','albulescu']),
    entry('microfocus',12,3,3,1,'studied',['biwer','when','albulescu']),
    entry('structured',24,6,6,1,'studied',['biwer','albulescu']),
    entry('extended',50,10,10,1,'adaptation',['albulescu','when']),
    entry('immersion',90,20,20,1,'adaptation',['albulescu','when']),
    entry('flowtime',25,5,5,1,'flexibleEvidence',['smits','when'],'flowtime'),
    entry('custom',25,5,15,4,'adaptation',['biwer','smits','albulescu','when'])
  ]);
  const references=Object.freeze({
    biwer:{label:'Biwer et al. (2023)',url:'https://doi.org/10.1111/bjep.12593'},
    albulescu:{label:'Albulescu et al. (2022)',url:'https://doi.org/10.1371/journal.pone.0272460'},
    smits:{label:'Smits et al. (2025)',url:'https://doi.org/10.3390/bs15070861'},
    when:{label:'When to Take a Break (2026)',url:'https://doi.org/10.3390/bs16071158'}
  });
  const integer=(v,min,max)=>Number.isInteger(v)&&v>=min&&v<=max;
  function validSnapshot(v) {
    return !!v&&typeof v.id==='string'&&v.id.length>0&&v.id.length<=200&&registry.some(r=>r.id===v.baseId)&&v.kind===(v.baseId==='flowtime'?'flowtime':'countdown')&&
      integer(v.focus,1,120)&&integer(v.short,1,60)&&integer(v.long,1,90)&&integer(v.cycles,1,12)&&Number.isFinite(v.breakRatio)&&v.breakRatio>=.05&&v.breakRatio<=1&&
      (v.name===undefined||typeof v.name==='string'&&v.name.length<=60);
  }
  function snapshot(v){if(!validSnapshot(v))return null;return {id:v.id,baseId:v.baseId,kind:v.kind,focus:v.focus,short:v.short,long:v.long,cycles:v.cycles,breakRatio:v.breakRatio,...(v.name?{name:v.name}:{})};}
  const key=v=>v?JSON.stringify(snapshot(v)):'unknown';
  let warning=false;
  let state={version:1,selected:'classic',overrides:{},presets:[],cycle:null,preferences:{recommendations:false,ratings:false,preferredMinutes:25,preferredKind:'any'}};
  let loaded=false;
  function migrateLegacy(){
    const legacy=JSON.parse(localStorage.getItem('pomodoro.settings.v1')||'null');
    const custom=snapshot({...registry.find(v=>v.id==='custom'),...legacy,id:'custom',baseId:'custom',kind:'countdown',breakRatio:.2});
    if(legacy&&custom&&['focus','short','long','cycles'].some(k=>custom[k]!==registry[0][k])){state.selected='custom';state.overrides.custom=custom;}
  }
  try {
    const raw=JSON.parse(localStorage.getItem(KEY)||'null');
    if(raw?.version===1){loaded=true;
      if(raw.cycle&&typeof raw.cycle.key==='string'&&raw.cycle.key.length<=1000&&Number.isSafeInteger(raw.cycle.count)&&raw.cycle.count>=0)state.cycle={key:raw.cycle.key,count:raw.cycle.count};
      if(Array.isArray(raw.presets))state.presets=raw.presets.filter(v=>validSnapshot(v)&&v.id.startsWith('user-')).filter((v,i,list)=>list.findIndex(x=>x.id===v.id)===i).slice(0,30).map(snapshot);
      for(const method of [...registry,...state.presets])if(validSnapshot(raw.overrides?.[method.id])&&raw.overrides[method.id].id===method.id)state.overrides[method.id]=snapshot(raw.overrides[method.id]);
      if([...registry,...state.presets].some(v=>v.id===raw.selected))state.selected=raw.selected;
      const pref=raw.preferences||{};state.preferences={recommendations:pref.recommendations===true,ratings:pref.ratings===true,preferredMinutes:integer(pref.preferredMinutes,1,120)?pref.preferredMinutes:25,preferredKind:['any','countdown','flowtime'].includes(pref.preferredKind)?pref.preferredKind:'any'};
    }
  }catch{warning=true;}
  if(!loaded)try{migrateLegacy();}catch{warning=true;}
  const list=()=>[...registry,...state.presets].map(v=>({...v}));
  const defaults=id=>({...list().find(v=>v.id===id)});
  const config=id=>snapshot(state.overrides[id]||defaults(id));
  const current=()=>config(state.selected);
  function save(){try{localStorage.setItem(KEY,JSON.stringify(state));warning=false;}catch{warning=true;}}
  function emit(){document.dispatchEvent(new Event('pomodoro:methodchange'));}
  function apply(id,values={}) {
    if(!list().some(v=>v.id===id))return false;
    const next=snapshot({...config(id),...values,id});if(!next)return false;
    if(window.PomodoroTimer?.hasActiveSession()&&!confirm(window.PomodoroI18n.t('methods.confirmSwitch')))return false;
    window.PomodoroTimer?.stopForMethodChange();state.selected=id;state.overrides[id]=next;save();window.PomodoroTimer?.applyMethod(next);emit();return true;
  }
  function savePreset(name,values){
    name=String(name).trim().slice(0,60);if(!name||state.presets.length>=30)return null;
    const id='user-'+(crypto.randomUUID?.()||Date.now().toString(36)+'-'+Math.random().toString(36).slice(2));
    const value=snapshot({...values,id,name});if(!value)return null;
    state.presets.push(value);save();emit();return id;
  }
  function syncSettings(values){const next=snapshot({...current(),focus:values.focus,short:values.short,long:values.long,cycles:values.cycles});if(next){state.overrides[state.selected]=next;save();emit();}}
  function preferences(values){if(values){state.preferences={recommendations:values.recommendations===true,ratings:values.ratings===true,preferredMinutes:integer(values.preferredMinutes,1,120)?values.preferredMinutes:25,preferredKind:['any','countdown','flowtime'].includes(values.preferredKind)?values.preferredKind:'any'};save();document.dispatchEvent(new Event('pomodoro:methodpreferences'));}return {...state.preferences};}
  const cycleProgress=(fallback=0)=>state.cycle?(state.cycle.key===key(current())?state.cycle.count:0):fallback;
  function setCycle(count){if(Number.isSafeInteger(count)&&count>=0){state.cycle={key:key(current()),count};save();}}
  const name=v=>!v?window.PomodoroI18n.t('methods.unknown'):v.name||window.PomodoroI18n.t('methods.'+(v?.baseId||v?.id||'unknown')+'.name');
  const suggestBreak=(seconds,ratio=.2)=>Math.min(120,Math.max(1,Math.round(seconds/60*ratio)));
  window.PomodoroMethods=Object.freeze({registry,references,list,defaults,config,current,apply,savePreset,syncSettings,preferences,snapshot,validSnapshot,key,name,suggestBreak,cycleProgress,setCycle,getWarning:()=>warning});
})();
