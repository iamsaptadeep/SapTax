// static/script.js  —  SapTax  ·  Liquid Glass Floating Action Bar
// ──────────────────────────────────────────────────────────────────

/* ════════════════════════════════════════════════════════════════
   0.  GLASS CSS  — injected immediately before DOM is ready
   ════════════════════════════════════════════════════════════════ */
(function injectGlassCSS() {
  const s = document.createElement('style');
  s.textContent = `

/* ── Root tokens ── */
:root {
  --gb   : rgba(255,255,255,0.22);
  --gbdr : rgba(255,255,255,0.60);
  --gsh  : 0 12px 40px rgba(0,80,255,0.15), 0 2px 8px rgba(0,0,0,0.08);
  --gbl  : blur(30px) saturate(190%) brightness(1.10);
  --sp   : cubic-bezier(0.34,1.56,0.64,1);
  --spt  : cubic-bezier(0.22,1.00,0.36,1);
  --sb   : max(env(safe-area-inset-bottom,0px),16px);
  --sl   : env(safe-area-inset-left,0px);
  --sr   : env(safe-area-inset-right,0px);
}

/* ── HUD fixed wrapper ── */
#taxGlassHUD {
  position      : fixed;
  bottom        : 0; left: 0; right: 0;
  z-index       : 990;
  display       : flex;
  flex-direction: column;
  align-items   : center;
  pointer-events: none;
  padding-bottom: var(--sb);
  padding-left  : var(--sl);
  padding-right : var(--sr);
}

/* ── Glass pill ── */
#glassPill {
  pointer-events         : all;
  width                  : calc(100% - 20px);
  max-width              : 500px;
  margin-bottom          : 10px;
  border-radius          : 26px;
  background             : var(--gb);
  -webkit-backdrop-filter: var(--gbl);
  backdrop-filter        : var(--gbl);
  border                 : 1.5px solid var(--gbdr);
  box-shadow             : var(--gsh);
  overflow               : hidden;
  position               : relative;
  transform              : translateY(140px) scale(0.94);
  opacity                : 0;
  transition             : transform 0.50s var(--sp),
                            opacity   0.30s ease,
                            border-radius 0.35s var(--spt);
  will-change            : transform, opacity;
}

/* Specular rim */
#glassPill::after {
  content      : '';
  position     : absolute;
  inset        : 0;
  border-radius: inherit;
  background   : linear-gradient(180deg,rgba(255,255,255,0.55) 0px,rgba(255,255,255,0) 2px);
  pointer-events: none;
  z-index      : 10;
}

/* Noise texture */
#glassPill::before {
  content         : '';
  position        : absolute;
  inset           : 0;
  border-radius   : inherit;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='200'%3E%3Cfilter id='n'%3E%3CfeTurbulence baseFrequency='0.75' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='200' height='200' filter='url(%23n)' opacity='0.028'/%3E%3C/svg%3E");
  pointer-events  : none;
  z-index         : 0;
}

#glassPill.visible { transform: translateY(0) scale(1); opacity: 1; }
#glassPill.has-results { border-radius: 22px; }

/* ── Summary strip (hidden until first calc) ── */
#glassSummary {
  display    : none;
  align-items: center;
  padding    : 13px 16px 0;
  gap        : 0;
  position   : relative;
  z-index    : 1;
  cursor     : pointer;
  -webkit-tap-highlight-color: transparent;
  user-select: none;
}
#glassSummary.show { display: flex; }
#glassSummary:active { opacity: 0.80; }

.gsr-block {
  flex          : 1;
  display       : flex;
  flex-direction: column;
  min-width     : 0;
  padding       : 0 8px;
}
.gsr-block:first-child { padding-left: 2px; }

.gsr-lbl {
  font-size     : 9px;
  font-weight   : 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color         : rgba(30,58,138,0.60);
  margin-bottom : 2px;
  white-space   : nowrap;
}

.gsr-amt {
  font-size           : 16px;
  font-weight         : 800;
  color               : #0f172a;
  line-height         : 1.15;
  white-space         : nowrap;
  overflow            : hidden;
  text-overflow       : ellipsis;
  font-variant-numeric: tabular-nums;
  transition          : color 0.35s ease;
}
.gsr-amt.winner { color: #059669; }
.gsr-amt.loser  { color: rgba(15,23,42,0.32); }

.gsr-div {
  width     : 1px;
  height    : 34px;
  background: rgba(30,58,138,0.11);
  flex-shrink:0;
  align-self: center;
}

.gsr-badge {
  display       : flex;
  flex-direction: column;
  align-items   : center;
  gap           : 2px;
  flex-shrink   : 0;
  padding       : 0 4px 0 10px;
}
.gsr-badge-lbl {
  font-size     : 8px;
  font-weight   : 700;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  color         : rgba(30,58,138,0.42);
}
.gsr-chip {
  background   : linear-gradient(135deg,#0088ff,#1E3A8A);
  color        : #fff;
  font-size    : 10px;
  font-weight  : 700;
  letter-spacing:0.05em;
  padding      : 3px 9px;
  border-radius: 20px;
  white-space  : nowrap;
  box-shadow   : 0 2px 8px rgba(0,136,255,0.30);
  transition   : background 0.4s ease;
}
.gsr-chip.old-win {
  background: linear-gradient(135deg,#7c3aed,#4f46e5);
  box-shadow: 0 2px 8px rgba(124,58,237,0.30);
}

.gsr-chevron {
  flex-shrink    : 0;
  width          : 22px; height: 22px;
  display        : flex;
  align-items    : center;
  justify-content: center;
  color          : rgba(30,58,138,0.38);
  transition     : transform 0.28s var(--spt);
  margin-left    : 2px;
}
.gsr-chevron svg { width: 11px; height: 11px; }
#glassPill.expanded .gsr-chevron { transform: rotate(180deg); }

/* ── Breakdown panel ── */
#glassBreakdown {
  max-height: 0;
  overflow  : hidden;
  opacity   : 0;
  transition: max-height 0.42s var(--spt), opacity 0.26s ease;
  position  : relative;
  z-index   : 1;
}
#glassPill.expanded #glassBreakdown { max-height: 460px; opacity: 1; }

#glassBreakdownInner {
  padding        : 4px 16px 12px;
  display        : flex;
  flex-direction : column;
}
.gbk-sep  { height:1px; background:rgba(30,58,138,0.08); margin:4px 0 8px; }
.gbk-head {
  font-size:9px; font-weight:800; letter-spacing:0.10em;
  text-transform:uppercase; color:rgba(30,58,138,0.48); margin-bottom:3px;
}
.gbk-row  {
  display:flex; justify-content:space-between; align-items:center;
  padding:3.5px 0; font-size:12.5px;
}
.gbk-row span:first-child { color:rgba(15,23,42,0.50); }
.gbk-row span:last-child  { font-weight:600; color:#0f172a; font-variant-numeric:tabular-nums; }
.gbk-row .green { color:#059669; }
.gbk-net {
  display:flex; justify-content:space-between; align-items:center;
  padding:8px 10px; border-radius:12px; margin-top:5px;
  font-size:13px; font-weight:700; font-variant-numeric:tabular-nums;
}
.gbk-net.pay    { background:rgba(0,136,255,0.08); color:#0f172a; }
.gbk-net.refund { background:rgba(5,150,105,0.09); color:#059669; }

/* ── Separator ── */
.glass-sep {
  height    : 1px;
  background: rgba(30,58,138,0.07);
  margin    : 8px 14px 0;
  display   : none;
}
.glass-sep.show { display: block; }

/* ── THREE action buttons ── */
#glassActions {
  display : flex;
  gap     : 8px;
  padding : 10px 12px 12px;
  position: relative;
  z-index : 1;
}

.gab {
  flex               : 1;
  min-height         : 46px;
  border-radius      : 16px;
  border             : none;
  cursor             : pointer;
  display            : flex;
  align-items        : center;
  justify-content    : center;
  gap                : 5px;
  font-size          : 12px;
  font-weight        : 700;
  letter-spacing     : 0.01em;
  white-space        : nowrap;
  -webkit-tap-highlight-color: transparent;
  touch-action       : manipulation;
  position           : relative;
  overflow           : hidden;
  transition         : transform 0.22s var(--sp), opacity 0.15s ease, box-shadow 0.2s ease;
  will-change        : transform;
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  backdrop-filter    : blur(20px) saturate(180%);
}
.gab:active  { transform:scale(0.91); opacity:0.84; }

/* specular rim on each button */
.gab::after {
  content      : '';
  position     : absolute; inset:0;
  border-radius: inherit;
  background   : linear-gradient(180deg,rgba(255,255,255,0.38) 0px,rgba(255,255,255,0) 2px);
  pointer-events: none;
}

/* Calculate — blue */
.gab-calc {
  background: linear-gradient(145deg,rgba(0,136,255,0.85),rgba(30,58,138,0.90));
  color     : #fff;
  box-shadow: 0 4px 16px rgba(0,136,255,0.28), inset 0 1px 0 rgba(255,255,255,0.20);
  border    : 1px solid rgba(0,136,255,0.30);
  flex      : 1.5;
}

/* Forecast — purple */
.gab-forecast {
  background: linear-gradient(145deg,rgba(124,58,237,0.78),rgba(79,70,229,0.84));
  color     : #fff;
  box-shadow: 0 4px 16px rgba(124,58,237,0.26), inset 0 1px 0 rgba(255,255,255,0.18);
  border    : 1px solid rgba(124,58,237,0.28);
  flex      : 1.3;
}

/* Reset — red glass */
.gab-reset {
  background: rgba(216, 216, 216, 0.11);
  color     : #f5f5f5;
  border    : 1.5px solid rgba(239,68,68,0.26);
  box-shadow: 0 2px 10px rgba(239,68,68,0.10);
  flex      : 0.8;
}
.gab-reset:active { background: rgba(239,68,68,0.20); }

/* Loading state */
.gab.loading { opacity:0.68; pointer-events:none; }

/* Ripple */
.gab-ripple {
  position      : absolute;
  border-radius : 50%;
  background    : rgba(255,255,255,0.32);
  transform     : scale(0) translate(-50%,-50%);
  transform-origin: 0 0;
  animation     : gabRipple 0.55s ease-out forwards;
  pointer-events: none;
}
@keyframes gabRipple { to { transform:scale(4) translate(-50%,-50%); opacity:0; } }

.gab svg { width:14px; height:14px; flex-shrink:0; }

@keyframes gabSpin { to { transform:rotate(360deg); } }
.gab-spinner {
  width:14px; height:14px;
  border:2px solid rgba(255,255,255,0.35);
  border-top:2px solid rgba(255,255,255,0.95);
  border-radius:50%;
  animation:gabSpin 0.65s linear infinite;
  flex-shrink:0;
}

/* Reset spinner (red) */
.gab-reset .gab-spinner {
  border:2px solid rgba(220,38,38,0.25);
  border-top:2px solid #dc2626;
}

/* ── Number pulse ── */
@keyframes gsrPulse {
  0%  { transform:scale(1); }
  42% { transform:scale(1.09); }
  100%{ transform:scale(1); }
}
.gsr-pulse { animation:gsrPulse 0.36s var(--sp) forwards; }

/* ── Body padding so content isn't hidden under pill ── */
body.saptax-hud            { padding-bottom: 92px; }
body.saptax-hud.has-summary{ padding-bottom:160px; }

/* ── Desktop: pill becomes sticky header inside right panel ── */
@media (min-width:769px) {
  #taxGlassHUD {
    position   : static;
    padding    : 0 0 12px;
    align-items: stretch;
    pointer-events: all;
  }
  #glassPill {
    transform    : none !important;
    opacity      : 1   !important;
    width        : 100%;
    max-width    : 100%;
    margin-bottom: 0;
    border-radius: 18px !important;
  }
  body.saptax-hud,
  body.saptax-hud.has-summary { padding-bottom: 0 !important; }
}

/* ── Dark mode ── */
@media (prefers-color-scheme:dark) {
  :root {
    --gb  : rgba(10,18,40,0.68);
    --gbdr: rgba(255,255,255,0.13);
    --gsh : 0 12px 40px rgba(0,0,0,0.55), 0 2px 8px rgba(0,0,0,0.40);
  }
  .gsr-amt               { color:#f1f5f9; }
  .gsr-amt.loser         { color:rgba(241,245,249,0.25); }
  .gsr-lbl,.gsr-badge-lbl{ color:rgba(148,163,184,0.65); }
  .gsr-div               { background:rgba(255,255,255,0.07); }
  .gsr-chevron           { color:rgba(148,163,184,0.42); }
  .gbk-head              { color:rgba(148,163,184,0.52); }
  .gbk-sep,.glass-sep    { background:rgba(255,255,255,0.07); }
  .gbk-row span:first-child{ color:rgba(148,163,184,0.62); }
  .gbk-row span:last-child { color:#e2e8f0; }
  .gbk-net.pay   { background:rgba(0,136,255,0.14); color:#e2e8f0; }
  .gbk-net.refund{ background:rgba(5,150,105,0.14); }
  .gab-reset     { background:rgba(239,68,68,0.15); border-color:rgba(239,68,68,0.28); }
}
  `;
  document.head.appendChild(s);
})();


/* ════════════════════════════════════════════════════════════════
   1.  DOMContentLoaded — build HUD, wire buttons, business logic
   ════════════════════════════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', () => {

  /* ─── i18n ─── */
  const i18n = {
    en: {
      recommendation   : 'RECOMMENDATION:',
      saveText         : 'Save ₹{{amount}} vs {{regime}} regime',
      netPayable       : 'Net Tax Payable',
      refundDue        : 'Refund Due',
      errorAge         : 'Please enter a valid age between 18 and 100.',
      errorIncome      : 'Total annual income must be greater than 0.',
      errorNegative    : '{{field}} cannot be negative.',
      forecastDuration : 'Project Duration:',
      deductionGrowth  : 'Deduction Growth:',
      inflationRate    : 'Inflation Rate:',
      realIncome       : 'Real Income Growth:',
      recommendedRegime: 'RECOMMENDED REGIME:',
      forecastAdvice   : 'Choosing the <strong>{{better}}</strong> regime over {{worse}} saves <strong>₹{{savings}}</strong> over {{years}} years'
    }
  };

  const fmt = n => '₹' + Math.abs(n).toLocaleString('en-IN');
  const neg = n => (n > 0 ? '−' : '') + fmt(n);

  function t(key, p = {}) {
    let tx = i18n.en[key] || key;
    for (const [k, v] of Object.entries(p)) tx = tx.replace(`{{${k}}}`, v);
    return tx;
  }

  /* ─── Toggle (year / regime) ─── */
  function setupToggle(sel) {
    document.querySelectorAll(sel).forEach(el => {
      el.setAttribute('role', 'button');
      el.setAttribute('aria-pressed', el.classList.contains('active') ? 'true' : 'false');
      el.addEventListener('click', () => {
        document.querySelectorAll(sel).forEach(i => {
          i.classList.remove('active'); i.setAttribute('aria-pressed','false');
        });
        el.classList.add('active'); el.setAttribute('aria-pressed','true');
      });
    });
  }
  setupToggle('.year-option');
  setupToggle('.regime-btn');

  /* ─── getValue ─── */
  function getValue(id) {
    const el = document.getElementById(id);
    return el ? parseFloat(el.value) || 0 : 0;
  }

  /* ════════════════════════════════════════════════════════════════
     2.  BUILD GLASS HUD
     ════════════════════════════════════════════════════════════════ */
  const hud = document.createElement('div');
  hud.id = 'taxGlassHUD';
  hud.setAttribute('aria-live', 'polite');
  hud.setAttribute('aria-label', 'Tax summary and actions');

  hud.innerHTML = `
    <div id="glassPill">

      <!-- Tax summary strip — shown after first calculation -->
      <div id="glassSummary" role="button" aria-expanded="false" tabindex="0"
           aria-label="Toggle detailed tax breakdown">
        <div class="gsr-block">
          <span class="gsr-lbl">Old Regime</span>
          <span class="gsr-amt" id="hudOld" data-raw="0">—</span>
        </div>
        <div class="gsr-div"></div>
        <div class="gsr-block">
          <span class="gsr-lbl">New Regime</span>
          <span class="gsr-amt" id="hudNew" data-raw="0">—</span>
        </div>
        <div class="gsr-badge">
          <span class="gsr-badge-lbl">Best</span>
          <span class="gsr-chip" id="hudChip">—</span>
        </div>
        <div class="gsr-chevron" aria-hidden="true">
          <svg viewBox="0 0 11 11" fill="none" stroke="currentColor"
               stroke-width="2.2" stroke-linecap="round">
            <polyline points="1.5,3.5 5.5,7.5 9.5,3.5"/>
          </svg>
        </div>
      </div>

      <!-- Full breakdown (expandable) -->
      <div id="glassBreakdown" aria-hidden="true">
        <div id="glassBreakdownInner">
          <div class="gbk-sep"></div>
          <div class="gbk-head">Old Regime</div>
          <div class="gbk-row"><span>Taxable Income</span><span id="bdOTI">—</span></div>
          <div class="gbk-row"><span>Deductions</span><span id="bdODed">—</span></div>
          <div class="gbk-row"><span>87A Rebate</span><span class="green" id="bdOReb">—</span></div>
          <div class="gbk-row"><span>Surcharge + Cess</span><span id="bdOSur">—</span></div>
          <div class="gbk-net pay" id="bdONet">
            <span id="bdONetL">Net Payable</span><span id="bdONetV">—</span>
          </div>
          <div class="gbk-head" style="margin-top:11px">New Regime</div>
          <div class="gbk-row"><span>Taxable Income</span><span id="bdNTI">—</span></div>
          <div class="gbk-row"><span>Deductions</span><span id="bdNDed">—</span></div>
          <div class="gbk-row"><span>87A Rebate</span><span class="green" id="bdNReb">—</span></div>
          <div class="gbk-row"><span>Surcharge + Cess</span><span id="bdNSur">—</span></div>
          <div class="gbk-net pay" id="bdNNet">
            <span id="bdNNetL">Net Payable</span><span id="bdNNetV">—</span>
          </div>
        </div>
      </div>

      <!-- Thin separator shown after first calc -->
      <div class="glass-sep" id="glassSep"></div>

      <!-- Three action buttons — always visible -->
      <div id="glassActions">

        <button class="gab gab-forecast" id="gabForecast" aria-label="Open forecast">
          <svg viewBox="0 0 16 16" fill="none" stroke="currentColor"
               stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="1,13 5,8 8,10 12,4 15,6"/>
            <line x1="12" y1="1" x2="12" y2="4"/>
            <line x1="12" y1="4" x2="15" y2="4"/>
          </svg>
          <span>Forecast</span>
        </button>

        <button class="gab gab-calc" id="gabCalc" aria-label="Calculate tax">
          <svg viewBox="0 0 16 16" fill="none" stroke="currentColor"
               stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
            <rect x="2" y="1" width="12" height="14" rx="2"/>
            <line x1="5" y1="5"  x2="11" y2="5"/>
            <line x1="5" y1="8"  x2="11" y2="8"/>
            <line x1="5" y1="11" x2="8"  y2="11"/>
          </svg>
          <span>Calculate</span>
        </button>

        

        <button class="gab gab-reset" id="gabReset" aria-label="Reset all fields">
          <svg viewBox="0 0 16 16" fill="none" stroke="currentColor"
               stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
            <path d="M2.5 8a5.5 5.5 0 1 0 1.2-3.4"/>
            <polyline points="1,3.2 2.5,5.5 4.8,4"/>
          </svg>
          <span>Reset</span>
        </button>

      </div>
    </div>
  `;

  /* ── Insert into DOM ──
     Mobile : append to <body> (position:fixed floats at bottom)
     Desktop: inserted into right panel as sticky card              */
  document.body.appendChild(hud);
  document.body.classList.add('saptax-hud');

  function placeHUD() {
    const rightPanel = document.getElementById('resultsContainer');
    if (window.innerWidth >= 769 && rightPanel) {
      if (!rightPanel.contains(hud)) rightPanel.insertBefore(hud, rightPanel.firstChild);
    } else {
      if (!document.body.contains(hud)) document.body.appendChild(hud);
    }
  }
  placeHUD();
  window.addEventListener('resize', placeHUD);

  /* Animate pill in */
  requestAnimationFrame(() => requestAnimationFrame(() =>
    document.getElementById('glassPill').classList.add('visible')
  ));

  /* ─── Expand / collapse ─── */
  let isExpanded = false;
  let hasResults = false;

  const pill      = document.getElementById('glassPill');
  const summary   = document.getElementById('glassSummary');
  const breakdown = document.getElementById('glassBreakdown');
  const glassSep  = document.getElementById('glassSep');

  summary.addEventListener('click', () => {
    if (!hasResults) return;
    isExpanded = !isExpanded;
    pill.classList.toggle('expanded', isExpanded);
    summary.setAttribute('aria-expanded', String(isExpanded));
    breakdown.setAttribute('aria-hidden', String(!isExpanded));
  });
  summary.addEventListener('keydown', e => {
    if ((e.key === 'Enter' || e.key === ' ') && hasResults) { e.preventDefault(); summary.click(); }
  });

  /* ════════════════════════════════════════════════════════════════
     3.  SCROLL TO RESULTS
     Fires after both Calculate and Forecast responses land.
     Accounts for sticky header + floating pill height on mobile.
     ════════════════════════════════════════════════════════════════ */
  function scrollToResults() {
    // Target: the results container (right panel); fall back to #result div
    const target = document.getElementById('resultsContainer')
                || document.getElementById('result')
                || document.querySelector('.right');
    if (!target) return;

    setTimeout(() => {
      const top      = target.getBoundingClientRect().top + window.pageYOffset - 12;
      window.scrollTo({ top: Math.max(0, top), behavior: 'smooth' });
    }, 80); // slight delay so DOM has painted
  }

  /* ════════════════════════════════════════════════════════════════
     4.  RIPPLE + HAPTIC
     ════════════════════════════════════════════════════════════════ */
  function ripple(btn, e) {
    const r    = document.createElement('div');
    r.className = 'gab-ripple';
    const rect = btn.getBoundingClientRect();
    const x    = (e.clientX != null ? e.clientX : rect.left + rect.width  / 2) - rect.left;
    const y    = (e.clientY != null ? e.clientY : rect.top  + rect.height / 2) - rect.top;
    r.style.cssText = `left:${x}px;top:${y}px;width:${rect.width}px;height:${rect.width}px`;
    btn.appendChild(r);
    r.addEventListener('animationend', () => r.remove(), { once: true });
  }

  function haptic(ms = 8) { if (navigator.vibrate) navigator.vibrate(ms); }

  /* ════════════════════════════════════════════════════════════════
     5.  LOADING STATE on glass buttons
     ════════════════════════════════════════════════════════════════ */
  function setGabLoading(id, loading, label) {
    const btn = document.getElementById(id);
    if (!btn) return;
    if (loading) {
      btn._origHTML = btn.innerHTML;
      btn.innerHTML = `<div class="gab-spinner"></div><span>${label}</span>`;
      btn.classList.add('loading');
      btn.disabled = true;
    } else {
      if (btn._origHTML) btn.innerHTML = btn._origHTML;
      btn.classList.remove('loading');
      btn.disabled = false;
    }
  }

  /* Sync the original in-form Calculate button */
  function syncFormCalcBtn(loading) {
    const b = document.getElementById('calculateBtn');
    if (!b) return;
    b.disabled    = loading;
    b.textContent = loading ? 'Calculating…' : 'Calculate Tax';
  }

  /* ════════════════════════════════════════════════════════════════
     6.  VALIDATE
     ════════════════════════════════════════════════════════════════ */
  const INCOME_IDS = ['salary','house_property','business','other_sources',
                      'stcg_111a','ltcg_112a','ltcg_other','capital_gains'];
  const totalIncome = () => INCOME_IDS.reduce((s, id) => s + getValue(id), 0);

  function formError(msg, fieldId) {
    const box = document.getElementById('formError');
    if (!box) { alert(msg); return; }
    box.textContent = msg;
    box.hidden = false;
    const field = fieldId && document.getElementById(fieldId);
    if (field) {
      const det = field.closest('details'); if (det) det.open = true;
      field.setAttribute('aria-invalid', 'true');
      field.scrollIntoView({ behavior: 'smooth', block: 'center' });
      setTimeout(() => field.focus({ preventScroll: true }), 350);
    } else {
      box.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }
  function clearFormError() {
    const box = document.getElementById('formError');
    if (box) { box.hidden = true; box.textContent = ''; }
    document.querySelectorAll('[aria-invalid="true"]').forEach(el => el.removeAttribute('aria-invalid'));
  }
  document.getElementById('taxForm').addEventListener('input', clearFormError);

  function validate() {
    clearFormError();
    const age = getValue('age');
    if (!(age >= 18 && age <= 100)) { formError(t('errorAge'), 'age'); return false; }
    if (totalIncome() <= 0)         { formError(t('errorIncome'), 'salary'); return false; }
    for (const id of INCOME_IDS.concat(['tds_paid','advance_tax_paid','section_80C','section_80D',
                                        'section_80D_parents','section_24b','hra','lta'])) {
      if (id === 'house_property') continue;          // a loss may be negative
      if (getValue(id) < 0) {
        const lbl = document.querySelector(`label[for="${id}"]`);
        formError(t('errorNegative', { field: lbl ? lbl.textContent.split(/[:(]/)[0].trim() : id }), id);
        return false;
      }
    }
    return true;
  }

  /* ════════════════════════════════════════════════════════════════
     7.  OPEN / CLOSE FORECAST MODAL
     ════════════════════════════════════════════════════════════════ */
  function openForecastModal() {
    const baseIncome = totalIncome();
    const modal = document.getElementById('forecastModal');
    document.getElementById('expected_income').value = baseIncome;
    modal.style.display = 'flex';
    modal.setAttribute('aria-hidden','false');
    setTimeout(() => document.getElementById('expected_income').focus(), 80);
  }

  function closeForecastModal() {
    const m = document.getElementById('forecastModal');
    m.style.display = 'none';
    m.setAttribute('aria-hidden','true');
  }

  document.getElementById('cancelForecastBtn').addEventListener('click', closeForecastModal);
  window.addEventListener('click',   e => { if (e.target.id === 'forecastModal') closeForecastModal(); });
  window.addEventListener('keydown', e => {
    if (e.key === 'Escape' && document.getElementById('forecastModal').style.display === 'flex')
      closeForecastModal();
  });

  document.getElementById('startForecastBtn').addEventListener('click', () => {
    closeForecastModal();
    calculateTax(true);
  });

  /* ════════════════════════════════════════════════════════════════
     8.  WIRE ALL BUTTONS
     Glass buttons  → main interactions on mobile
     Form buttons   → still work (desktop / keyboard users)
     ════════════════════════════════════════════════════════════════ */

  /* Calculate */
  document.getElementById('gabCalc').addEventListener('click', e => {
    ripple(e.currentTarget, e); haptic(6); calculateTax(false);
  });
  document.getElementById('calculateBtn').addEventListener('click', () => calculateTax(false));

  /* Forecast */
  document.getElementById('gabForecast').addEventListener('click', e => {
    ripple(e.currentTarget, e); haptic(6); openForecastModal();
  });
  document.getElementById('forecastBtn').addEventListener('click', openForecastModal);

  /* Reset */
  document.getElementById('gabReset').addEventListener('click', e => {
    ripple(e.currentTarget, e); haptic(14); doReset();
  });
  // Also catch the original in-form reset button (onclick="window.location.reload()")
  // Override it so we do a soft reset instead of full reload
  document.querySelectorAll('#taxForm button[onclick*="reload"]').forEach(b => {
    b.removeAttribute('onclick');
    b.addEventListener('click', doReset);
  });

  /* ════════════════════════════════════════════════════════════════
     9.  RESET
     ════════════════════════════════════════════════════════════════ */
  let compareChart  = null;
  let forecastChart = null;

  function doReset() {
    const form = document.getElementById('taxForm');
    if (form) form.reset();
    // Restore standard deduction checkbox (form.reset clears it)
    const sd = document.getElementById('standard_deduction');
    if (sd) sd.checked = true;

    // Restore year / regime active states (form.reset won't touch these divs)
    document.querySelectorAll('.year-option').forEach((el, i) => {
      el.classList.toggle('active', i === 0);
      el.setAttribute('aria-pressed', i === 0 ? 'true' : 'false');
    });
    document.querySelectorAll('.regime-btn').forEach((el, i) => {
      el.classList.toggle('active', i === 0);
      el.setAttribute('aria-pressed', i === 0 ? 'true' : 'false');
    });

    // Clear results
    const res = document.getElementById('result');
    const fcs = document.getElementById('forecastSummary');
    if (res) res.innerHTML = '<p class="empty-state">Enter your income and tap <strong>Calculate</strong> to compare the old and new regimes.</p>';
    if (fcs) fcs.innerHTML = '';
    clearFormError();
    document.querySelectorAll('canvas[data-drawn]').forEach(c => c.removeAttribute('data-drawn'));
    if (compareChart)  { compareChart.destroy();  compareChart  = null; }
    if (forecastChart) { forecastChart.destroy(); forecastChart = null; }
    ['compareChart','forecastChart'].forEach(id => {
      const cv = document.getElementById(id);
      if (cv) cv.getContext('2d').clearRect(0, 0, cv.width, cv.height);
    });

    // Reset HUD
    hasResults = false; isExpanded = false;
    pill.classList.remove('has-results','expanded');
    summary.classList.remove('show');
    summary.setAttribute('aria-expanded','false');
    breakdown.setAttribute('aria-hidden','true');
    glassSep.classList.remove('show');
    document.body.classList.remove('has-summary');

    const hudOld = document.getElementById('hudOld');
    const hudNew = document.getElementById('hudNew');
    hudOld.textContent = '—'; hudOld.dataset.raw = '0'; hudOld.className = 'gsr-amt';
    hudNew.textContent = '—'; hudNew.dataset.raw = '0'; hudNew.className = 'gsr-amt';
    const chip = document.getElementById('hudChip');
    chip.textContent = '—'; chip.className = 'gsr-chip';

    window.scrollTo({ top: 0, behavior: 'smooth' });
    if (window.matchMedia('(pointer: fine)').matches)
      setTimeout(() => { const a = document.getElementById('age'); if (a) a.focus(); }, 300);
  }

  /* ════════════════════════════════════════════════════════════════
     10.  ANIMATED NUMBER COUNTER
     ════════════════════════════════════════════════════════════════ */
  function animCount(el, target) {
    const from  = parseFloat(el.dataset.raw || '0') || 0;
    const dur   = 520;
    const t0    = performance.now();
    function tick(now) {
      const p  = Math.min((now - t0) / dur, 1);
      const ep = 1 - Math.pow(2, -10 * p);  // ease-out expo
      const v  = Math.round(from + (target - from) * ep);
      el.textContent = '₹' + v.toLocaleString('en-IN');
      if (p < 1) requestAnimationFrame(tick);
      else { el.textContent = '₹' + target.toLocaleString('en-IN'); el.dataset.raw = target; }
    }
    requestAnimationFrame(tick);
  }

  /* ════════════════════════════════════════════════════════════════
     11.  UPDATE HUD DISPLAY
     ════════════════════════════════════════════════════════════════ */
  function updateHUD(data) {
    const od = data.old, nd = data.new, rec = data.recommended;

    hasResults = true;
    pill.classList.add('has-results');
    summary.classList.add('show');
    glassSep.classList.add('show');
    document.body.classList.add('has-summary');

    // Animate numbers
    const oEl = document.getElementById('hudOld');
    const nEl = document.getElementById('hudNew');
    oEl.classList.remove('gsr-pulse'); void oEl.offsetWidth;
    nEl.classList.remove('gsr-pulse'); void nEl.offsetWidth;
    animCount(oEl, od.final_tax);
    animCount(nEl, nd.final_tax);
    oEl.className = 'gsr-amt gsr-pulse' + (rec === 'old' ? ' winner' : ' loser');
    nEl.className = 'gsr-amt gsr-pulse' + (rec === 'new' ? ' winner' : ' loser');

    // Badge
    const chip = document.getElementById('hudChip');
    chip.textContent = rec.toUpperCase();
    chip.className   = 'gsr-chip' + (rec === 'old' ? ' old-win' : '');

    // Breakdown — old
    document.getElementById('bdOTI').textContent  = fmt(od.taxable_income);
    document.getElementById('bdODed').textContent = fmt(od.deductions_allowed);
    document.getElementById('bdOReb').textContent = od.rebate > 0 ? '−' + fmt(od.rebate) : '₹0';
    document.getElementById('bdOSur').textContent = fmt(od.surcharge + od.cess);
    setNet('bdONet','bdONetL','bdONetV', od.net_payable);

    // Breakdown — new
    document.getElementById('bdNTI').textContent  = fmt(nd.taxable_income);
    document.getElementById('bdNDed').textContent = fmt(nd.deductions_allowed);
    document.getElementById('bdNReb').textContent = nd.rebate > 0 ? '−' + fmt(nd.rebate) : '₹0';
    document.getElementById('bdNSur').textContent = fmt(nd.surcharge + nd.cess);
    setNet('bdNNet','bdNNetL','bdNNetV', nd.net_payable);
  }

  function setNet(rowId, lblId, valId, net) {
    document.getElementById(rowId).className   = 'gbk-net ' + (net >= 0 ? 'pay' : 'refund');
    document.getElementById(lblId).textContent = net >= 0 ? 'Net Payable' : 'Refund Due';
    document.getElementById(valId).textContent = fmt(net);
  }

  /* ════════════════════════════════════════════════════════════════
     12.  CORE: calculateTax
     ════════════════════════════════════════════════════════════════ */
  function calculateTax(isForecast = false) {
    if (!validate()) return;

    setGabLoading('gabCalc', true, 'Calculating…');
    syncFormCalcBtn(true);
    if (isForecast) setGabLoading('gabForecast', true, 'Forecasting…');

    const financial_year = document.querySelector('.year-option.active')?.dataset.year || '2026-27';
    const regimeToggle   = document.querySelector('.regime-btn.active')?.dataset.regime || 'both';
    const age            = parseInt(getValue('age'), 10);

    const income = {};
    INCOME_IDS.forEach(id => { income[id] = getValue(id); });
    const exemptions = { hra:getValue('hra'), lta:getValue('lta'), other:getValue('other_exemptions') };
    const deductions = {
      standard:document.getElementById('standard_deduction').checked,
      section_80C:getValue('section_80C'), section_80D:getValue('section_80D'),
      section_80D_parents:getValue('section_80D_parents'),
      parents_senior:document.getElementById('parents_senior').checked,
      employer_govt:document.getElementById('employer_govt').checked,
      section_80E:getValue('section_80E'), section_24b:getValue('section_24b'),
      section_80eea:getValue('section_80eea'), section_80CCD_1B:getValue('section_80CCD_1B'),
      section_80CCD_2:getValue('section_80CCD_2'), section_80G:getValue('section_80G'),
      savings_interest:getValue('savings_interest')
    };
    const tdsPaid    = getValue('tds_paid');
    const advancePaid= getValue('advance_tax_paid');

    fetch('/calculate', {
      method : 'POST',
      headers: { 'Content-Type':'application/json' },
      body   : JSON.stringify({ financial_year, age, income, exemptions, deductions,
                                 tds_paid:tdsPaid, advance_tax_paid:advancePaid })
    })
    .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(data => {
      if (data.error) { showError(data.error); return; }

      renderResults(data, regimeToggle);
      updateCompareChart(data, regimeToggle);
      updateHUD(data);

      // ← Scroll to results panel every time
      scrollToResults();

      if (isForecast) {
        const base = Object.values(income).reduce((a,b) => a+b, 0);
        let exp    = getValue('expected_income'); if (exp <= 0) exp = base;
        let years  = getValue('forecast_years');  if (years <= 0) years = 5;
        runForecast({ financial_year, base_income:base, expected_income:exp, years,
                      deduction_cagr:getValue('forecast_deduction_cagr')||0,
                      inflation:getValue('forecast_inflation')||0,
                      age, deductions, exemptions, tds_paid:tdsPaid, advance_tax_paid:advancePaid });
      }
    })
    .catch(err => { console.error(err); showError('An error occurred. Please try again.'); })
    .finally(() => {
      setGabLoading('gabCalc', false);
      syncFormCalcBtn(false);
      if (isForecast) setGabLoading('gabForecast', false);
    });
  }

  /* ════════════════════════════════════════════════════════════════
     13.  RENDER HELPERS
     ════════════════════════════════════════════════════════════════ */
  function showError(msg) {
    const c = document.getElementById('result');
    c.innerHTML = window.DOMPurify
      ? DOMPurify.sanitize(`<div class="error">${msg}</div>`)
      : `<div class="error">${msg}</div>`;
  }

  function renderResults(data, regimeToggle) {
    const c = document.getElementById('result');
    c.innerHTML = '';
    if (data.recommended) {
      const rec = data.recommended, other = rec === 'old' ? 'new' : 'old';
      const sav = Math.abs(data[rec].final_tax - data[other].final_tax);
      c.innerHTML = `
        <div class="recommendation-banner">
          <strong>${t('recommendation')}</strong>
          <span class="highlight">${rec.toUpperCase()} REGIME</span>
          <div>${t('saveText',{amount:sav.toLocaleString('en-IN'),regime:other})}</div>
        </div>`;
    }
    ['old','new'].forEach(r => {
      if (regimeToggle !== 'both' && regimeToggle !== r) return;
      c.appendChild(buildCard(r, data[r], data.recommended === r));
    });
  }

  function buildCard(reg, d, rec) {
    const div = document.createElement('div');
    div.className = `result-card${rec ? ' recommended' : ''}`;
    const lbl = d.net_payable >= 0 ? t('netPayable') : t('refundDue');
    const cls = d.net_payable >= 0 ? 'net-payable' : 'refund-due';
    const cgRow = d.tax_on_capital_gains > 0
      ? `<div class="breakdown-row cg"><span>Tax on capital gains</span><span>${fmt(d.tax_on_capital_gains)}</span></div>` : '';
    const surRow = d.surcharge > 0
      ? `<div class="breakdown-row"><span>Surcharge</span><span>${fmt(d.surcharge)}</span></div>` : '';
    const mr = d.marginal_relief_rebate ? ' <small>(marginal relief)</small>' : '';
    div.innerHTML = `
      <h3>${reg.toUpperCase()} REGIME</h3>
      <div class="compact-breakdown">
        <div class="breakdown-column">
          <div class="breakdown-row"><span>Gross Income</span><span>${fmt(d.gross_income)}</span></div>
          <div class="breakdown-row"><span>Deductions</span><span>${neg(d.deductions_allowed)}</span></div>
          <div class="breakdown-row"><span><strong>Taxable Income</strong></span><span><strong>${fmt(d.taxable_income)}</strong></span></div>
        </div>
        <div class="breakdown-column">
          <div class="breakdown-row"><span>Tax on income (slabs)</span><span>${fmt(d.tax_on_normal_income)}</span></div>
          ${cgRow}
          <div class="breakdown-row"><span>Rebate 87A${mr}</span><span>${neg(d.rebate)}</span></div>
          ${surRow}
          <div class="breakdown-row"><span>Cess (4%)</span><span>${fmt(d.cess)}</span></div>
          <div class="breakdown-row"><span><strong>Total Tax</strong></span><span><strong>${fmt(d.final_tax)}</strong></span></div>
          <div class="breakdown-row"><span>TDS + Advance tax</span><span>${neg(d.tds_paid + d.advance_tax_paid)}</span></div>
        </div>
      </div>
      <div class="net-payable-row ${cls}">
        <span>${lbl}</span><span>${fmt(Math.abs(d.net_payable))}</span>
      </div>`;
    return div;
  }

  function updateCompareChart(data, regimeToggle) {
    const ctx = document.getElementById('compareChart').getContext('2d');
    if (compareChart) compareChart.destroy();
    const labels = [], vals = [], cols = [];
    if (regimeToggle !== 'new') { labels.push('Old Regime'); vals.push(data.old.final_tax); cols.push('#007AFF'); }
    if (regimeToggle !== 'old') { labels.push('New Regime'); vals.push(data.new.final_tax); cols.push('#34C759'); }
    ctx.canvas.setAttribute('data-drawn', '');
    compareChart = new Chart(ctx, {
      type:'bar',
      data:{ labels, datasets:[{ label:'Tax (₹)', data:vals, backgroundColor:cols, borderRadius:8, borderWidth:0 }] },
      options:{
        responsive:true, maintainAspectRatio:false,
        plugins:{ legend:{display:false}, tooltip:{ callbacks:{ label:c=>fmt(c.raw) } } },
        scales:{ y:{ beginAtZero:true, grid:{display:false}, ticks:{callback:v=>fmt(v)} }, x:{grid:{display:false}} }
      }
    });
  }

  /* ════════════════════════════════════════════════════════════════
     14.  FORECAST
     ════════════════════════════════════════════════════════════════ */
  function runForecast(params) {
    fetch('/forecast', {
      method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(params)
    })
    .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(data => {
      showForecastChart(data, params);
      scrollToResults(); // scroll again so forecast chart is in view
    })
    .catch(() => showError('Forecast failed. Please try again.'));
  }

  function showForecastChart(data, params) {
    const labels  = data.map(d => 'Year ' + d.year);
    const oldTax  = data.map(d => d.old.tax);
    const newTax  = data.map(d => d.new.tax);
    const realInc = data.map((d,i) => d.income / Math.pow(1 + params.inflation/100, i));
    const ctx = document.getElementById('forecastChart').getContext('2d');
    if (forecastChart) forecastChart.destroy();
    ctx.canvas.setAttribute('data-drawn', '');
    forecastChart = new Chart(ctx, {
      type:'line',
      data:{ labels, datasets:[
        { label:'Old Regime Tax', data:oldTax,  borderColor:'#007AFF', backgroundColor:'rgba(0,122,255,0.10)', tension:0.3, fill:true },
        { label:'New Regime Tax', data:newTax,  borderColor:'#34C759', backgroundColor:'rgba(52,199,89,0.10)',  tension:0.3, fill:true },
        { label:'Real Income',   data:realInc, borderColor:'#6622AA', borderDash:[5,5], backgroundColor:'transparent', tension:0.3, yAxisID:'y1' }
      ]},
      options:{
        responsive:true, maintainAspectRatio:false, interaction:{mode:'index'},
        scales:{
          y : { type:'linear', position:'left',  title:{text:'Tax Amount (₹)',display:true}, grid:{display:true},          ticks:{callback:fmt} },
          y1: { type:'linear', position:'right', title:{text:'Income (₹)',display:true},     grid:{drawOnChartArea:false},  ticks:{callback:fmt} },
          x : { grid:{display:false} }
        },
        plugins:{ tooltip:{ callbacks:{ label:c=>`${c.dataset.label}: ${fmt(c.raw)}` } } }
      }
    });
    generateForecastSummary(data, params);
  }

  function generateForecastSummary(data, params) {
    let sumOld = 0, sumNew = 0;
    data.forEach(y => { sumOld += y.old.tax; sumNew += y.new.tax; });
    const savings = Math.abs(sumOld - sumNew);
    const better  = sumOld < sumNew ? 'OLD' : 'NEW';
    const worse   = sumOld < sumNew ? 'NEW' : 'OLD';
    const nominal = params.base_income > 0 && params.years > 0
      ? Math.pow(params.expected_income / params.base_income, 1/params.years) - 1 : 0;
    const realG   = (1+nominal)/(1+params.inflation/100) - 1;

    document.getElementById('forecastSummary').innerHTML = `
      <div class="forecast-summary-card">
        <h3>FORECAST ANALYSIS</h3>
        <div class="summary-row"><span>${t('forecastDuration')}</span><span>${params.years} years</span></div>
        <div class="summary-row"><span>Starting Income:</span><span>${fmt(params.base_income)}</span></div>
        <div class="summary-row"><span>Target Income:</span><span>${fmt(params.expected_income)}</span></div>
        <div class="summary-row"><span>${t('deductionGrowth')}</span><span>${params.deduction_cagr}%</span></div>
        <div class="summary-row"><span>${t('inflationRate')}</span><span>${params.inflation}%</span></div>
        <div class="summary-row"><span>${t('realIncome')}</span><span>${(realG*100).toFixed(1)}%</span></div>
        <div class="summary-row highlight"><span>${t('recommendedRegime')}</span><span>${better}</span></div>
        <div class="summary-advice">${t('forecastAdvice',{better,worse,savings:savings.toLocaleString('en-IN'),years:params.years})}</div>
      </div>`;
  }

}); // end DOMContentLoaded

