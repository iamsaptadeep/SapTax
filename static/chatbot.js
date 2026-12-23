/**
 * chatbot.js — SapTax AI Chat Widget
 * Handles open/close, messaging, markdown rendering, and quick chips.
 * No external dependencies — vanilla JS only.
 */

(function () {
  'use strict';

  /* ── Quick suggestion chips ── */
  const CHIPS = [
    '🧮 Tax on 18 lakh salary',
    '⚖️ Old vs New regime?',
    '📊 Slab rates FY 2026-27',
    '🆓 How much income is tax-free?',
    '💡 Tax-saving tips 2026-27',
    '📅 Last date to file ITR',
    '📝 Which ITR form should I file?',
    '🔗 Link PAN with Aadhaar',
    '💸 Check refund status',
    '🪙 Is crypto taxable?',
  ];

  /* ── Welcome message ── */
  const WELCOME_MSG =
    '👋 **Namaste!** I am **SapTax AI** — your Indian tax assistant.\n\n' +
    'Ask me anything about:\n' +
    '• Tax slabs, deductions & rebates\n' +
    '• Old vs New regime comparison\n' +
    '• TDS, ITR filing, advance tax\n' +
    '• How to legally save more tax 💡\n' +
    '• Quick estimates: *"tax on 18 lakh salary"*\n\n' +
    'Tap a suggestion below or type your question!';

  /* ── State ── */
  let isOpen = false;
  let isTyping = false;
  let welcomeShown = false;
  // Embedded mode: rendered inside the "SapTax AI" tab instead of a floating popup
  const mountEl = document.getElementById('saptax-ai-mount');
  const embedded = !!mountEl;

  /* ── DOM refs (populated on init) ── */
  let panel, messagesEl, inputEl, sendBtn, chipsEl, triggerBtn;

  /* =========================================================
     MARKDOWN → HTML (lightweight inline renderer)
     ========================================================= */
  function renderMarkdown(text) {
    // Escape HTML first
    let html = text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');

    // Tables: | head | head | \n |---|---| \n | cell | cell |
    html = html.replace(
      /(\|[^\n]+\|\n)(\|[-:| ]+\|\n)((?:\|[^\n]+\|\n?)*)/g,
      function (match, header, separator, rows) {
        const parseRow = (row) =>
          row
            .trim()
            .replace(/^\||\|$/g, '')
            .split('|')
            .map((c) => c.trim());

        const headerCells = parseRow(header)
          .map((c) => `<th>${c}</th>`)
          .join('');
        const bodyRows = rows
          .trim()
          .split('\n')
          .filter(Boolean)
          .map((row) => {
            const cells = parseRow(row)
              .map((c) => `<td>${c}</td>`)
              .join('');
            return `<tr>${cells}</tr>`;
          })
          .join('');

        return `<table><thead><tr>${headerCells}</tr></thead><tbody>${bodyRows}</tbody></table>`;
      }
    );

    // Inline formatting (no regex lookbehind: unsupported on older iOS Safari)
    html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    html = html.replace(/(^|[^*])\*([^*\n]+)\*(?!\*)/g, '$1<em>$2</em>');
    html = html.replace(/`([^`\n]+)`/g, '<code>$1</code>');
    // Links: [text](https://...) — https only, opens in a new tab
    html = html.replace(
      /\[([^\]]+)\]\((https:\/\/[^\s)"]+)\)/g,
      '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
    );

    // Bullets: group each consecutive run of "• / - / *" lines into its own <ul>
    const out = [];
    let inList = false;
    html.split('\n').forEach(function (line) {
      const m = line.match(/^\s*[•\-*] (.+)$/);
      if (m) {
        if (!inList) { out.push('<ul>'); inList = true; }
        out.push('<li>' + m[1] + '</li>');
      } else {
        if (inList) { out.push('</ul>'); inList = false; }
        out.push(line + '\n');
      }
    });
    if (inList) out.push('</ul>');
    html = out.join('');

    // Remaining line breaks → <br>, but not straight after block elements
    html = html.replace(/\n$/, '').replace(/\n/g, '<br>');
    html = html.replace(/(<\/table>|<\/ul>)<br>/g, '$1');

    return html;
  }

  /* =========================================================
     BUILD WIDGET HTML
     ========================================================= */
  function buildWidget() {
    // Trigger button
    triggerBtn = document.createElement('button');
    triggerBtn.id = 'saptax-ai-btn';
    triggerBtn.setAttribute('aria-label', 'Open SapTax AI Chat');
    triggerBtn.setAttribute('aria-expanded', 'false');
    triggerBtn.innerHTML =
      '<span class="cb-btn-icon">✨</span>' +
      '<span class="cb-btn-label">SapTax AI</span>';

    // Chat panel
    panel = document.createElement('div');
    panel.id = 'saptax-ai-panel';
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-label', 'SapTax AI Tax Assistant');
    panel.setAttribute('aria-modal', 'true');

    panel.innerHTML = `
      <!-- Header -->
      <div class="cb-header">
        <div class="cb-header-avatar">✨</div>
        <div class="cb-header-info">
          <div class="cb-header-title">SapTax AI</div>
          <div class="cb-header-subtitle">
            <span class="cb-online-dot"></span>
            Indian Tax Assistant
          </div>
        </div>
        <button class="cb-close-btn" id="cb-close-btn" aria-label="Close chat">✕</button>
      </div>

      <!-- Messages -->
      <div class="cb-messages" id="cb-messages" role="log" aria-live="polite"></div>

      <!-- Suggestion Chips -->
      <div class="cb-suggestions" id="cb-chips"></div>

      <!-- Input Bar -->
      <div class="cb-input-bar">
        <input
          type="text"
          id="cb-input"
          placeholder="Ask about tax slabs, deductions, ITR…"
          autocomplete="off"
          autocorrect="off"
          spellcheck="false"
          maxlength="300"
          enterkeyhint="send"
          aria-label="Type your tax question"
        />
        <button id="cb-send-btn" aria-label="Send message">
          <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/>
          </svg>
        </button>
      </div>
    `;

    if (embedded) {
      panel.classList.add('cb-embedded', 'cb-open');
      panel.setAttribute('role', 'region');
      panel.removeAttribute('aria-modal');
      const closeBtn = panel.querySelector('#cb-close-btn');
      closeBtn.id = 'cb-new-btn';
      closeBtn.className = 'cb-close-btn cb-new-btn';
      closeBtn.setAttribute('aria-label', 'Start a new chat');
      closeBtn.title = 'New chat';
      closeBtn.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>';
      mountEl.appendChild(panel);
      isOpen = true;
    } else {
      document.body.appendChild(triggerBtn);
      document.body.appendChild(panel);
    }

    // Get refs
    messagesEl = document.getElementById('cb-messages');
    inputEl = document.getElementById('cb-input');
    sendBtn = document.getElementById('cb-send-btn');
    chipsEl = document.getElementById('cb-chips');

    // Build chips
    buildChips();

    sendBtn.addEventListener('click', handleSend);
    inputEl.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        handleSend();
      }
    });
    if (embedded) {
      document.getElementById('cb-new-btn').addEventListener('click', resetChat);
      welcomeShown = true;
      appendBotMessage(WELCOME_MSG);
      document.addEventListener('saptax:view', function (e) {
        if (e.detail.view !== 'ai') { inputEl.blur(); return; }
        scrollToBottom();
        // Desktop only: don't pop the keyboard open on phones
        if (window.matchMedia('(pointer: fine)').matches) setTimeout(function () { inputEl.focus(); }, 60);
      });
      return;
    }

    // Events (floating mode)
    triggerBtn.addEventListener('click', togglePanel);
    document.getElementById('cb-close-btn').addEventListener('click', closePanel);

    // Close on outside click
    document.addEventListener('click', function (e) {
      if (
        isOpen &&
        !panel.contains(e.target) &&
        !triggerBtn.contains(e.target)
      ) {
        closePanel();
      }
    });

    // Keyboard: Escape to close
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && isOpen) closePanel();
    });

    // Show welcome message on first open
  }

  /* ── Build suggestion chips ── */
  function buildChips() {
    chipsEl.innerHTML = '';
    CHIPS.forEach(function (chip) {
      const btn = document.createElement('button');
      btn.className = 'cb-chip';
      btn.textContent = chip;
      btn.addEventListener('click', function () {
        // Strip emoji prefix
        const query = chip.replace(/^[^\w₹]*/, '').trim();
        sendMessage(query);
      });
      chipsEl.appendChild(btn);
    });
  }

  /* =========================================================
     PANEL OPEN / CLOSE
     ========================================================= */
  function togglePanel() {
    if (isOpen) {
      closePanel();
    } else {
      openPanel();
    }
  }

  function openPanel() {
    isOpen = true;
    panel.classList.add('cb-open');
    triggerBtn.setAttribute('aria-expanded', 'true');

    // Rotate button icon
    triggerBtn.querySelector('.cb-btn-icon').textContent = '✕';
    triggerBtn.querySelector('.cb-btn-label').textContent = 'Close';

    if (!welcomeShown) {
      welcomeShown = true;
      appendBotMessage(WELCOME_MSG);
    }

    // Focus input after animation
    setTimeout(function () {
      inputEl.focus();
    }, 350);
  }

  function closePanel() {
    isOpen = false;
    panel.classList.remove('cb-open');
    triggerBtn.setAttribute('aria-expanded', 'false');
    triggerBtn.querySelector('.cb-btn-icon').textContent = '✨';
    triggerBtn.querySelector('.cb-btn-label').textContent = 'SapTax AI';
  }

  /* =========================================================
     MESSAGE HANDLING
     ========================================================= */
  function handleSend() {
    const text = inputEl.value.trim();
    if (!text) return;
    inputEl.value = '';
    sendMessage(text);
  }

  // Messages sent while the bot is still answering are queued, not dropped
  const pending = [];
  function drainQueue() {
    if (!isTyping && pending.length) sendMessage(pending.shift(), true);
  }

  function sendMessage(text, alreadyShown) {
    if (!text) return;

    // Ensure panel is open
    if (!isOpen) openPanel();

    if (isTyping) {
      appendUserMessage(text);
      pending.push(text);
      return;
    }

    // Append user message
    if (!alreadyShown) appendUserMessage(text);

    // Floating popup: hide chips after first interaction (embedded keeps a scroll row)
    if (!embedded) chipsEl.style.display = 'none';

    // Show typing
    const typingEl = showTyping();
    isTyping = true;

    // Short "thinking" delay so replies don't flash in
    const delay = 250 + Math.random() * 250;

    fetch('/chatbot', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text }),
    })
      .then(function (res) { return res.json(); })
      .then(function (data) {
        setTimeout(function () {
          removeTyping(typingEl);
          isTyping = false;
          appendBotMessage(data.reply || 'Sorry, I could not process that. Please try again.');
          drainQueue();
        }, delay);
      })
      .catch(function () {
        setTimeout(function () {
          removeTyping(typingEl);
          isTyping = false;
          appendBotMessage(
            '⚠️ Could not reach SapTax AI. Check your internet connection and try again.'
          );
          drainQueue();
        }, 400);
      });
  }

  /* ── Append user bubble ── */
  function appendUserMessage(text) {
    const msg = document.createElement('div');
    msg.className = 'cb-msg cb-user';
    const bubble = document.createElement('div');
    bubble.className = 'cb-bubble';
    // User text — escape HTML
    bubble.textContent = text;
    msg.appendChild(bubble);
    messagesEl.appendChild(msg);
    scrollToBottom();
  }

  /* ── Append bot bubble ── */
  function appendBotMessage(text) {
    const msg = document.createElement('div');
    msg.className = 'cb-msg cb-bot';

    const avatar = document.createElement('div');
    avatar.className = 'cb-bot-avatar';
    avatar.textContent = '✨';

    const bubble = document.createElement('div');
    bubble.className = 'cb-bubble';
    bubble.innerHTML = renderMarkdown(text);

    msg.appendChild(avatar);
    msg.appendChild(bubble);
    messagesEl.appendChild(msg);
    scrollToBottom();
  }

  /* ── Typing indicator ── */
  function showTyping() {
    const wrap = document.createElement('div');
    wrap.className = 'cb-msg cb-bot cb-typing';

    const avatar = document.createElement('div');
    avatar.className = 'cb-bot-avatar';
    avatar.textContent = '✨';

    const dots = document.createElement('div');
    dots.className = 'cb-typing-dots';
    dots.innerHTML = '<span></span><span></span><span></span>';

    wrap.appendChild(avatar);
    wrap.appendChild(dots);
    messagesEl.appendChild(wrap);
    scrollToBottom();
    return wrap;
  }

  function removeTyping(el) {
    if (el && el.parentNode) {
      el.parentNode.removeChild(el);
    }
  }

  /* ── Scroll to latest message ── */
  function scrollToBottom() {
    requestAnimationFrame(function () {
      messagesEl.scrollTop = messagesEl.scrollHeight;
    });
  }

  /* ── New chat ── */
  function resetChat() {
    if (isTyping) return;
    messagesEl.innerHTML = '';
    appendBotMessage(WELCOME_MSG);
    chipsEl.style.display = '';
    chipsEl.scrollLeft = 0;
    inputEl.value = '';
  }

  /* Public API: window.SapTaxAI.ask("question") */
  window.SapTaxAI = {
    ask: function (q) {
      if (window.SapTaxApp && embedded) window.SapTaxApp.show('ai');
      sendMessage(String(q || '').trim());
    }
  };

  /* =========================================================
     INIT
     ========================================================= */
  function init() {
    buildWidget();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
