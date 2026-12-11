/* Personalização: wallpaper próprio (imagem, GIF ou vídeo) e player de
   música com playlist. Arquivos do usuário ficam no IndexedDB deste
   navegador (nada é enviado para servidor nenhum); ajustes leves ficam no
   localStorage. Sem IndexedDB, tudo continua funcionando só na sessão. */
(() => {
  const t = (key, values) => window.PomodoroI18n?.t(key, values) ?? key;
  const $ = (id) => document.getElementById(id);
  const root = document.documentElement;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  /* ---------- IndexedDB mínimo (promises) ---------- */
  const DB_NAME = 'pomodoro-personalization';
  let dbPromise = null;
  function openDb() {
    if (!('indexedDB' in window)) return Promise.reject(new Error('no-indexeddb'));
    if (!dbPromise) {
      dbPromise = new Promise((resolve, reject) => {
        const request = indexedDB.open(DB_NAME, 1);
        request.onupgradeneeded = () => {
          const db = request.result;
          if (!db.objectStoreNames.contains('media')) db.createObjectStore('media');
          if (!db.objectStoreNames.contains('tracks')) {
            db.createObjectStore('tracks', { keyPath: 'id', autoIncrement: true });
          }
        };
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
    }
    return dbPromise;
  }
  async function idb(store, mode, run) {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(store, mode);
      const request = run(tx.objectStore(store));
      tx.oncomplete = () => resolve(request?.result);
      tx.onerror = () => reject(tx.error);
      tx.onabort = () => reject(tx.error);
    });
  }
  const idbGet = (store, key) => idb(store, 'readonly', (s) => s.get(key));
  const idbGetAll = (store) => idb(store, 'readonly', (s) => s.getAll());
  const idbPut = (store, value, key) => idb(store, 'readwrite', (s) => (key === undefined ? s.put(value) : s.put(value, key)));
  const idbDelete = (store, key) => idb(store, 'readwrite', (s) => s.delete(key));
  const idbClear = (store) => idb(store, 'readwrite', (s) => s.clear());

  function readSettings(key, fallback) {
    try {
      const parsed = JSON.parse(localStorage.getItem(key));
      return parsed && typeof parsed === 'object' ? { ...fallback, ...parsed } : { ...fallback };
    } catch {
      return { ...fallback };
    }
  }
  function saveSettings(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* sessão continua */ }
  }

  /* ---------- Wallpaper personalizado ---------- */
  const WALLPAPER_KEY = 'pomodoro.customWallpaper.v1';
  const MAX_IMAGE_BYTES = 25 * 1024 * 1024;
  const MAX_VIDEO_BYTES = 100 * 1024 * 1024;
  const layer = $('customWallpaper');
  const wallpaper = {
    settings: readSettings(WALLPAPER_KEY, { enabled: false, dim: 25, blur: 0, fit: 'cover', source: null, url: '', kind: null, name: '' }),
    objectUrl: null,
    media: null,
  };

  function wallpaperStatus(key, values) {
    const node = $('wallpaperStatus');
    if (node) node.textContent = key ? t(key, values) : '';
  }
  function wallpaperError(key) {
    const node = $('wallpaperError');
    if (!node) return;
    node.hidden = !key;
    node.textContent = key ? t(key) : '';
  }
  function saveWallpaperSettings() { saveSettings(WALLPAPER_KEY, wallpaper.settings); }

  function videoShouldPlay() {
    return wallpaper.settings.enabled
      && !document.hidden
      && !reducedMotion.matches
      && root.dataset.environmentIntensity !== 'off'
      && root.dataset.ambientIntensity !== 'off';
  }
  function syncWallpaperVideo() {
    layer.querySelectorAll('video').forEach((video) => {
      if (videoShouldPlay()) video.play().catch(() => {});
      else video.pause();
    });
  }

  function applyWallpaperMedia(kind, src, name, { fallback = false } = {}) {
    layer.querySelectorAll('.custom-wallpaper-media, .custom-wallpaper-backdrop').forEach((node) => node.remove());
    const media = document.createElement(kind === 'video' ? 'video' : 'img');
    media.addEventListener('error', () => {
      if (wallpaper.media !== media) return;
      // Link sem extensão pode ser vídeo disfarçado: tenta o outro formato
      // uma vez antes de desistir, em vez de falhar em silêncio.
      if (fallback && wallpaper.settings.source === 'url') {
        applyWallpaperMedia(kind === 'video' ? 'image' : 'video', src, name);
        return;
      }
      layer.querySelectorAll('.custom-wallpaper-media, .custom-wallpaper-backdrop').forEach((node) => node.remove());
      wallpaper.media = null;
      refreshWallpaperVisibility();
      wallpaperError('wallpaper.errorLoad');
    }, { once: true });
    media.className = 'custom-wallpaper-media';
    media.src = src;
    if (kind === 'video') {
      media.muted = true;
      media.loop = true;
      media.playsInline = true;
      media.preload = 'auto';
      media.setAttribute('aria-hidden', 'true');
    } else {
      media.alt = '';
      media.setAttribute('aria-hidden', 'true');
    }
    // Cópia desfocada atrás: no modo "mostrar inteiro" ela preenche as
    // laterais (ex.: wallpaper de celular numa tela deitada) sem corte.
    const backdrop = media.cloneNode();
    backdrop.className = 'custom-wallpaper-backdrop';
    if (kind === 'video') { backdrop.muted = true; backdrop.loop = true; backdrop.playsInline = true; }
    backdrop.removeAttribute('id');
    layer.prepend(media);
    layer.prepend(backdrop);
    wallpaper.media = media;
    wallpaper.settings.kind = kind;
    wallpaper.settings.name = name;
    refreshWallpaperVisibility();
    syncWallpaperVideo();
  }

  function refreshWallpaperVisibility() {
    const active = Boolean(wallpaper.settings.enabled && wallpaper.media);
    layer.hidden = !active;
    root.dataset.customWallpaper = String(active);
    layer.style.setProperty('--custom-wallpaper-dim', String(wallpaper.settings.dim / 100));
    layer.style.setProperty('--custom-wallpaper-blur', `${wallpaper.settings.blur}px`);
    layer.dataset.fit = wallpaper.settings.fit === 'contain' ? 'contain' : 'cover';
    const toggle = $('wallpaperEnabled');
    if (toggle) {
      toggle.checked = wallpaper.settings.enabled;
      toggle.disabled = !wallpaper.media;
    }
    const remove = $('wallpaperRemove');
    if (remove) remove.disabled = !wallpaper.media && !wallpaper.settings.source;
    if (!wallpaper.media) wallpaperStatus('wallpaper.none');
    else if (!$('wallpaperStatus').textContent) wallpaperStatus('wallpaper.current', { name: wallpaper.settings.name });
  }

  async function chooseWallpaperFile(file) {
    wallpaperError(null);
    const isVideo = file.type.startsWith('video/') || /\.(mp4|webm|mov)$/i.test(file.name);
    const isImage = file.type.startsWith('image/');
    if (!isVideo && !isImage) { wallpaperError('wallpaper.invalidType'); return; }
    if (file.size > (isVideo ? MAX_VIDEO_BYTES : MAX_IMAGE_BYTES)) { wallpaperError('wallpaper.tooLarge'); return; }
    let stored = true;
    try {
      await idbPut('media', { blob: file, type: file.type, name: file.name, kind: isVideo ? 'video' : 'image' }, 'wallpaper');
    } catch { stored = false; }
    if (wallpaper.objectUrl) URL.revokeObjectURL(wallpaper.objectUrl);
    wallpaper.objectUrl = URL.createObjectURL(file);
    wallpaper.settings = { ...wallpaper.settings, enabled: true, source: 'file', url: '' };
    applyWallpaperMedia(isVideo ? 'video' : 'image', wallpaper.objectUrl, file.name);
    saveWallpaperSettings();
    wallpaperStatus(stored ? 'wallpaper.saved' : 'wallpaper.sessionOnly');
  }

  function applyWallpaperUrl() {
    wallpaperError(null);
    const raw = $('wallpaperUrl').value.trim();
    let url;
    try { url = new URL(raw); } catch { wallpaperError('wallpaper.invalidUrl'); return; }
    if (!['http:', 'https:'].includes(url.protocol)) { wallpaperError('wallpaper.invalidUrl'); return; }
    const looksVideo = /\.(mp4|webm|mov|m4v)$/i.test(url.pathname)
      || /^(v|videos)\.pinimg\.com$/i.test(url.hostname)
      || /\.mp4($|[?#])/i.test(url.href);
    const looksImage = /\.(jpe?g|png|gif|webp|avif|svg)$/i.test(url.pathname);
    const kind = looksVideo ? 'video' : 'image';
    if (wallpaper.objectUrl) { URL.revokeObjectURL(wallpaper.objectUrl); wallpaper.objectUrl = null; }
    wallpaper.settings = { ...wallpaper.settings, enabled: true, source: 'url', url: url.href };
    applyWallpaperMedia(kind, url.href, url.hostname + url.pathname, { fallback: !looksVideo && !looksImage });
    saveWallpaperSettings();
    wallpaperStatus('wallpaper.saved');
    if (wallpaper.media.tagName === 'IMG') {
      wallpaper.media.addEventListener('error', () => wallpaperError('wallpaper.error'), { once: true });
    }
  }

  async function removeWallpaper() {
    wallpaperError(null);
    try { await idbDelete('media', 'wallpaper'); } catch { /* já não estava salvo */ }
    if (wallpaper.objectUrl) { URL.revokeObjectURL(wallpaper.objectUrl); wallpaper.objectUrl = null; }
    wallpaper.media?.remove();
    wallpaper.media = null;
    wallpaper.settings = { ...wallpaper.settings, enabled: false, source: null, url: '', kind: null, name: '' };
    $('wallpaperUrl').value = '';
    saveWallpaperSettings();
    wallpaperStatus(null);
    refreshWallpaperVisibility();
  }

  async function restoreWallpaper() {
    const { source, url, kind, name } = wallpaper.settings;
    $('wallpaperFit').value = wallpaper.settings.fit === 'contain' ? 'contain' : 'cover';
    $('wallpaperFit').addEventListener('change', (event) => {
      wallpaper.settings.fit = event.target.value;
      saveWallpaperSettings();
      refreshWallpaperVisibility();
    });
    $('wallpaperDim').value = wallpaper.settings.dim;
    $('wallpaperDimValue').textContent = `${wallpaper.settings.dim}%`;
    $('wallpaperBlur').value = wallpaper.settings.blur;
    $('wallpaperBlurValue').textContent = `${wallpaper.settings.blur}px`;
    if (source === 'url' && url) {
      $('wallpaperUrl').value = url;
      applyWallpaperMedia(kind === 'video' ? 'video' : 'image', url, name || url);
      wallpaperStatus('wallpaper.current', { name: wallpaper.settings.name });
    } else if (source === 'file') {
      try {
        const saved = await idbGet('media', 'wallpaper');
        if (saved?.blob) {
          wallpaper.objectUrl = URL.createObjectURL(saved.blob);
          applyWallpaperMedia(saved.kind === 'video' ? 'video' : 'image', wallpaper.objectUrl, saved.name || name);
          wallpaperStatus('wallpaper.current', { name: wallpaper.settings.name });
        }
      } catch { /* sem armazenamento: segue sem wallpaper */ }
    }
    refreshWallpaperVisibility();
  }

  function initWallpaper() {
    if (!layer) return;
    $('wallpaperChoose').addEventListener('click', () => $('wallpaperFile').click());
    $('wallpaperFile').addEventListener('change', (event) => {
      const [file] = event.target.files;
      event.target.value = '';
      if (file) chooseWallpaperFile(file);
    });
    $('wallpaperApplyUrl').addEventListener('click', applyWallpaperUrl);
    $('wallpaperUrl').addEventListener('keydown', (event) => {
      if (event.key === 'Enter') { event.preventDefault(); applyWallpaperUrl(); }
    });
    $('wallpaperEnabled').addEventListener('change', (event) => {
      wallpaper.settings.enabled = event.target.checked;
      saveWallpaperSettings();
      refreshWallpaperVisibility();
      syncWallpaperVideo();
    });
    $('wallpaperDim').addEventListener('input', (event) => {
      wallpaper.settings.dim = Number(event.target.value);
      $('wallpaperDimValue').textContent = `${wallpaper.settings.dim}%`;
      saveWallpaperSettings();
      refreshWallpaperVisibility();
    });
    $('wallpaperBlur').addEventListener('input', (event) => {
      wallpaper.settings.blur = Number(event.target.value);
      $('wallpaperBlurValue').textContent = `${wallpaper.settings.blur}px`;
      saveWallpaperSettings();
      refreshWallpaperVisibility();
    });
    $('wallpaperRemove').addEventListener('click', removeWallpaper);
    document.addEventListener('visibilitychange', syncWallpaperVideo);
    reducedMotion.addEventListener?.('change', syncWallpaperVideo);
    /* Desligar as animações do tema também pausa o vídeo de fundo. */
    new MutationObserver(syncWallpaperVideo).observe(root, {
      attributes: true,
      attributeFilter: ['data-environment-intensity', 'data-ambient-intensity'],
    });
    restoreWallpaper();
  }

  /* ---------- Player de música ---------- */
  const MUSIC_KEY = 'pomodoro.musicPlayer.v1';
  const MAX_TRACK_BYTES = 50 * 1024 * 1024;
  const audio = new Audio();
  audio.preload = 'metadata';
  const music = {
    settings: readSettings(MUSIC_KEY, { volume: 80, shuffle: false, repeat: false, collapsed: false }),
    tracks: [],
    currentIndex: -1,
    currentObjectUrl: null,
    seeking: false,
    activePreset: null,
  };

  function musicStatus(key) {
    const node = $('musicStatus');
    if (node) node.textContent = key ? t(key) : '';
  }
  function saveMusicSettings() { saveSettings(MUSIC_KEY, music.settings); }
  function paintRange(input) {
    const min = Number(input.min || 0);
    const max = Number(input.max || 100);
    const percent = max > min ? ((Number(input.value) - min) / (max - min)) * 100 : 0;
    input.style.setProperty('--range-fill', `${percent}%`);
  }
  function applyMusicCollapsed() {
    const panel = $('musicPanel');
    const toggle = $('musicToggle');
    panel.classList.toggle('is-collapsed', Boolean(music.settings.collapsed));
    toggle.setAttribute('aria-expanded', String(!music.settings.collapsed));
    const label = t(music.settings.collapsed ? 'music.expand' : 'music.collapse');
    toggle.setAttribute('aria-label', label);
    toggle.title = label;
  }
  function formatTime(seconds) {
    if (!Number.isFinite(seconds) || seconds < 0) return '0:00';
    const total = Math.floor(seconds);
    return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`;
  }

  function renderPlaylist() {
    const list = $('musicList');
    list.replaceChildren();
    music.tracks.forEach((track, index) => {
      const item = document.createElement('li');
      item.className = `music-track${index === music.currentIndex ? ' is-current' : ''}`;
      const name = document.createElement('button');
      name.type = 'button';
      name.className = 'music-track-name';
      name.textContent = `${index === music.currentIndex && !audio.paused ? '♪ ' : ''}${track.name}`;
      name.addEventListener('click', () => playTrack(index));
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.className = 'music-track-remove';
      remove.textContent = '×';
      remove.setAttribute('aria-label', t('music.removeTrack', { name: track.name }));
      remove.addEventListener('click', () => removeTrack(index));
      item.append(name, remove);
      list.append(item);
    });
    $('musicEmpty').hidden = music.tracks.length > 0;
    $('musicClear').disabled = music.tracks.length === 0;
    $('musicNow').textContent = music.activePreset
      ? `♪ ${t(`preset.${music.activePreset}`)}`
      : music.currentIndex >= 0
        ? music.tracks[music.currentIndex].name
        : t('music.none');
    updatePlayButton();
  }

  function updatePlayButton() {
    const button = $('musicPlay');
    const playing = Boolean(music.activePreset) || (!audio.paused && music.currentIndex >= 0);
    button.textContent = playing ? '⏸' : '▶';
    button.setAttribute('aria-label', t(playing ? 'music.pause' : 'music.play'));
    button.disabled = music.tracks.length === 0 && !music.activePreset;
    $('musicPrev').disabled = music.tracks.length === 0;
    $('musicNext').disabled = music.tracks.length === 0;
  }

  function setMediaSession(track) {
    if (!('mediaSession' in navigator)) return;
    navigator.mediaSession.metadata = new MediaMetadata({ title: track.name, artist: 'Pomodoro Timer' });
    navigator.mediaSession.setActionHandler('play', () => audio.play().catch(() => {}));
    navigator.mediaSession.setActionHandler('pause', () => audio.pause());
    navigator.mediaSession.setActionHandler('previoustrack', () => stepTrack(-1));
    navigator.mediaSession.setActionHandler('nexttrack', () => stepTrack(1));
  }

  /* ---------- Sons e trilhas gerados no navegador ----------
     Sem arquivos de áudio e sem música de terceiros: chuva/oceano/lareira
     são ruído filtrado e lo-fi/jazz são acordes sintetizados com Web Audio.
     Nada pesa no repositório e funciona offline, depois da página aberta. */
  let audioCtx = null;
  let presetGain = null;
  let presetNodes = [];
  let presetTimers = [];
  const noiseBuffers = {};

  function ensureAudioContext() {
    if (!audioCtx) {
      const Context = window.AudioContext || window.webkitAudioContext;
      if (!Context) return null;
      audioCtx = new Context();
      presetGain = audioCtx.createGain();
      presetGain.gain.value = (music.settings.volume / 100) * 0.9;
      presetGain.connect(audioCtx.destination);
    }
    if (audioCtx.state === 'suspended') audioCtx.resume().catch(() => {});
    return audioCtx;
  }
  function noiseBuffer(kind) {
    if (noiseBuffers[kind]) return noiseBuffers[kind];
    const length = audioCtx.sampleRate * 3;
    const buffer = audioCtx.createBuffer(1, length, audioCtx.sampleRate);
    const data = buffer.getChannelData(0);
    let brown = 0;
    for (let i = 0; i < length; i += 1) {
      const white = Math.random() * 2 - 1;
      if (kind === 'brown') {
        brown = (brown + 0.02 * white) / 1.02;
        data[i] = brown * 3.2;
      } else {
        data[i] = white;
      }
    }
    noiseBuffers[kind] = buffer;
    return buffer;
  }
  function trackNode(node) { presetNodes.push(node); return node; }
  function noiseLayer({ kind = 'white', type = 'lowpass', frequency = 1000, q = 0.4, gain = 0.2, highpass = 0 }) {
    const source = trackNode(audioCtx.createBufferSource());
    source.buffer = noiseBuffer(kind);
    source.loop = true;
    let head = source;
    if (highpass) {
      const hp = trackNode(audioCtx.createBiquadFilter());
      hp.type = 'highpass'; hp.frequency.value = highpass;
      head.connect(hp); head = hp;
    }
    const filter = trackNode(audioCtx.createBiquadFilter());
    filter.type = type; filter.frequency.value = frequency; filter.Q.value = q;
    const gainNode = trackNode(audioCtx.createGain());
    gainNode.gain.value = gain;
    head.connect(filter); filter.connect(gainNode); gainNode.connect(presetGain);
    source.start();
    return { source, filter, gainNode };
  }
  function lfo({ frequency, depth, target }) {
    const osc = trackNode(audioCtx.createOscillator());
    const gainNode = trackNode(audioCtx.createGain());
    osc.frequency.value = frequency;
    gainNode.gain.value = depth;
    osc.connect(gainNode); gainNode.connect(target);
    osc.start();
    return osc;
  }
  function crackle({ minDelay = 90, maxDelay = 450, maxGain = 0.06, frequency = 1800 }) {
    const pop = () => {
      if (!music.activePreset) return;
      const now = audioCtx.currentTime;
      const source = audioCtx.createBufferSource();
      source.buffer = noiseBuffer('white');
      const filter = audioCtx.createBiquadFilter();
      filter.type = 'bandpass'; filter.frequency.value = frequency + Math.random() * 1200; filter.Q.value = 1.2;
      const gainNode = audioCtx.createGain();
      const peak = 0.01 + Math.random() * maxGain;
      gainNode.gain.setValueAtTime(peak, now);
      gainNode.gain.exponentialRampToValueAtTime(0.0001, now + 0.03 + Math.random() * 0.06);
      source.connect(filter); filter.connect(gainNode); gainNode.connect(presetGain);
      source.start(now, Math.random() * 2);
      source.stop(now + 0.12);
      presetTimers.push(setTimeout(pop, minDelay + Math.random() * (maxDelay - minDelay)));
    };
    presetTimers.push(setTimeout(pop, 120));
  }
  const midiFreq = (midi) => 440 * (2 ** ((midi - 69) / 12));
  function padChord(midis, start, duration, { type = 'triangle', gain = 0.035, cutoff = 950 } = {}) {
    const filter = audioCtx.createBiquadFilter();
    filter.type = 'lowpass'; filter.frequency.value = cutoff;
    filter.connect(presetGain);
    midis.forEach((midi) => {
      const osc = audioCtx.createOscillator();
      osc.type = type;
      osc.frequency.value = midiFreq(midi);
      osc.detune.value = Math.random() * 6 - 3;
      const gainNode = audioCtx.createGain();
      gainNode.gain.setValueAtTime(0, start);
      gainNode.gain.linearRampToValueAtTime(gain, start + Math.min(0.5, duration * 0.25));
      gainNode.gain.setValueAtTime(gain, start + duration * 0.7);
      gainNode.gain.linearRampToValueAtTime(0, start + duration);
      osc.connect(gainNode); gainNode.connect(filter);
      osc.start(start); osc.stop(start + duration + 0.05);
    });
  }
  function bassNote(midi, start, duration, gain = 0.11) {
    const osc = audioCtx.createOscillator();
    osc.type = 'sine';
    osc.frequency.value = midiFreq(midi);
    const gainNode = audioCtx.createGain();
    gainNode.gain.setValueAtTime(0, start);
    gainNode.gain.linearRampToValueAtTime(gain, start + 0.03);
    gainNode.gain.exponentialRampToValueAtTime(0.0001, start + duration);
    osc.connect(gainNode); gainNode.connect(presetGain);
    osc.start(start); osc.stop(start + duration + 0.05);
  }
  function kick(start) {
    const osc = audioCtx.createOscillator();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(115, start);
    osc.frequency.exponentialRampToValueAtTime(45, start + 0.22);
    const gainNode = audioCtx.createGain();
    gainNode.gain.setValueAtTime(0.16, start);
    gainNode.gain.exponentialRampToValueAtTime(0.0001, start + 0.26);
    osc.connect(gainNode); gainNode.connect(presetGain);
    osc.start(start); osc.stop(start + 0.3);
  }
  function hat(start, { gain = 0.025, duration = 0.05, frequency = 6500 } = {}) {
    const source = audioCtx.createBufferSource();
    source.buffer = noiseBuffer('white');
    const filter = audioCtx.createBiquadFilter();
    filter.type = 'highpass'; filter.frequency.value = frequency;
    const gainNode = audioCtx.createGain();
    gainNode.gain.setValueAtTime(gain, start);
    gainNode.gain.exponentialRampToValueAtTime(0.0001, start + duration);
    source.connect(filter); filter.connect(gainNode); gainNode.connect(presetGain);
    source.start(start, Math.random() * 2);
    source.stop(start + duration + 0.02);
  }
  function chordLoop({ beat, chords, scheduleChord }) {
    let index = 0;
    let nextTime = audioCtx.currentTime + 0.08;
    const tick = () => {
      while (nextTime < audioCtx.currentTime + 0.7) {
        scheduleChord(chords[index % chords.length], nextTime, beat);
        nextTime += beat * 4;
        index += 1;
      }
    };
    tick();
    presetTimers.push(setInterval(tick, 220));
  }
  const PRESET_BUILDERS = {
    rain() {
      const layer = noiseLayer({ highpass: 450, frequency: 1500, gain: 0.32 });
      noiseLayer({ frequency: 750, gain: 0.16 });
      lfo({ frequency: 0.07, depth: 320, target: layer.filter.frequency });
    },
    ocean() {
      const layer = noiseLayer({ kind: 'brown', frequency: 650, gain: 0.3 });
      lfo({ frequency: 0.08, depth: 0.17, target: layer.gainNode.gain });
      lfo({ frequency: 0.05, depth: 220, target: layer.filter.frequency });
    },
    fireplace() {
      noiseLayer({ kind: 'brown', frequency: 420, gain: 0.34 });
      crackle({});
    },
    brown() {
      noiseLayer({ kind: 'brown', frequency: 480, gain: 0.55 });
    },
    lofi() {
      noiseLayer({ highpass: 3200, frequency: 9000, gain: 0.006 });
      crackle({ minDelay: 500, maxDelay: 1800, maxGain: 0.012, frequency: 3400 });
      chordLoop({
        beat: 60 / 72,
        chords: [
          { pad: [57, 60, 64, 67], bass: 45 },
          { pad: [53, 57, 60, 64], bass: 41 },
          { pad: [55, 60, 64, 67], bass: 48 },
          { pad: [55, 59, 62, 64], bass: 43 },
        ],
        scheduleChord(chord, start, beat) {
          padChord(chord.pad, start, beat * 4, { gain: 0.034, cutoff: 880 });
          bassNote(chord.bass, start, beat * 1.8);
          bassNote(chord.bass + 7, start + beat * 2, beat * 1.6, 0.08);
          kick(start); kick(start + beat * 2);
          [0.5, 1.5, 2.5, 3.5].forEach((b) => hat(start + beat * b, { gain: 0.018 }));
        },
      });
    },
    jazz() {
      chordLoop({
        beat: 60 / 96,
        chords: [
          { pad: [53, 57, 60, 64], bass: [38, 42, 45, 47] },
          { pad: [53, 59, 62, 65], bass: [43, 47, 50, 52] },
          { pad: [52, 55, 59, 62], bass: [36, 40, 43, 45] },
          { pad: [52, 57, 60, 64], bass: [33, 37, 40, 42] },
        ],
        scheduleChord(chord, start, beat) {
          padChord(chord.pad, start, beat * 4, { type: 'sine', gain: 0.045, cutoff: 1600 });
          chord.bass.forEach((midi, i) => bassNote(midi + 12, start + beat * i, beat * 0.95, 0.1));
          [0, 1, 2, 3].forEach((b) => {
            hat(start + beat * b, { gain: 0.014, duration: 0.16, frequency: 5200 });
            hat(start + beat * (b + 0.66), { gain: 0.01, duration: 0.12, frequency: 5200 });
          });
        },
      });
    },
  };
  function stopPreset() {
    presetTimers.forEach((timer) => { clearInterval(timer); clearTimeout(timer); });
    presetTimers = [];
    presetNodes.forEach((node) => {
      try { node.stop?.(); } catch { /* já parado */ }
      try { node.disconnect(); } catch { /* já desconectado */ }
    });
    presetNodes = [];
    music.activePreset = null;
    document.querySelectorAll('[data-music-preset]').forEach((button) => {
      button.setAttribute('aria-pressed', 'false');
    });
  }
  function startPreset(id) {
    if (!ensureAudioContext()) { musicStatus('music.error'); return; }
    stopPreset();
    audio.pause();
    music.activePreset = id;
    presetGain.gain.value = (music.settings.volume / 100) * 0.9;
    PRESET_BUILDERS[id]();
    document.querySelectorAll('[data-music-preset]').forEach((button) => {
      button.setAttribute('aria-pressed', String(button.dataset.musicPreset === id));
    });
    musicStatus(null);
    renderPlaylist();
  }
  function togglePreset(id) {
    if (music.activePreset === id) {
      stopPreset();
      renderPlaylist();
    } else {
      startPreset(id);
    }
  }

  async function playTrack(index) {
    const track = music.tracks[index];
    if (!track) return;
    musicStatus(null);
    stopPreset();
    if (music.currentObjectUrl) { URL.revokeObjectURL(music.currentObjectUrl); music.currentObjectUrl = null; }
    if (track.blob) {
      music.currentObjectUrl = URL.createObjectURL(track.blob);
      audio.src = music.currentObjectUrl;
    } else if (track.url) {
      audio.src = track.url;
    }
    music.currentIndex = index;
    audio.volume = music.settings.volume / 100;
    try {
      await audio.play();
      setMediaSession(track);
    } catch {
      musicStatus('music.error');
    }
    renderPlaylist();
  }

  function stepTrack(direction, { fromEnded = false } = {}) {
    if (!music.tracks.length) return;
    if (music.settings.shuffle && music.tracks.length > 1) {
      let next = music.currentIndex;
      while (next === music.currentIndex) next = Math.floor(Math.random() * music.tracks.length);
      playTrack(next);
      return;
    }
    let next = music.currentIndex + direction;
    if (next >= music.tracks.length) {
      if (!music.settings.repeat && fromEnded) {
        music.currentIndex = -1;
        renderPlaylist();
        return;
      }
      next = 0;
    }
    if (next < 0) next = music.tracks.length - 1;
    playTrack(next);
  }

  async function addTracks(files) {
    musicStatus(null);
    let invalid = false;
    let tooLarge = false;
    let sessionOnly = false;
    for (const file of files) {
      const isAudio = file.type.startsWith('audio/') || /\.(mp3|wav|ogg|oga|m4a|aac|flac|opus|webm)$/i.test(file.name);
      if (!isAudio) { invalid = true; continue; }
      if (file.size > MAX_TRACK_BYTES) { tooLarge = true; continue; }
      const track = { name: file.name, type: file.type, blob: file, addedAt: Date.now() };
      try {
        track.id = await idbPut('tracks', track);
      } catch {
        sessionOnly = true;
        track.id = `session-${Date.now()}-${Math.random()}`;
        track.url = URL.createObjectURL(file);
        delete track.blob;
      }
      music.tracks.push(track);
    }
    renderPlaylist();
    if (invalid) musicStatus('music.invalidType');
    else if (tooLarge) musicStatus('music.tooLarge');
    else if (sessionOnly) musicStatus('music.sessionOnly');
  }

  async function removeTrack(index) {
    const [track] = music.tracks.splice(index, 1);
    if (!track) return;
    if (typeof track.id === 'number') {
      try { await idbDelete('tracks', track.id); } catch { /* já removida */ }
    }
    if (index === music.currentIndex) {
      audio.pause();
      audio.removeAttribute('src');
      audio.load();
      music.currentIndex = -1;
      $('musicSeek').value = 0;
      paintRange($('musicSeek'));
      $('musicCurrentTime').textContent = '0:00';
      $('musicDuration').textContent = '0:00';
    } else if (index < music.currentIndex) {
      music.currentIndex -= 1;
    }
    renderPlaylist();
  }

  async function clearTracks() {
    audio.pause();
    audio.removeAttribute('src');
    audio.load();
    music.tracks = [];
    music.currentIndex = -1;
    try { await idbClear('tracks'); } catch { /* sessão apenas */ }
    renderPlaylist();
  }

  async function restoreTracks() {
    try {
      const saved = await idbGetAll('tracks');
      music.tracks = (saved || []).sort((a, b) => (a.addedAt || 0) - (b.addedAt || 0));
    } catch {
      music.tracks = [];
    }
    renderPlaylist();
  }

  function initMusic() {
    if (!$('musicPanel')) return;
    audio.volume = music.settings.volume / 100;
    $('musicVolume').value = music.settings.volume;
    $('musicVolumeValue').textContent = `${music.settings.volume}%`;
    paintRange($('musicVolume'));
    paintRange($('musicSeek'));
    applyMusicCollapsed();
    $('musicToggle').addEventListener('click', () => {
      music.settings.collapsed = !music.settings.collapsed;
      saveMusicSettings();
      applyMusicCollapsed();
    });
    $('musicShuffle').setAttribute('aria-pressed', String(music.settings.shuffle));
    $('musicRepeat').setAttribute('aria-pressed', String(music.settings.repeat));

    $('musicAdd').addEventListener('click', () => $('musicFile').click());
    $('musicFile').addEventListener('change', (event) => {
      const files = [...event.target.files];
      event.target.value = '';
      if (files.length) addTracks(files);
    });
    $('musicClear').addEventListener('click', clearTracks);
    document.querySelectorAll('[data-music-preset]').forEach((button) => {
      button.addEventListener('click', () => togglePreset(button.dataset.musicPreset));
    });
    $('musicPlay').addEventListener('click', () => {
      if (music.activePreset) { stopPreset(); renderPlaylist(); return; }
      if (music.currentIndex < 0) { playTrack(0); return; }
      if (audio.paused) audio.play().catch(() => musicStatus('music.error'));
      else audio.pause();
    });
    $('musicNext').addEventListener('click', () => stepTrack(1));
    $('musicPrev').addEventListener('click', () => {
      if (audio.currentTime > 3) { audio.currentTime = 0; return; }
      stepTrack(-1);
    });
    $('musicShuffle').addEventListener('click', (event) => {
      music.settings.shuffle = !music.settings.shuffle;
      event.currentTarget.setAttribute('aria-pressed', String(music.settings.shuffle));
      saveMusicSettings();
    });
    $('musicRepeat').addEventListener('click', (event) => {
      music.settings.repeat = !music.settings.repeat;
      event.currentTarget.setAttribute('aria-pressed', String(music.settings.repeat));
      saveMusicSettings();
    });
    $('musicVolume').addEventListener('input', (event) => {
      music.settings.volume = Number(event.target.value);
      audio.volume = music.settings.volume / 100;
      if (presetGain) presetGain.gain.value = (music.settings.volume / 100) * 0.9;
      $('musicVolumeValue').textContent = `${music.settings.volume}%`;
      paintRange(event.target);
      saveMusicSettings();
    });
    const seek = $('musicSeek');
    seek.addEventListener('input', () => {
      music.seeking = true;
      paintRange(seek);
      if (Number.isFinite(audio.duration)) {
        $('musicCurrentTime').textContent = formatTime((seek.value / 1000) * audio.duration);
      }
    });
    seek.addEventListener('change', () => {
      if (Number.isFinite(audio.duration)) audio.currentTime = (seek.value / 1000) * audio.duration;
      music.seeking = false;
    });
    audio.addEventListener('timeupdate', () => {
      if (!music.seeking && Number.isFinite(audio.duration) && audio.duration > 0) {
        seek.value = Math.round((audio.currentTime / audio.duration) * 1000);
        paintRange(seek);
      }
      $('musicCurrentTime').textContent = formatTime(audio.currentTime);
    });
    audio.addEventListener('loadedmetadata', () => {
      $('musicDuration').textContent = formatTime(audio.duration);
    });
    audio.addEventListener('play', renderPlaylist);
    audio.addEventListener('pause', updatePlayButton);
    audio.addEventListener('ended', () => stepTrack(1, { fromEnded: true }));
    audio.addEventListener('error', () => { if (music.currentIndex >= 0) musicStatus('music.error'); });
    restoreTracks();
  }

  document.addEventListener('pomodoro:languagechange', () => {
    refreshWallpaperVisibility();
    if (wallpaper.media) wallpaperStatus('wallpaper.current', { name: wallpaper.settings.name });
    renderPlaylist();
    if ($('musicPanel')) applyMusicCollapsed();
  });

  initWallpaper();
  initMusic();

  /* Preenchimento dos reguladores padronizados: pinta todos (ambiente,
     wallpaper, brilho, música) e acompanha qualquer mudança, inclusive
     valores ajustados por botões de restaurar/tema. */
  const paintAllRanges = () => {
    document.querySelectorAll('input[type="range"]').forEach(paintRange);
  };
  paintAllRanges();
  document.addEventListener('input', (event) => {
    if (event.target.matches?.('input[type="range"]')) paintRange(event.target);
  });
  document.addEventListener('change', paintAllRanges);
  document.addEventListener('click', () => setTimeout(paintAllRanges, 60));
})();
