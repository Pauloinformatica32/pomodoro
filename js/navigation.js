/* Navigation opens existing feature modules and never owns their state. */
(() => {
  const app = document.querySelector('.app');
  const nav = document.getElementById('primaryNav');
  const toggle = document.getElementById('sidebarToggle');
  if (!app || !nav || !toggle) return;

  const t = key => window.PomodoroI18n?.t(key) || key;
  const compactAt = window.matchMedia('(max-width: 1120px)');
  let userExpandedChoice = false;

  function setCollapsed(collapsed) {
    app.classList.toggle('nav-collapsed', collapsed);
    toggle.setAttribute('aria-expanded', String(!collapsed));
    const label = t(collapsed ? 'nav.expand' : 'nav.collapse');
    toggle.setAttribute('aria-label', label);
    toggle.title = label;
    toggle.querySelector('span').textContent = label;
  }
  setCollapsed(true);
  compactAt.addEventListener('change', event => {
    if (!userExpandedChoice) setCollapsed(event.matches);
  });
  toggle.addEventListener('click', () => {
    userExpandedChoice = true;
    setCollapsed(!app.classList.contains('nav-collapsed'));
  });
  const tasksToggle = document.getElementById('tasksToggle');
  const tasksContent = document.getElementById('tasksContent');
  tasksToggle?.addEventListener('click', () => {
    tasksContent.hidden = !tasksContent.hidden;
    tasksToggle.setAttribute('aria-expanded', String(!tasksContent.hidden));
  });

  function selectPage(name) {
    nav.querySelectorAll('[data-nav-section], [data-nav-action], #analyticsBtn').forEach(item => {
      const selected = (item.dataset.navSection || item.dataset.navAction || (item.id === 'analyticsBtn' ? 'analytics' : '')) === name;
      item.classList.toggle('is-current', selected);
      if (selected) item.setAttribute('aria-current', 'page');
      else item.removeAttribute('aria-current');
    });
  }

  nav.addEventListener('click', event => {
    const section = event.target.closest('[data-nav-section]');
    if (section) {
      selectPage(section.dataset.navSection);
      if (section.dataset.navSection === 'tasks' && tasksContent.hidden) tasksToggle.click();
    }
    const action = event.target.closest('[data-nav-action]');
    if (!action) return;
    if (action.dataset.navAction === 'methods') {
      selectPage('methods');
      document.getElementById('methodBtn')?.click();
    }
  });
  document.getElementById('analyticsBtn')?.addEventListener('click', () => selectPage('analytics'));
  document.addEventListener('pomodoro:languagechange', () => setCollapsed(app.classList.contains('nav-collapsed')));
})();
