"""Identical viewport/fixture captures for the Lo-fi Midnight glass refinement."""
import hashlib
import json
import os
from pathlib import Path
import time


def run(client, capture):
    phase=os.environ.get('POMODORO_GLASS_CAPTURE','after')
    destination=Path(__file__).resolve().parents[1]/'.test-artifacts'/'midnight-glass'
    destination.mkdir(parents=True,exist_ok=True)
    js=client.js
    js('PomodoroThemes.setTheme("lofi-midnight");PomodoroThemes.resetTimer();PomodoroI18n.setLanguage("en");PomodoroThemes.setEnvironmentSettings({intensity:"off"});$("taskInput").value="Review study notes";$("taskForm").requestSubmit();$("taskInput").value="Plan tomorrow";$("taskForm").requestSubmit()')
    report={'preferences':js('PomodoroThemes.getEnvironmentSettings()'),'viewports':{},'minimalist':{}}
    def shot(name):
        time.sleep(.4)
        import base64
        result=client.call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
        (destination/f'{phase}-{name}.png').write_bytes(base64.b64decode(result['data']))
    for name,width,height in [('desktop',1440,1000),('mobile',390,844)]:
        client.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=height,deviceScaleFactor=1,mobile=width<400))
        js('window.scrollTo(0,0)')
        shot(name)
        report['viewports'][name]=js('Object.fromEntries([".header",".intro",".focus-panel",".tasks",".timer-card"].map(s=>[s,document.querySelector(s).getBoundingClientRect().toJSON()]))')
    client.call('Emulation.setDeviceMetricsOverride',dict(width=1440,height=1000,deviceScaleFactor=1,mobile=False))
    js('$("themeBtn").click();$("environmentTitle").scrollIntoView({block:"start"})');shot('appearance');js('$("appearanceClose").click()')
    js('$("methodBtn").click()');shot('methods');js('$("methodDialog").close()')
    js('$("analyticsBtn").click()');shot('analytics');js('$("analyticsDialog").close()')
    for theme in js('PomodoroThemes.themes.filter(t=>t.kind==="minimalist").map(t=>t.id)'):
        js(f'PomodoroThemes.setTheme("{theme}")')
        js('getComputedStyle(document.body).color;getComputedStyle($("startPauseBtn")).background;getComputedStyle(document.querySelector(".mode-btn.active")).background')
        for _ in range(100):
            if not js('document.getAnimations().some(a=>a instanceof CSSTransition && a.playState==="running")'): break
            time.sleep(.05)
        else: raise AssertionError('Capture transitions did not settle')
        expression='Object.fromEntries([".header",".intro",".focus-panel",".tasks",".timer-card",".mode-btn.active","#startPauseBtn"].map(s=>{const n=document.querySelector(s),c=getComputedStyle(n);return [s,{color:c.color,background:c.background,shadow:c.boxShadow,border:c.border,filter:c.backdropFilter,rect:n.getBoundingClientRect().toJSON()}]}))'
        report['minimalist'][theme]=js(expression)
        # Compare every minimalist theme directly with the core stylesheet,
        # excluding the immersive stylesheet entirely. No transition snapshots.
        js('window.captureGlassSheet=[...document.styleSheets].find(s=>s.href?.endsWith("/immersive.css"));$("immersiveEnvironment").hidden=true;captureGlassSheet.disabled=true')
        baseline=js(expression)
        assert baseline==report['minimalist'][theme], ('Immersive CSS leaked into a minimalist theme',theme,[(s,k,baseline[s][k],report['minimalist'][theme][s][k]) for s in baseline for k in baseline[s] if baseline[s][k]!=report['minimalist'][theme][s][k]])
        js('captureGlassSheet.disabled=false;$("immersiveEnvironment").hidden=false')
    for path in (Path(__file__).resolve().parents[1]/'assets/themes/lofi-midnight').glob('*.webp'):
        report.setdefault('wallpaperHashes',{})[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    (destination/f'{phase}.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    if phase=='after':
        before=json.loads((destination/'before.json').read_text(encoding='utf-8'))
        assert before['viewports']==report['viewports'], 'Glass changed layout geometry'
        assert before['wallpaperHashes']==report['wallpaperHashes'], 'Wallpaper changed'
        cards=''.join(f'<section><h2>{title}</h2><div class="pair"><figure><figcaption>Before</figcaption><img src="before-{name}.png" alt="Before: {title}" loading="lazy"></figure><figure><figcaption>After</figcaption><img src="after-{name}.png" alt="After: {title}" loading="lazy"></figure></div></section>' for name,title in [('desktop','Desktop · 1440 × 1000'),('mobile','Mobile · 390 × 844'),('appearance','Appearance'),('methods','Study methods'),('analytics','Analytics')])
        (destination/'comparison.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lo-fi Midnight · glass comparison</title><style>body{margin:24px;background:#171527;color:#f4efff;font:16px system-ui}h1{font-size:26px}h2{font-size:18px;margin-top:32px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}figure{margin:0;min-width:0}figcaption{margin-bottom:8px;color:#d4c5e9}img{display:block;width:100%;height:auto;border:1px solid #cdb6f54d;border-radius:12px}@media(max-width:600px){body{margin:12px}}</style><h1>Lo-fi Midnight · glass comparison</h1><p>Identical viewport sizes, tasks and timer. Original defaults: 86% opacity / 30% dimming. Refined defaults: 55% opacity / 18% dimming / 16px blur.</p>'+cards+'</html>',encoding='utf-8')
    assert js('uiErrors')==[]
    print(f'PASS: {phase} comparison captures at identical viewports: {destination}',flush=True)
