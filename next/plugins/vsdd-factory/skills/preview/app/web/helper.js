// The page helper, injected inline by the server (plan preview.md 3.3):
// one WebSocket, clicks on data-choice elements as event lines, and a
// reload when the server says a screen changed. The page global is
// window.preview.
(function() {
  const WS_URL = 'ws://' + window.location.host + '/__preview/ws?screen=' +
    encodeURIComponent(window.__PREVIEW_SCREEN__ ?? '/');
  let ws = null;
  let eventQueue = [];

  function connect() {
    ws = new WebSocket(WS_URL);

    ws.onopen = () => {
      eventQueue.forEach(e => ws.send(JSON.stringify(e)));
      eventQueue = [];
    };

    ws.onmessage = (msg) => {
      const data = JSON.parse(msg.data);
      if (data.type === 'changed') {
        // A page served at `/` shows whichever screen is newest, so every
        // change is its business; a named page follows its own name.
        const mine = window.__PREVIEW_SCREEN__ ?? '/';
        if (window.__PREVIEW_ROOT__ === true || mine === data.name) {
          window.location.reload();
        }
      }
    };

    ws.onclose = () => {
      setTimeout(connect, 1000);
    };
  }

  function sendEvent(event) {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(event));
    } else {
      eventQueue.push(event);
    }
  }

  document.addEventListener('click', (e) => {
    const target = e.target.closest('[data-choice]');
    if (!target) return;

    sendEvent({
      type: 'click',
      choice: target.dataset.choice,
      text: target.textContent.trim(),
      id: target.id || null
    });

    setTimeout(() => {
      const indicator = document.getElementById('indicator-text');
      if (!indicator) return;
      const container = target.closest('.options') || target.closest('.cards');
      const selected = container ? container.querySelectorAll('.selected') : [];
      if (selected.length === 0) {
        indicator.textContent = 'Click an option above, then return to the terminal';
      } else if (selected.length === 1) {
        const label = selected[0].querySelector('h3')?.textContent?.trim() || selected[0].dataset.choice;
        indicator.innerHTML = '<span class="selected-text">' + label + ' selected</span> — return to terminal to continue';
      } else {
        indicator.innerHTML = '<span class="selected-text">' + selected.length + ' selected</span> — return to terminal to continue';
      }
    }, 0);
  });

  window.preview = {
    send: sendEvent,
    choice: (value, metadata = {}) => sendEvent({ type: 'choice', choice: value, ...metadata })
  };

  // Selection tracking for the frame's .options and .cards (guide.md):
  // single-select containers keep one selection, a container with
  // data-multiselect toggles each item.
  window.toggleSelect = function(el) {
    const container = el.closest('.options') || el.closest('.cards');
    const multi = container && container.dataset.multiselect !== undefined;
    if (container && !multi) {
      container.querySelectorAll('.option, .card').forEach(o => o.classList.remove('selected'));
    }
    if (multi) {
      el.classList.toggle('selected');
    } else {
      el.classList.add('selected');
    }
  };

  connect();
})();
