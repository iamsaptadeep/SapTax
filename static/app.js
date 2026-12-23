/**
 * app.js — SapTax app shell
 *  • Bottom-nav routing between the three views (/ · /ai · /help) with real
 *    URLs, back/forward support and per-view scroll memory.
 *  • On-screen keyboard detection (body.kb-open) so the floating bars get out
 *    of the way while typing, plus visual-viewport sizing for the chat view.
 * Loaded synchronously at the end of <body>; no dependencies.
 */
(function () {
  'use strict';

  var VIEWS = {
    calc: { path: '/',     title: 'SapTax — Smart Income Tax Calculator (TDS & Forecast)' },
    ai:   { path: '/ai',   title: 'SapTax AI – Indian Income Tax Assistant' },
    help: { path: '/help', title: 'How to Use SapTax – User Guide' }
  };
  var body = document.body;
  var scrollMemory = {};

  function viewFromPath(path) {
    if (/^\/ai\/?$/.test(path)) return 'ai';
    if (/^\/help\/?$/.test(path)) return 'help';
    return 'calc';
  }

  function currentView() { return body.getAttribute('data-view') || 'calc'; }

  function markNav(view) {
    document.querySelectorAll('.bn-item').forEach(function (a) {
      var on = a.getAttribute('data-nav') === view;
      a.classList.toggle('active', on);
      if (on) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
  }

  function show(view, opts) {
    opts = opts || {};
    if (!VIEWS[view]) view = 'calc';
    var prev = currentView();
    if (prev !== view) scrollMemory[prev] = window.pageYOffset;

    body.setAttribute('data-view', view);
    document.title = VIEWS[view].title;
    markNav(view);

    var section = document.getElementById('view-' + view);
    if (section && prev !== view) {
      section.classList.remove('is-entering');
      void section.offsetWidth;
      section.classList.add('is-entering');
    }

    if (opts.push && location.pathname !== VIEWS[view].path) {
      history.pushState({ view: view }, '', VIEWS[view].path);
    }

    if (view !== 'ai') {
      window.scrollTo(0, scrollMemory[view] || 0);
    }
    document.dispatchEvent(new CustomEvent('saptax:view', { detail: { view: view, previous: prev } }));
    if (typeof window.gtag === 'function') {
      window.gtag('event', 'page_view', { page_path: VIEWS[view].path, page_title: VIEWS[view].title });
    }
  }

  // Nav clicks (and any [data-nav] button elsewhere, e.g. in "How to use")
  document.addEventListener('click', function (e) {
    var el = e.target.closest ? e.target.closest('[data-nav]') : null;
    if (!el) return;
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.button === 1) return;   // let new-tab clicks through
    e.preventDefault();
    var view = el.getAttribute('data-nav');
    if (view === currentView() && view !== 'ai') {
      window.scrollTo({ top: 0, behavior: 'smooth' });   // re-tap = scroll to top
      return;
    }
    show(view, { push: true });
  });

  window.addEventListener('popstate', function () {
    show(viewFromPath(location.pathname));
  });

  window.SapTaxApp = { show: function (v) { show(v, { push: true }); }, current: currentView };

  /* ── Keyboard + visual viewport ─────────────────────────────────────── */
  var vv = window.visualViewport;
  var baseHeight = window.innerHeight;

  function isTextField(el) {
    if (!el) return false;
    var tag = el.tagName;
    if (tag === 'TEXTAREA' || tag === 'SELECT') return true;
    if (tag !== 'INPUT') return false;
    return !/^(checkbox|radio|button|submit|reset|range|color|file)$/i.test(el.type);
  }

  function updateViewport() {
    var h = vv ? vv.height : window.innerHeight;
    var top = vv ? vv.offsetTop : 0;
    body.style.setProperty('--vv-h', h + 'px');
    body.style.setProperty('--vv-top', top + 'px');
    if (!isTextField(document.activeElement)) baseHeight = Math.max(baseHeight, window.innerHeight, h);
    // Keyboard counts as open only when the visible area really shrank. Phones can
    // close the keyboard (back / hide key) while the field keeps focus, and the
    // Calculate bar must come back then.
    var keyboardUp = isTextField(document.activeElement) && baseHeight - h > 150;
    body.classList.toggle('kb-open', keyboardUp && window.innerWidth <= 768);
  }

  if (vv) {
    vv.addEventListener('resize', updateViewport);
    vv.addEventListener('scroll', updateViewport);
  }
  window.addEventListener('resize', function () {
    if (!isTextField(document.activeElement)) baseHeight = window.innerHeight;
    updateViewport();
  });
  window.addEventListener('orientationchange', function () {
    setTimeout(function () { baseHeight = window.innerHeight; updateViewport(); }, 300);
  });
  document.addEventListener('focusin', function () { setTimeout(updateViewport, 50); });
  document.addEventListener('focusout', function () { setTimeout(updateViewport, 50); });

  /* ── Numeric keypad on phones for all money fields ──────────────────── */
  document.querySelectorAll('input[type="number"]').forEach(function (el) {
    if (!el.hasAttribute('inputmode')) {
      el.setAttribute('inputmode', el.id === 'house_property' ? 'text' : 'decimal');
    }
  });

  /* ── Initial state ──────────────────────────────────────────────────── */
  var initial = body.getAttribute('data-view') || viewFromPath(location.pathname);
  history.replaceState({ view: initial }, '', location.href);
  markNav(initial);
  document.title = VIEWS[initial] ? VIEWS[initial].title : document.title;
  updateViewport();
})();
