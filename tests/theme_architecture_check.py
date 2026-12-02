"""Theme switching must preserve functional nodes/listeners and skin new panels."""
import json


def run(client):
    js = client.js
    original = js('PomodoroThemes.getTheme()')
    targets = ['document', 'window', 'document.getElementById("startPauseBtn")',
               'document.getElementById("taskForm")', 'document.getElementById("methodBtn")',
               'document.getElementById("analyticsBtn")']

    def listeners(expression):
        remote = client.call('Runtime.evaluate', {'expression': expression})['result']['objectId']
        try:
            items = client.call('DOMDebugger.getEventListeners', {'objectId': remote})['listeners']
            return sorted((x['type'], x['scriptId'], x['lineNumber'], x['columnNumber'], x['useCapture']) for x in items)
        finally:
            client.call('Runtime.releaseObject', {'objectId': remote})

    before = [listeners(target) for target in targets]
    js('''window.architectureNodes = [...document.querySelectorAll('button,input,select,textarea,dialog,#timeDisplay,#taskList')];
      window.architecturePanel = document.createElement('section');
      architecturePanel.className = 'panel'; architecturePanel.hidden = true;
      architecturePanel.innerHTML = '<h3>Future component</h3><button>Action</button>';
      document.body.append(architecturePanel);
      window.architectureDialog = document.createElement('dialog');
      architectureDialog.className = 'panel'; document.body.append(architectureDialog);''')
    try:
        for theme in js('PomodoroThemes.themes.map(t=>t.id)') * 2:
            js(f'PomodoroThemes.setTheme({json.dumps(theme)})')
            assert js('architectureNodes.every(n=>n.isConnected)')
            assert js('document.querySelectorAll("#timeDisplay,#taskForm,#methodBtn,#analyticsDialog").length') == 4
            assert js('document.documentElement.dataset.themeKind===PomodoroThemes.themes.find(t=>t.id===PomodoroThemes.getTheme()).kind')
            assert js('''(()=>{const a=getComputedStyle(architecturePanel),b=getComputedStyle(document.querySelector('.focus-panel'));
              return ['background','borderColor','boxShadow','backdropFilter','fontFamily','color'].every(k=>a[k]===b[k]);})()'''), theme
            assert js('getComputedStyle(architectureDialog).background===getComputedStyle(document.getElementById("appearanceDialog")).background'), theme
            assert js('''[...document.querySelectorAll('[data-theme-decoration], [data-theme-decoration] *')]
              .every(n=>getComputedStyle(n).pointerEvents==='none')'''), theme
            assert js('''[...document.querySelectorAll('[data-theme-decoration]')]
              .every(n=>n.inert && n.getAttribute('aria-hidden')==='true' && !n.querySelector('button,input,a[href],[tabindex]'))'''), theme
        assert [listeners(target) for target in targets] == before, 'Theme switches changed functional listeners'
        assert js('uiErrors') == []
    finally:
        js('architecturePanel.remove();architectureDialog.remove();delete window.architecturePanel;delete window.architectureDialog;delete window.architectureNodes;')
        js(f'PomodoroThemes.setTheme({json.dumps(original)})')
    print('PASS: shared functional DOM/listeners, future panel/dialog inheritance and inert decorations across all themes.', flush=True)
