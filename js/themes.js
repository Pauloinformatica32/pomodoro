/* Central registry; synchronous bootstrap before CSS. v1 string preferences stay compatible. */
(() => {
  const STORAGE_KEY = 'pomodoro.theme.v1';
  const palettes = [
    ['dark','#0b101b','#111927','#263247','#67e8f9'],
    ['light','#f0f4f9','#ffffff','#d5deea','#08778b'],
    ['midnight','#0e131d','#131b29','#293448','#b9a0fa'],
    ['graphite','#141414','#202020','#383838','#bcbcbc'],
    ['lavender','#1c1825','#292334','#42364f','#b9a0d9'],
    ['sage','#18221e','#23302a','#384b40','#a3bea5'],
    ['coffee','#211b18','#302722','#493a31','#c7a587'],
    ['ocean','#111e28','#192c39','#304754','#87b8cd'],
    ['ivory','#f2efe8','#fcfaf5','#ddd5c8','#93775c'],
    ['rosewood','#251c23','#34272f','#503b47','#c99cae'],
    ['lofi-midnight','#101126','#191b34','#494365','#c8b6f1'],
    ['forest-retreat','#203323','#40583a','#78945e','#b8df95'],
    ['kawaii-cafe','#fff1e6','#f4d2cf','#d9a3b3','#d9a3b3'],
    ['warriors-refuge','#080d12','#172326','#a17b4b','#e99545'],
    ['lunar-dreams','#080c18','#18243e','#54cdeb','#54cdeb'],
    ['cosmic-serenity','#080b14','#1b2138','#92849e','#c4a18c'],
    ['underwater-sanctuary','#041a2b','#0d2c43','#3f9aaa','#50e5e6'],
    ['quiet-library','#151210','#38291f','#73533b','#c7a16a'],
  ];
  // Appearance capabilities belong to definitions, never to functional modules.
  const appearances = {
    'cosmic-serenity': {kind:'immersive',environment:true,decorativeHUD:true,
      environmentKey:'pomodoro.environment.cosmic-serenity.v1',
      environmentDefaults:Object.freeze({panelOpacity:46,dim:0,blur:14,intensity:'low',decorativeHUD:true}),
      contrastTarget:'#e4dfeb',timerContrastBackground:'#34404f',
      timerColors:Object.freeze({focus:'#7aa5b3',short:'#c4a18c',long:'#aa91b3'})},
    'quiet-library': {kind:'immersive',environment:true,decorativeHUD:true,
      environmentKey:'pomodoro.environment.quiet-library.v1',
      environmentDefaults:Object.freeze({panelOpacity:50,dim:0,blur:14,intensity:'low',decorativeHUD:true}),
      contrastTarget:'#e8ddc8',timerContrastBackground:'#38291f',
      timerColors:Object.freeze({focus:'#c7a16a',short:'#a8b69a',long:'#b99c83'})},
    'underwater-sanctuary': {kind:'immersive',environment:true,decorativeHUD:true,
      environmentKey:'pomodoro.environment.underwater-sanctuary.v1',
      environmentDefaults:Object.freeze({panelOpacity:52,dim:10,blur:14,intensity:'low',decorativeHUD:true}),
      contrastTarget:'#e9ffff',timerContrastBackground:'#0b3a55',
      timerColors:Object.freeze({focus:'#50e5e6',short:'#80ddc6',long:'#8bbdff'})},
    'lunar-dreams': {kind:'immersive',environment:true,decorativeHUD:true,
      environmentKey:'pomodoro.environment.lunar-dreams.v1',
      environmentDefaults:Object.freeze({panelOpacity:50,dim:2,blur:14,intensity:'low',decorativeHUD:true}),
      contrastTarget:'#dfe7f7',timerContrastBackground:'#304459',
      timerColors:Object.freeze({focus:'#54cdeb',short:'#9edbdc',long:'#d65bad'})},
    light: {contrastTarget:'#302a24'},
    ivory: {contrastTarget:'#302a24'},
    'lofi-midnight': {kind:'immersive',environment:true,timerContrastBackground:'#6a557e',
      timerColors:Object.freeze({focus:'#c8b6f1',short:'#afcfca',long:'#c5bce7'})},
    'forest-retreat': {kind:'immersive',environment:true,decorativeHUD:true,
      environmentKey:'pomodoro.environment.forest-retreat.v1',
      environmentDefaults:Object.freeze({decorativeHUD:true}),
      contrastTarget:'#edf1d9',timerContrastBackground:'#536345',
      timerColors:Object.freeze({focus:'#b8df95',short:'#b7dac2',long:'#dfd29b'})},
    'kawaii-cafe': {kind:'immersive',environment:true,decorativeHUD:true,
      environmentKey:'pomodoro.environment.kawaii-cafe.v1',
      environmentDefaults:Object.freeze({panelOpacity:60,dim:8,blur:16,intensity:'low',decorativeHUD:true}),
      contrastTarget:'#38232b',timerContrastBackground:'#c6aaa5',
      timerColors:Object.freeze({focus:'#d9a3b3',short:'#b5c6b4',long:'#c7b2db'})},
    'warriors-refuge': {kind:'immersive',environment:true,decorativeHUD:true,
      environmentKey:'pomodoro.environment.warriors-refuge.v1',
      environmentDefaults:Object.freeze({panelOpacity:50,dim:3,blur:14,intensity:'low',decorativeHUD:true}),
      contrastTarget:'#f9e6c6',timerContrastBackground:'#665342',
      timerColors:Object.freeze({focus:'#e99545',short:'#a9b68c',long:'#c3ac83'})},
  };
  const themes = Object.freeze(palettes.map(([id,background,panel,border,accent]) =>
    Object.freeze({id,kind:'minimalist',environment:false,contrastTarget:'#eeeaf0',...appearances[id],nameKey:`appearance.${id}`,descriptionKey:`appearance.${id}Description`,
      palette:Object.freeze({background,panel,border,accent})})));
  const activeTheme = () => themes.find(theme => theme.id === currentTheme);
  const valid = id => themes.some(theme => theme.id === id);
  const system = window.matchMedia?.('(prefers-color-scheme: light)');
  const systemTheme = () => system?.matches ? 'light' : 'dark';
  let followsSystem = true, currentTheme = systemTheme(), controlsReady = false, storageFailed = false;
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (valid(saved)) {currentTheme = saved; followsSystem = false;}
  } catch { /* Storage is optional. */ }
  const TIMER_KEY = 'pomodoro.timerAppearance.v1';
  const ENVIRONMENT_KEY = 'pomodoro.environment.v1';
  const AMBIENT_KEY = 'pomodoro.ambientIntensity.v1';
  const ambientLevels = ['off','light','normal','immersive'];
  let ambientIntensity = 'normal';
  try { const saved=localStorage.getItem(AMBIENT_KEY); if (ambientLevels.includes(saved)) ambientIntensity=saved; } catch { /* Storage is optional. */ }
  const environmentDefaults = Object.freeze({panelOpacity:55,dim:18,blur:16,intensity:'low'});
  const environmentKey = () => activeTheme().environmentKey || ENVIRONMENT_KEY;
  const currentEnvironmentDefaults = () => ({...environmentDefaults,...activeTheme().environmentDefaults});
  let environmentStorageFailed = false;
  function sanitizeEnvironment(value) {
    const result = currentEnvironmentDefaults();
    if (!value || typeof value !== 'object' || Array.isArray(value)) return result;
    for (const [key,min,max] of [['panelOpacity',40,100],['dim',0,80],['blur',0,30]]) {
      if (typeof value[key] === 'number' && Number.isFinite(value[key])) result[key]=Math.round(Math.min(max,Math.max(min,value[key])));
    }
    if (['off','low','full'].includes(value.intensity)) result.intensity=value.intensity;
    if (activeTheme().decorativeHUD && typeof value.decorativeHUD==='boolean') result.decorativeHUD=value.decorativeHUD;
    return result;
  }
  function readEnvironment() {
    try {return sanitizeEnvironment(JSON.parse(localStorage.getItem(environmentKey())));}
    catch {return currentEnvironmentDefaults();}
  }
  let environmentSettings = readEnvironment();
  function applyEnvironment() {
    const root=document.documentElement;
    root.style.setProperty('--environment-panel-opacity',environmentSettings.panelOpacity+'%');
    root.style.setProperty('--environment-panel-alpha',environmentSettings.panelOpacity/100);
    root.style.setProperty('--environment-blur',environmentSettings.blur+'px');
    root.style.setProperty('--environment-dim',environmentSettings.dim/100);
    root.dataset.environmentIntensity={off:'off',light:'low',normal:'normal',immersive:'full'}[ambientIntensity];
    root.dataset.ambientIntensity=ambientIntensity;
    root.dataset.decorativeHud=String(environmentSettings.decorativeHUD!==false);
    root.dataset.environmentPaused=String(document.hidden);
    if (!controlsReady) return;
    document.getElementById('environmentControls').hidden=!activeTheme().environment;
    document.getElementById('environmentDecorativeRow').hidden=!activeTheme().decorativeHUD;
    document.getElementById('environmentDecorativeHUD').checked=environmentSettings.decorativeHUD!==false;
    for (const [key,id] of [['panelOpacity','environmentOpacity'],['dim','environmentDim'],['blur','environmentBlur']]) {
      document.getElementById(id).value=environmentSettings[key];
      document.getElementById(id+'Value').textContent=environmentSettings[key]+(key==='blur'?'px':'%');
    }
    document.querySelectorAll('[name="ambient-intensity"]').forEach(input=>{input.checked=input.value===ambientIntensity;});
    document.getElementById('environmentError').hidden=!environmentStorageFailed;
  }
  function setEnvironment(patch) {
    if (!patch || typeof patch!=='object' || Array.isArray(patch)) return false;
    environmentSettings=sanitizeEnvironment({...environmentSettings,...patch});
    try {localStorage.setItem(environmentKey(),JSON.stringify(environmentSettings));environmentStorageFailed=false;}
    catch {environmentStorageFailed=true;}
    applyEnvironment();return true;
  }
  function setAmbientIntensity(value) {
    if (!ambientLevels.includes(value)) return false;
    ambientIntensity=value;
    try {localStorage.setItem(AMBIENT_KEY,value);} catch { /* Animation preference still applies this session. */ }
    applyEnvironment();return true;
  }
  document.addEventListener('visibilitychange',applyEnvironment);
  const timerDefaults = Object.freeze({mode:'theme',single:'#b9a0d9',focus:'#87cbd6',short:'#a3c9b1',long:'#b9a0d9',glow:24});
  const timerModes = ['theme','single','individual'];
  const colorKeys = ['single','focus','short','long'];
  const softColors = [['cyan','#87cbd6'],['blue','#91b5d6'],['lavender','#b9a0d9'],['pink','#d3a3b9'],['sage','#a3bea5'],['mint','#a3c9b1'],['peach','#ddb59a'],['beige','#c9b99c'],['white','#f4f2ed'],['gray','#bcbcbc']];
  let timerStorageFailed = false;
  let previewMode = 'focus';
  function hex(value) {
    if (typeof value !== 'string') return null;
    const valueTrimmed = value.trim();
    if (/^#[0-9a-f]{6}$/i.test(valueTrimmed)) return valueTrimmed.toLowerCase();
    if (/^#[0-9a-f]{3}$/i.test(valueTrimmed)) return '#'+[...valueTrimmed.slice(1)].map(c=>c+c).join('').toLowerCase();
    return null;
  }
  function sanitizeTimer(value) {
    const result = {...timerDefaults};
    if (!value || typeof value !== 'object' || Array.isArray(value)) return result;
    if (timerModes.includes(value.mode)) result.mode = value.mode;
    for (const key of colorKeys) result[key] = hex(value[key]) || result[key];
    if (typeof value.glow === 'number' && Number.isFinite(value.glow)) result.glow = Math.round(Math.min(100,Math.max(0,value.glow)));
    return result;
  }
  let timerSettings = {...timerDefaults};
  try {timerSettings = sanitizeTimer(JSON.parse(localStorage.getItem(TIMER_KEY)));} catch { /* Malformed or inaccessible settings use safe defaults. */ }
  const rgb = color => [1,3,5].map(i=>parseInt(color.slice(i,i+2),16));
  const luminance = values => values.map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;}).reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
  const contrast = (a,b) => {const x=luminance(rgb(a)),y=luminance(rgb(b));return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);};
  function readable(color) {
    // Readable labels use a lighter contrast bound for the luminous glass;
    // ring/button fills always retain the user's independent original colors.
    const theme = activeTheme();
    const background = theme.timerContrastBackground || theme.palette.panel;
    const target = theme.contrastTarget;
    let result = color;
    for (let step=0;step<=20 && contrast(result,background)<4.5;step++) {
      const amount=step/20;
      result = '#'+rgb(color).map((v,i)=>Math.round(v*(1-amount)+rgb(target)[i]*amount).toString(16).padStart(2,'0')).join('');
    }
    return result;
  }
  function applyTimer() {
    const root = document.documentElement;
    for (const mode of ['focus','short','long']) {
      for (const prefix of ['--timer-','--timer-readable-','--timer-ink-']) root.style.removeProperty(prefix+mode);
      if (timerSettings.mode !== 'theme') {
        const color = timerSettings[timerSettings.mode === 'single' ? 'single' : mode];
        root.style.setProperty('--timer-'+mode,color);
        root.style.setProperty('--timer-readable-'+mode,readable(color));
        root.style.setProperty('--timer-ink-'+mode,contrast(color,'#000000') >= contrast(color,'#ffffff') ? '#000000' : '#ffffff');
      } else if (activeTheme().timerColors) {
        root.style.setProperty('--timer-readable-'+mode,readable(activeTheme().timerColors[mode]));
      }
    }
    root.style.setProperty('--timer-glow',timerSettings.glow+'%');
    updateTimerControls();
  }
  function setTimer(patch) {
    if (!patch || typeof patch !== 'object' || Array.isArray(patch)) return false;
    if ('mode' in patch && !timerModes.includes(patch.mode)) return false;
    if ('glow' in patch && (typeof patch.glow !== 'number' || !Number.isFinite(patch.glow))) return false;
    for (const key of colorKeys) if (key in patch && !hex(patch[key])) return false;
    timerSettings = sanitizeTimer({...timerSettings,...patch});
    try {localStorage.setItem(TIMER_KEY,JSON.stringify(timerSettings)); timerStorageFailed=false;}
    catch {timerStorageFailed=true;}
    applyTimer(); return true;
  }
  function updateTimerControls() {
    if (!controlsReady) return;
    const {t} = window.PomodoroI18n;
    document.querySelectorAll('[name="timer-color-mode"]').forEach(input=>{input.checked=input.value===timerSettings.mode;});
    for (const key of colorKeys) {
      const editor=document.getElementById('timerEditor-'+key);
      editor.hidden = timerSettings.mode === 'theme' || (timerSettings.mode === 'single' ? key!=='single' : key==='single');
      const input=document.getElementById('timerHex-'+key);
      if (document.activeElement !== input) {
        input.value=timerSettings[key]; input.removeAttribute('aria-invalid');
        document.getElementById('timerValidation-'+key).hidden=true;
      }
      document.getElementById('timerPicker-'+key).value=timerSettings[key];
      editor.querySelectorAll('[data-color]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.color===timerSettings[key])));
    }
    document.getElementById('timerGlow').value=timerSettings.glow;
    document.getElementById('timerGlowValue').textContent=timerSettings.glow+'%';
    document.getElementById('timerColorError').hidden=!timerStorageFailed;
    const preview=document.getElementById('timerColorPreview');
    preview.style.setProperty('--preview-timer-accent',`var(--timer-${previewMode})`);
    preview.style.setProperty('--preview-timer-readable',`var(--timer-readable-${previewMode})`);
    document.getElementById('timerPreviewLabel').textContent=t('session.'+previewMode);
    document.getElementById('timerPreviewDigits').textContent={focus:'25:00',short:'05:00',long:'15:00'}[previewMode];
    document.querySelectorAll('[data-preview-mode]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.previewMode===previewMode)));
  }
  function updateControls() {
    if (!controlsReady) return;
    const {t} = window.PomodoroI18n;
    document.querySelectorAll('#themeOptions input, #appearanceOptions input').forEach(radio => {
      radio.checked = radio.value === currentTheme;
      radio.closest('label').classList.toggle('is-selected',radio.checked);
    });
    document.querySelectorAll('.appearance-error:not(#timerColorError):not(#environmentError)').forEach(node => {node.hidden = !storageFailed;});
    document.getElementById('appearanceCurrent').textContent = t(`appearance.${currentTheme}`);
    const button = document.getElementById('themeBtn');
    button.title = t('appearance.open'); button.setAttribute('aria-label',t('appearance.open'));
  }
  function applyTheme(id,persist = true) {
    if (!valid(id)) return false;
    const environmentChanged = environmentKey() !== (themes.find(theme=>theme.id===id).environmentKey || ENVIRONMENT_KEY);
    currentTheme = id;
    if (environmentChanged) {environmentSettings=readEnvironment();environmentStorageFailed=false;}
    document.documentElement.dataset.theme = id;
    document.documentElement.dataset.themeKind = activeTheme().kind;
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content',themes.find(theme => theme.id === id).palette.background);
    if (persist) {
      followsSystem = false;
      try {localStorage.setItem(STORAGE_KEY,id); storageFailed = false;}
      catch {storageFailed = true;}
    }
    applyTimer(); updateControls(); applyEnvironment(); return true;
  }
  function reset() {
    followsSystem = true;
    try {localStorage.removeItem(STORAGE_KEY); storageFailed = false;}
    catch {storageFailed = true;}
    applyTheme(systemTheme(),false);
  }
  applyTheme(currentTheme,false);
  system?.addEventListener('change',() => {if (followsSystem) applyTheme(systemTheme(),false);});
  window.addEventListener('storage',event => {
    if(event.key===AMBIENT_KEY || event.key===null) {
      ambientIntensity=ambientLevels.includes(event.newValue)?event.newValue:'normal';
      applyEnvironment();
      if(event.key!==null)return;
    }
    if(event.key===environmentKey() || event.key===null) {
      try {environmentSettings=sanitizeEnvironment(JSON.parse(event.key===null?null:event.newValue));} catch {environmentSettings=currentEnvironmentDefaults();}
      applyEnvironment();
      if(event.key!==null)return;
    }
    if(event.key===TIMER_KEY || event.key===null) {
      try {timerSettings=sanitizeTimer(JSON.parse(event.key===null?null:event.newValue));} catch {timerSettings={...timerDefaults};}
      applyTimer();
      if(event.key!==null)return;
    }
    if (event.key !== STORAGE_KEY && event.key !== null) return;
    followsSystem = !valid(event.newValue);
    applyTheme(followsSystem ? systemTheme() : event.newValue,false);
  });
  window.PomodoroThemes = Object.freeze({themes,getTheme:() => currentTheme,setTheme:id => applyTheme(id),reset,
    getEnvironmentSettings:()=>({...environmentSettings,intensity:ambientIntensity}),setEnvironmentSettings:setEnvironment,
    getAmbientIntensity:()=>ambientIntensity,setAmbientIntensity,
    resetEnvironment:()=>setEnvironment(currentEnvironmentDefaults()),
    getTimerSettings:()=>({...timerSettings}),setTimerSettings:setTimer,resetTimer:()=>setTimer({mode:"theme",glow:24}),
    toggle:() => applyTheme(themes[(themes.findIndex(theme => theme.id === currentTheme)+1)%themes.length].id)});
  document.addEventListener('DOMContentLoaded',() => {
    // Optional procedural decorations share the existing CSS pause/motion lifecycle.
    // Random periods and phases avoid synchronized, scene-wide pulses; no timer runs.
    document.querySelectorAll('[data-environment-cycle]').forEach(node => {
      const [min,max]=node.dataset.environmentCycle.split(' ').map(Number);
      if (!Number.isFinite(min) || !Number.isFinite(max) || min<60 || max<min) return;
      const period=min+Math.random()*(max-min);
      node.style.setProperty('--environment-cycle-duration',period+'s');
      node.style.setProperty('--environment-cycle-delay',(-Math.random()*period)+'s');
    });
    const dialog = document.getElementById('appearanceDialog');
    const translated = (tag,key,className) => {
      const node = document.createElement(tag); node.dataset.i18n = key;
      node.textContent = window.PomodoroI18n.t(key); if (className) node.className = className; return node;
    };
    for (const [containerId,previews] of [['themeOptions',false],['appearanceOptions',true]]) {
      const container = document.getElementById(containerId);
      themes.forEach(theme => {
        const label = document.createElement('label'); label.className = previews ? 'appearance-card' : 'theme-option';
        label.dataset.themeKind=theme.kind;
        label.dataset.themeId=theme.id;
        const radio = document.createElement('input'); radio.type = 'radio'; radio.name = containerId; radio.value = theme.id;
        const name = translated('span',theme.nameKey,'theme-name'); name.id = `${containerId}-${theme.id}`;
        radio.setAttribute('aria-labelledby',name.id);
        radio.addEventListener('change',() => {if (radio.checked) applyTheme(theme.id);});
        label.append(radio,name);
        if (previews) {
          const preview = document.createElement('div'); preview.className = 'theme-preview'; preview.setAttribute('aria-hidden','true');
          for (const [key,value] of Object.entries(theme.palette)) preview.style.setProperty(`--preview-${key}`,value);
          // Fixed decorative markup mirrors the existing timer and task panels.
          preview.innerHTML = '<div class="preview-header"><i></i><i></i></div><div class="preview-workspace"><div class="preview-timer"><span>25:00</span><i></i></div><div class="preview-tasks"><i></i><i></i><i></i></div></div>';
          const description = translated('span',theme.descriptionKey,'theme-description'); description.id = `${name.id}-description`;
          radio.setAttribute('aria-describedby',description.id);
          label.append(preview,description,translated('span','appearance.selected','theme-selected'));
        }
        container.append(label);
      });
    }
    const editors=document.getElementById('timerColorEditors');
    for (const key of colorKeys) {
      const fieldset=document.createElement('fieldset'); fieldset.id='timerEditor-'+key; fieldset.className='timer-color-editor';
      fieldset.append(translated('legend',key==='single'?'timerAppearance.singleColor':'mode.'+key));
      const fields=document.createElement('div'); fields.className='timer-color-fields';
      const pickerLabel=document.createElement('label'); pickerLabel.append(translated('span','timerAppearance.picker'));
      const picker=document.createElement('input'); picker.type='color'; picker.id='timerPicker-'+key;
      picker.addEventListener('input',()=>setTimer({[key]:picker.value})); pickerLabel.append(picker);
      const hexLabel=document.createElement('label'); hexLabel.append(translated('span','timerAppearance.hex'));
      const input=document.createElement('input'); input.type='text'; input.id='timerHex-'+key; input.maxLength=7; input.spellcheck=false; input.autocomplete='off';
      input.setAttribute('aria-describedby','timerValidation-'+key); hexLabel.append(input);
      const validation=translated('span','timerAppearance.invalid','timer-color-validation'); validation.id='timerValidation-'+key; validation.hidden=true; validation.setAttribute('aria-live','polite');
      input.addEventListener('input',()=>{
        const color=hex(input.value); validation.hidden=!!color; input.setAttribute('aria-invalid',String(!color));
        if(color) setTimer({[key]:color});
      });
      input.addEventListener('blur',()=>{if(hex(input.value))input.value=timerSettings[key];});
      fields.append(pickerLabel,hexLabel,validation); fieldset.append(fields);
      const swatches=document.createElement('div'); swatches.className='timer-swatches';
      for(const [name,color] of softColors) {
        const button=document.createElement('button'); button.type='button'; button.className='timer-swatch'; button.dataset.color=color;
        button.style.setProperty('--swatch',color); button.dataset.i18nAriaLabel='timerAppearance.'+name; button.dataset.i18nTitle='timerAppearance.'+name;
        button.setAttribute('aria-label',window.PomodoroI18n.t('timerAppearance.'+name)); button.title=window.PomodoroI18n.t('timerAppearance.'+name);
        button.addEventListener('click',()=>setTimer({[key]:color})); swatches.append(button);
      }
      fieldset.append(swatches); editors.append(fieldset);
    }
    document.querySelectorAll('[name="timer-color-mode"]').forEach(input=>input.addEventListener('change',()=>{if(input.checked)setTimer({mode:input.value});}));
    document.getElementById('timerGlow').addEventListener('input',event=>setTimer({glow:Number(event.target.value)}));
    document.getElementById('environmentOpacity').addEventListener('input',event=>setEnvironment({panelOpacity:Number(event.target.value)}));
    document.getElementById('environmentDim').addEventListener('input',event=>setEnvironment({dim:Number(event.target.value)}));
    document.getElementById('environmentBlur').addEventListener('input',event=>setEnvironment({blur:Number(event.target.value)}));
    document.getElementById('environmentReset').addEventListener('click',()=>setEnvironment(currentEnvironmentDefaults()));
    document.getElementById('environmentDecorativeHUD').addEventListener('change',event=>setEnvironment({decorativeHUD:event.target.checked}));
    document.querySelectorAll('[name="ambient-intensity"]').forEach(input=>input.addEventListener('change',()=>{if(input.checked)setAmbientIntensity(input.value);}));
    document.getElementById('timerColorsReset').addEventListener('click',()=>setTimer({mode:'theme',glow:24}));
    document.querySelectorAll('[data-preview-mode]').forEach(button=>button.addEventListener('click',()=>{previewMode=button.dataset.previewMode;updateTimerControls();}));
    let opener;
    function open() {opener = document.activeElement; dialog.showModal(); dialog.querySelector('#appearanceOptions input:checked').focus();}
    document.getElementById('themeBtn').addEventListener('click',open);
    document.getElementById('appearanceOpen').addEventListener('click',open);
    document.getElementById('appearanceClose').addEventListener('click',() => dialog.close());
    document.getElementById('appearanceReset').addEventListener('click',reset);
    dialog.addEventListener('close',() => opener?.focus());
    dialog.addEventListener('click',event => {
      const r = dialog.getBoundingClientRect();
      if (event.target === dialog && (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom)) dialog.close();
    });
    // Native radio groups supply arrows/Space. Home/End jump to either end.
    dialog.addEventListener('keydown',event => {
      if (event.key === 'Tab') {
        const controls = [...dialog.querySelectorAll('button, input:not([type=radio]), input[type=radio]:checked')].filter(node=>node.getClientRects().length && !node.disabled);
        const first = controls[0], last = controls.at(-1);
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault(); last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault(); first.focus();
        }
      }
      if (!event.target.matches('#appearanceOptions input[type="radio"]') || !['Home','End'].includes(event.key)) return;
      event.preventDefault(); const radios = [...dialog.querySelectorAll('#appearanceOptions input')];
      const radio = event.key === 'Home' ? radios[0] : radios.at(-1); radio.focus(); radio.click();
    });
    controlsReady = true; updateControls(); updateTimerControls(); applyEnvironment();
  });
  document.addEventListener('pomodoro:languagechange',()=>{updateControls();updateTimerControls();});
})();
