(() => {
  const { t } = window.PomodoroI18n;
  const STORAGE_KEY = 'pomodoro.settings.v1';
  const STATE_KEY = 'pomodoro.state.v1';

  const RING_CIRCUMFERENCE = 2 * Math.PI * 135;

  const defaultSettings = {
    focus: 25,
    short: 5,
    long: 15,
    cycles: 4,
    autoStart: false,
    sound: true,
  };


  let settings = {...loadSettings(),...durationConfig(window.PomodoroMethods.current())};
  function durationConfig(v){return {focus:v.focus,short:v.short,long:v.long,cycles:v.cycles};}
  const isCountUp=()=>mode==='focus'&&window.PomodoroMethods.current().kind==='flowtime';
  let session = null;
  let timerGeneration = 0;
  let focusCheckpoint = null;
  let focusTaskId = null;

  const ledger=window.PomodoroAnalyticsStore;
  let analyticsSessionId=null, wallCheckpoint=null;
  function flushFocusTime() {
    const now=Math.round(performance.now());
    if(isRunning&&focusCheckpoint!==null){
      const elapsed=isCountUp()?Math.max(0,now-focusCheckpoint):Math.min(Math.max(0,now-focusCheckpoint),Math.round(secondsLeft*1000));
      if(elapsed>0){
        const selected=window.PomodoroTasks.getTask(focusTaskId);
        const task=selected&&!selected.done?selected:null;
        const start=wallCheckpoint;
        if(mode==='focus')window.PomodoroTasks.addFocusTime(focusTaskId,elapsed);
        analyticsSessionId=ledger.record(analyticsSessionId,mode,task,start,elapsed);
        secondsLeft=isCountUp()?secondsLeft+elapsed/1000:Math.max(0,secondsLeft-elapsed/1000);
        wallCheckpoint+=elapsed;
      }
    }
    focusCheckpoint=now;
  }
  document.addEventListener('pomodoro:taskwillchange',()=>{flushFocusTime();ledger.flush();});
  document.addEventListener('pomodoro:taskchange',()=>{
    focusTaskId=window.PomodoroTasks.activeId();focusCheckpoint=Math.round(performance.now());
  });
  window.addEventListener('pagehide',()=>{pauseTimer();ledger.end('interrupted','pagehide');analyticsSessionId=null;});
  window.addEventListener('beforeunload',()=>{flushFocusTime();ledger.flush();});
  document.addEventListener('visibilitychange',()=>{flushFocusTime();ledger.flush();if(isRunning&&!isCountUp()&&secondsLeft<=0)completeSession();});
  function endHistory(status,reason){const id=analyticsSessionId;ledger.end(status,reason);analyticsSessionId=null;if(id)document.dispatchEvent(new CustomEvent('pomodoro:sessionended',{detail:{id,status,reason}}));}
  window.PomodoroTimer=Object.freeze({checkpoint(){flushFocusTime();ledger.flush();},
    hasActiveSession:()=>!!session&&!session.registered,
    stopForMethodChange(){pauseTimer();endHistory('interrupted','method');session=null;},
    applyMethod(value){settings={...settings,...durationConfig(value)};saveSettings();completedInMethod=0;window.PomodoroMethods.setCycle(0);setMode('focus');renderDots();},
    setFlowBreak(value,start=false){if(window.PomodoroMethods.current().kind!=='flowtime'||mode!=='short'||isRunning)return false;const n=Math.min(120,Math.max(1,Number(value)||1));totalSeconds=secondsLeft=Math.round(n*60);updateDisplay();if(start)startTimer();return true;}
  });

  let mode = 'focus';
  let secondsLeft = settings.focus * 60;
  let totalSeconds = settings.focus * 60;
  let isRunning = false;
  let intervalId = null;
  let completedToday = loadCompletedCount();
  let completedInMethod = window.PomodoroMethods.cycleProgress(completedToday);

  const el = {
    modeButtons: document.querySelectorAll('.mode-btn'),
    timeDisplay: document.getElementById('timeDisplay'),
    sessionLabel: document.getElementById('sessionLabel'),
    sessionStatus: document.getElementById('sessionStatus'),
    ringFg: document.getElementById('ringFg'),
    startPauseBtn: document.getElementById('startPauseBtn'),
    resetBtn: document.getElementById('resetBtn'),
    skipBtn: document.getElementById('skipBtn'),
    pomodoroCount: document.getElementById('pomodoroCount'),
    pomodoroDots: document.getElementById('pomodoroDots'),
    settingsBtn: document.getElementById('settingsBtn'),
    closeSettingsBtn: document.getElementById('closeSettingsBtn'),
    settingsOverlay: document.getElementById('settingsOverlay'),
    saveSettingsBtn: document.getElementById('saveSettingsBtn'),
    focusInput: document.getElementById('focusInput'),
    shortInput: document.getElementById('shortInput'),
    longInput: document.getElementById('longInput'),
    cyclesInput: document.getElementById('cyclesInput'),
    autoStartInput: document.getElementById('autoStartInput'),
    soundInput: document.getElementById('soundInput'),
    taskForm: document.getElementById('taskForm'),
    taskInput: document.getElementById('taskInput'),
    taskList: document.getElementById('taskList'),
  };

  el.ringFg.style.strokeDasharray = String(RING_CIRCUMFERENCE);

  function loadSettings() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return { ...defaultSettings };
      return { ...defaultSettings, ...JSON.parse(raw) };
    } catch {
      return { ...defaultSettings };
    }
  }

  function saveSettings() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(settings)); } catch { /* Keep settings usable in memory. */ }
  }

  function loadCompletedCount() {
    try {
      const raw = localStorage.getItem(STATE_KEY);
      if (!raw) return 0;
      const data = JSON.parse(raw);
      const today = new Date().toDateString();
      if (data.date !== today) return 0;
      return data.count || 0;
    } catch {
      return 0;
    }
  }

  function saveCompletedCount() {
    try { localStorage.setItem(STATE_KEY, JSON.stringify({ date: new Date().toDateString(), count: completedToday })); }
    catch { /* A storage failure must not interrupt session transitions. */ }
  }

  function minutesFor(m) {
    return m==='focus'&&window.PomodoroMethods.current().kind==='flowtime'?0:settings[m]*60;
  }

  function formatTime(totalSecs) {
    const m = Math.floor(Math.ceil(totalSecs) / 60)
      .toString()
      .padStart(2, '0');
    const s = (Math.ceil(totalSecs) % 60)
      .toString()
      .padStart(2, '0');
    return `${m}:${s}`;
  }

  function updateDisplay() {
    const displaySeconds=isCountUp()?Math.floor(secondsLeft):secondsLeft;
    el.timeDisplay.textContent = formatTime(displaySeconds);
    el.sessionLabel.textContent = t(isCountUp()?'methods.elapsed':`session.${mode}`);
    el.timeDisplay.dataset.i18nAriaLabel=isCountUp()?'methods.elapsed':'timer.remaining';
    el.timeDisplay.setAttribute('aria-label',t(el.timeDisplay.dataset.i18nAriaLabel));
    document.getElementById('flowFinish').hidden=!isCountUp();
    document.getElementById('flowFinish').disabled=!session||session.registered||secondsLeft<=0;
    el.modeButtons.forEach(btn=>{if(btn.dataset.mode==='long')btn.hidden=window.PomodoroMethods.current().kind==='flowtime';});
    const progress = isCountUp()?1:totalSeconds===0?0:secondsLeft/totalSeconds;
    el.ringFg.style.strokeDashoffset = String(RING_CIRCUMFERENCE * (1 - progress));
    document.title = `${formatTime(displaySeconds)} · ${t(`session.${mode}`)}`;
  }

  function setMode(newMode, { resetTimer = true } = {}) {
    if (resetTimer) { pauseTimer(); endHistory('interrupted','mode'); }
    mode = newMode;
    document.documentElement.dataset.sessionMode = mode;
    el.modeButtons.forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.mode === mode);
      btn.setAttribute('aria-pressed', String(btn.dataset.mode === mode));
    });
    document.querySelector('.modes').style.setProperty('--mode-index',String([...el.modeButtons].filter(btn=>!btn.hidden).findIndex(btn=>btn.dataset.mode===mode)));
    if (resetTimer) {
      pauseTimer();
      session = null;
      totalSeconds = minutesFor(mode);
      secondsLeft = totalSeconds;
      el.sessionStatus.textContent = t('status.ready');
      updateDisplay();
    }
  }

  function renderDots() {
    el.pomodoroCount.textContent = completedToday;
    el.pomodoroDots.innerHTML = '';
    const cycles = settings.cycles;
    const filledInCycle = completedInMethod % cycles === 0 && completedInMethod > 0 ? cycles : completedInMethod % cycles;
    for (let i = 0; i < cycles; i++) {
      const dot = document.createElement('div');
      dot.className = 'dot' + (i < filledInCycle ? ' filled' : '');
      el.pomodoroDots.appendChild(dot);
    }
  }

  function playChime() {
    if (!settings.sound) return;
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const now = ctx.currentTime;
      [880, 1108.73].forEach((freq, i) => {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.value = freq;
        gain.gain.setValueAtTime(0, now + i * 0.18);
        gain.gain.linearRampToValueAtTime(0.25, now + i * 0.18 + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.001, now + i * 0.18 + 0.35);
        osc.connect(gain).connect(ctx.destination);
        osc.start(now + i * 0.18);
        osc.stop(now + i * 0.18 + 0.4);
      });
      setTimeout(() => ctx.close(), 1200);
    } catch {
      /* audio not available */
    }
  }

  function notify() {
    playChime();
    if ('Notification' in window && Notification.permission === 'granted') {
      new Notification(t(`notification.${mode}`), {
        body: t(mode === 'focus' ? 'notification.break' : 'notification.work'),
      });
    }
  }

  function tick(generation) {
    if (!isRunning || generation !== timerGeneration) return;
    flushFocusTime();
    if (!isCountUp() && secondsLeft <= 0) {
      completeSession();
      return;
    }
    updateDisplay();
  }

  function completeSession({manual=false}={}) {
    if (!session || session.registered || (!isRunning&&!(manual&&isCountUp()&&secondsLeft>0))) return;
    if(isCountUp()&&!manual||manual&&!isCountUp())return;
    const flow=isCountUp();
    flushFocusTime();
    session.registered = true;
    if (mode === 'focus'&&!flow) window.PomodoroTasks.credit(session.taskId);
    pauseTimer();
    const focusedSeconds=secondsLeft;
    endHistory('completed',flow?'manual':'elapsed');
    notify();

    if(flow){
      const suggestion=window.PomodoroMethods.suggestBreak(focusedSeconds,window.PomodoroMethods.current().breakRatio);
      setMode('short');totalSeconds=secondsLeft=suggestion*60;updateDisplay();
      document.dispatchEvent(new CustomEvent('pomodoro:flowbreak',{detail:{minutes:suggestion,focusSeconds:focusedSeconds}}));
      return;
    }
    if (mode === 'focus') {
      completedInMethod += 1;
      window.PomodoroMethods.setCycle(completedInMethod);
      completedToday += 1;
      saveCompletedCount();
      renderDots();
      const nextMode = completedInMethod % settings.cycles === 0 ? 'long' : 'short';
      setMode(nextMode);
    } else {
      setMode('focus');
    }

    if (settings.autoStart) {
      startTimer();
    }
  }

  function startTimer() {
    if (isRunning) return;
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission();
    }
    if (!session) session = { taskId: mode === 'focus' ? window.PomodoroTasks.activeId() : null, registered: false };
    focusTaskId = window.PomodoroTasks.activeId();
    focusCheckpoint = Math.round(performance.now());
    wallCheckpoint = Date.now();
    analyticsSessionId=ledger.resume()||ledger.begin(mode,window.PomodoroTasks.getTask(focusTaskId),wallCheckpoint);
    isRunning = true;
    document.documentElement.dataset.running = 'true';
    el.sessionStatus.textContent = t('status.running');
    el.startPauseBtn.textContent = t('timer.pause');
    const generation = ++timerGeneration;
    intervalId = setInterval(() => tick(generation), 1000);
  }

  function pauseTimer() {
    flushFocusTime();
    focusCheckpoint = null;
    ledger.pause();
    ledger.flush();
    timerGeneration++;
    isRunning = false;
    document.documentElement.dataset.running = 'false';
    el.sessionStatus.textContent = t((isCountUp()?secondsLeft>0:secondsLeft<totalSeconds&&secondsLeft>0)?'status.paused':'status.ready');
    el.startPauseBtn.textContent = t('timer.start');
    if (intervalId) {
      clearInterval(intervalId);
      intervalId = null;
    }
    updateDisplay();
  }

  function toggleTimer() {
    if (isRunning) pauseTimer();
    else startTimer();
  }

  function resetTimer() {
    pauseTimer();
    endHistory('interrupted','reset');
    session = null;
    totalSeconds = minutesFor(mode);
    secondsLeft = totalSeconds;
    el.sessionStatus.textContent = t('status.ready');
    updateDisplay();
  }

  function skipSession() {
    pauseTimer();
    endHistory('interrupted','skip');
    if(window.PomodoroMethods.current().kind==='flowtime'){setMode(mode==='focus'?'short':'focus');return;}
    if (mode === 'focus') {
      const nextMode = (completedInMethod + 1) % settings.cycles === 0 ? 'long' : 'short';
      setMode(nextMode);
    } else {
      setMode('focus');
    }
  }

  el.modeButtons.forEach((btn) => {
    btn.addEventListener('click', () => setMode(btn.dataset.mode));
  });

  document.getElementById('flowFinish').addEventListener('click',()=>completeSession({manual:true}));
  el.startPauseBtn.addEventListener('click', toggleTimer);
  el.resetBtn.addEventListener('click', resetTimer);
  el.skipBtn.addEventListener('click', skipSession);

  function openSettings() {
    el.focusInput.value = settings.focus;
    el.shortInput.value = settings.short;
    el.longInput.value = settings.long;
    el.cyclesInput.value = settings.cycles;
    el.autoStartInput.checked = settings.autoStart;
    el.soundInput.checked = settings.sound;
    el.settingsOverlay.classList.remove('hidden');
    document.querySelector('.app').inert = true;
    document.body.style.overflow = 'hidden';
    el.closeSettingsBtn.focus();
  }

  function closeSettings() {
    el.settingsOverlay.classList.add('hidden');
    document.querySelector('.app').inert = false;
    document.body.style.overflow = '';
    el.settingsBtn.focus();
  }

  // Keep keyboard navigation inside the open settings dialog.
  el.settingsOverlay.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeSettings();
    if (e.key !== 'Tab') return;
    const controls = [...el.settingsOverlay.querySelectorAll('button, input, summary')]
      .filter((control) => control.getClientRects().length > 0);
    const first = controls[0];
    const last = controls[controls.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  });

  el.settingsBtn.addEventListener('click', openSettings);
  el.closeSettingsBtn.addEventListener('click', closeSettings);
  el.settingsOverlay.addEventListener('click', (e) => {
    if (e.target === el.settingsOverlay) closeSettings();
  });

  el.saveSettingsBtn.addEventListener('click', () => {
    const clamp = (v, min, max) => Math.min(max, Math.max(min, v));
    settings.focus = clamp(parseInt(el.focusInput.value, 10) || defaultSettings.focus, 1, 120);
    settings.short = clamp(parseInt(el.shortInput.value, 10) || defaultSettings.short, 1, 60);
    settings.long = clamp(parseInt(el.longInput.value, 10) || defaultSettings.long, 1, 90);
    settings.cycles = clamp(parseInt(el.cyclesInput.value, 10) || defaultSettings.cycles, 1, 12);
    settings.autoStart = el.autoStartInput.checked;
    settings.sound = el.soundInput.checked;
    saveSettings();
    renderDots();
    resetTimer();
    window.PomodoroMethods.syncSettings(settings);
    window.PomodoroMethods.setCycle(completedInMethod);
    closeSettings();
  });

  // Refresh only labels: keep time, running state, task DOM, and unsaved inputs.
  function translateDynamicText() {
    updateDisplay();
    el.startPauseBtn.textContent = t(isRunning ? 'timer.pause' : 'timer.start');
    const status = isRunning ? 'status.running'
      : ((isCountUp()?secondsLeft>0:secondsLeft<totalSeconds&&secondsLeft>0)?'status.paused':'status.ready');
    el.sessionStatus.textContent = t(status);

  }

  document.addEventListener('pomodoro:languagechange', translateDynamicText);

  setMode('focus', { resetTimer: false });
  totalSeconds = minutesFor(mode);
  secondsLeft = totalSeconds;
  updateDisplay();
  renderDots();
  translateDynamicText();
})();
