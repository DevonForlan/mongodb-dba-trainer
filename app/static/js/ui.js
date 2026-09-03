/* Shared UI helpers: toast notices, button loading state, formatters, a tiny
 * confirm-modal. No framework, no build step — just DOM utilities reused
 * across the page-specific scripts so every page shows errors/loading the
 * same way instead of alert(). */
const UI = (() => {
  function ensureToastStack() {
    let stack = document.getElementById("toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.id = "toast-stack";
      stack.className = "toast-stack";
      stack.setAttribute("aria-live", "polite");
      document.body.appendChild(stack);
    }
    return stack;
  }

  function toast(message, tone = "default") {
    const stack = ensureToastStack();
    const el = document.createElement("div");
    el.className = "toast" + (tone === "danger" ? " toast-danger" : tone === "success" ? " toast-success" : "");
    el.textContent = message;
    stack.appendChild(el);
    setTimeout(() => el.remove(), 4200);
  }

  function setLoading(buttonEl, isLoading) {
    if (!buttonEl) return;
    buttonEl.disabled = isLoading;
    buttonEl.classList.toggle("btn-loading", isLoading);
  }

  function formatDuration(totalSeconds) {
    const s = Math.max(0, Math.round(totalSeconds));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const sec = s % 60;
    return h > 0 ? `${h}h ${m}m` : `${m}m ${sec}s`;
  }

  function formatPercent(rate) {
    return rate === null || rate === undefined ? "—" : `${Math.round(rate * 100)}%`;
  }

  function levelClass(level) {
    return "level-" + String(level).toLowerCase().replace(/\s+/g, "-");
  }

  function statusClass(status) {
    return "status-" + String(status).toLowerCase().replace(/\s+/g, "-");
  }

  function confirmModal({ title, bodyHtml, confirmLabel = "Confirm", cancelLabel = "Cancel", danger = false }) {
    return new Promise((resolve) => {
      const overlay = document.createElement("div");
      overlay.className = "modal-overlay";
      overlay.innerHTML = `
        <div class="modal" role="dialog" aria-modal="true" aria-label="${title}">
          <div class="modal-title">${title}</div>
          <div>${bodyHtml || ""}</div>
          <div class="modal-actions">
            <button class="btn btn-secondary" id="modal-cancel-btn" type="button">${cancelLabel}</button>
            <button class="btn ${danger ? "btn-danger" : "btn-primary"}" id="modal-confirm-btn" type="button">${confirmLabel}</button>
          </div>
        </div>
      `;
      document.body.appendChild(overlay);
      const cleanup = (result) => {
        overlay.remove();
        resolve(result);
      };
      overlay.querySelector("#modal-cancel-btn").addEventListener("click", () => cleanup(false));
      overlay.querySelector("#modal-confirm-btn").addEventListener("click", () => cleanup(true));
      overlay.addEventListener("click", (e) => {
        if (e.target === overlay) cleanup(false);
      });
    });
  }

  return { toast, setLoading, formatDuration, formatPercent, levelClass, statusClass, confirmModal };
})();
