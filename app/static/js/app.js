// FinTrack ZW — shared browser behaviour.
// Loaded at the end of every page, before any page-specific chart code. There are no
// inline event handlers (onclick=...), so the Content-Security-Policy can stay strict.
(function () {
  'use strict';

  var root = document.documentElement;

  function cssVar(name) {
    return getComputedStyle(root).getPropertyValue(name).trim();
  }

  function csrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.content : '';
  }

  // ── Charts take their colours from the active theme (canvas can't read CSS variables) ──
  function applyChartTheme() {
    if (!window.Chart) return;
    Chart.defaults.color = cssVar('--text-muted');
    Chart.defaults.borderColor = cssVar('--border');
    Chart.defaults.font.family = "'Outfit', system-ui, sans-serif";
  }
  applyChartTheme();

  // ── Mobile sidebar ──
  var hamburger = document.getElementById('hamburger');
  var sidebar = document.getElementById('sidebar');
  function setSidebar(open) {
    sidebar.classList.toggle('open', open);
    hamburger.setAttribute('aria-expanded', open ? 'true' : 'false');
  }
  if (hamburger && sidebar) {
    hamburger.addEventListener('click', function () {
      setSidebar(!sidebar.classList.contains('open'));
    });
    document.addEventListener('click', function (event) {
      if (sidebar.classList.contains('open') && !sidebar.contains(event.target) && !hamburger.contains(event.target)) {
        setSidebar(false);
      }
    });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && sidebar.classList.contains('open')) {
        setSidebar(false);
        hamburger.focus();
      }
    });
  }

  // ── Theme toggle: cycles dark → light → system and saves the choice ──
  var toggle = document.getElementById('themeToggle');
  var PREFS  = ['dark', 'light', 'system'];
  var ICONS  = { dark: '🌙', light: '☀️', system: '💻' };
  var LABELS = { dark: 'Dark', light: 'Light', system: 'Auto' };
  var darkQuery = window.matchMedia('(prefers-color-scheme: dark)');
  var activePref = root.getAttribute('data-theme-pref') || 'system';

  function applyTheme(pref) {
    var effective = pref === 'system' ? (darkQuery.matches ? 'dark' : 'light') : pref;
    root.setAttribute('data-theme', effective);
    root.setAttribute('data-theme-pref', pref);
    if (toggle) {
      toggle.querySelector('[data-theme-icon]').textContent = ICONS[pref];
      toggle.querySelector('[data-theme-label]').textContent = LABELS[pref];
      toggle.setAttribute('aria-label', 'Theme: ' + LABELS[pref] + '. Click to change.');
    }
    applyChartTheme();
    if (window.Chart && Chart.instances) {
      Object.keys(Chart.instances).forEach(function (id) { Chart.instances[id].update(); });
    }
  }

  if (toggle && PREFS.indexOf(activePref) !== -1) {
    applyTheme(activePref);
    darkQuery.addEventListener('change', function () {
      if (activePref === 'system') applyTheme('system');
    });
    toggle.addEventListener('click', function () {
      activePref = PREFS[(PREFS.indexOf(activePref) + 1) % PREFS.length];
      applyTheme(activePref);
      var body = new FormData();
      body.append('theme', activePref);
      fetch(toggle.dataset.saveUrl, {
        method: 'POST',
        body: body,
        credentials: 'same-origin',
        headers: { 'X-CSRFToken': csrfToken() }
      }).catch(function () { /* the theme still applies for this visit */ });
    });
  }

  // ── Ask before destructive actions (forms marked data-confirm) ──
  document.querySelectorAll('form[data-confirm]').forEach(function (form) {
    form.addEventListener('submit', function (event) {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  // ── Category list follows the selected record type ──
  // <select data-categories='{"sale": [...], "expense": [...]}' data-category-target="id-of-category-select">
  document.querySelectorAll('select[data-categories]').forEach(function (typeSelect) {
    var categories = JSON.parse(typeSelect.dataset.categories);
    var target = document.getElementById(typeSelect.dataset.categoryTarget);
    if (!target) return;
    typeSelect.addEventListener('change', function () {
      var current = target.value;
      target.replaceChildren();
      (categories[typeSelect.value] || []).forEach(function (name) {
        var option = document.createElement('option');
        option.value = name;
        option.textContent = name;
        option.selected = name === current;
        target.appendChild(option);
      });
    });
  });

  // ── Hide news thumbnails that fail to load ──
  document.querySelectorAll('img[data-hide-on-error]').forEach(function (img) {
    if (img.complete && img.naturalWidth === 0) img.hidden = true;
    img.addEventListener('error', function () { img.hidden = true; });
  });

  window.FinTrack = { cssVar: cssVar };
})();
