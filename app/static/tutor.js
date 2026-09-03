/* M13/M14 AI Tutor — shared, can-be-expanded panel used by index.html (Practice /
 * Weak Review / Daily Review) and mock-result.html (post-submit Mock Exam review).
 * Backend contract (app/routers/tutor.py) is unchanged by M14 — this file only
 * redesigns the presentation.
 */
const TutorPanel = (() => {
  let currentConversationId = null;

  const SUGGESTED = [
    "Explain simply",
    "Explain deeply",
    "Why is my answer wrong?",
    "Why are the other options wrong?",
    "Real-world example",
    "mongosh example",
    "Exam takeaway",
  ];

  const UNAVAILABLE_MESSAGE = "AI Tutor is temporarily unavailable. Your quiz progress is unaffected.";

  function el(id) {
    return document.getElementById(id);
  }

  function ensurePanel() {
    if (el("tutor-panel")) return;
    const scrim = document.createElement("div");
    scrim.id = "tutor-scrim";
    scrim.className = "tutor-scrim hidden";
    scrim.addEventListener("click", close);
    document.body.appendChild(scrim);

    const panel = document.createElement("div");
    panel.id = "tutor-panel";
    panel.className = "tutor-panel hidden";
    panel.setAttribute("role", "complementary");
    panel.setAttribute("aria-label", "MongoDB AI Tutor");
    panel.innerHTML = `
      <div class="tutor-header">
        <div class="tutor-header-title"><span class="dot"></span>MongoDB AI Tutor</div>
        <button id="tutor-close-btn" class="tutor-close" type="button" aria-label="Close AI Tutor">✕</button>
      </div>
      <div id="tutor-suggested" class="tutor-suggested"></div>
      <div id="tutor-messages" class="tutor-messages" aria-live="polite"></div>
      <div id="tutor-status" class="tutor-status hidden" role="status" aria-live="polite"></div>
      <div class="tutor-input-row">
        <label class="sr-only" for="tutor-input">Ask the AI Tutor a question</label>
        <input type="text" id="tutor-input" placeholder="Ask a follow-up question…">
        <button id="tutor-send-btn" class="btn btn-primary btn-sm" type="button">Send</button>
      </div>
    `;
    document.body.appendChild(panel);
    el("tutor-close-btn").addEventListener("click", close);
    el("tutor-send-btn").addEventListener("click", sendCurrentInput);
    el("tutor-input").addEventListener("keydown", (e) => {
      if (e.key === "Enter") sendCurrentInput();
    });
  }

  function renderSuggested() {
    const container = el("tutor-suggested");
    container.innerHTML = "";
    SUGGESTED.forEach((label) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "tutor-suggested-btn";
      btn.textContent = label;
      btn.addEventListener("click", () => send(label));
      container.appendChild(btn);
    });
  }

  function appendMessageEl(role, content) {
    const container = el("tutor-messages");
    const empty = container.querySelector(".tutor-empty");
    if (empty) empty.remove();
    const bubble = document.createElement("div");
    bubble.className = "tutor-message tutor-message-" + role;
    bubble.textContent = content;
    container.appendChild(bubble);
    container.scrollTop = container.scrollHeight;
  }

  function renderMessages(messages) {
    const container = el("tutor-messages");
    container.innerHTML = "";
    if (!messages.length) {
      container.innerHTML = '<div class="tutor-empty">Ask a question about this one — the tutor uses this question\'s official explanation and sources as context.</div>';
      return;
    }
    messages.forEach((m) => appendMessageEl(m.role, m.content));
  }

  function setStatus(text, isError) {
    const statusEl = el("tutor-status");
    if (!text) {
      statusEl.classList.add("hidden");
      statusEl.textContent = "";
      statusEl.classList.remove("is-error");
      return;
    }
    statusEl.classList.remove("hidden");
    statusEl.classList.toggle("is-error", Boolean(isError));
    statusEl.textContent = text;
  }

  async function open(sessionId, questionId) {
    ensurePanel();
    currentConversationId = null;
    el("tutor-panel").classList.remove("hidden");
    el("tutor-scrim").classList.remove("hidden");
    renderSuggested();
    el("tutor-messages").innerHTML = "";
    setStatus("Loading…");
    el("tutor-input").disabled = true;
    el("tutor-send-btn").disabled = true;

    try {
      const res = await fetch("/api/tutor/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, question_id: questionId }),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        setStatus(body.detail || UNAVAILABLE_MESSAGE, true);
        return;
      }
      const data = await res.json();
      currentConversationId = data.conversation_id;
      setStatus("");
      el("tutor-input").disabled = false;
      el("tutor-send-btn").disabled = false;
      renderMessages(data.messages || []);
    } catch (e) {
      setStatus(UNAVAILABLE_MESSAGE, true);
    }
  }

  function close() {
    const panel = el("tutor-panel");
    const scrim = el("tutor-scrim");
    if (panel) panel.classList.add("hidden");
    if (scrim) scrim.classList.add("hidden");
  }

  function sendCurrentInput() {
    const input = el("tutor-input");
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    send(text);
  }

  async function send(text) {
    if (!currentConversationId) return;
    appendMessageEl("user", text);
    setStatus("Thinking…");
    el("tutor-send-btn").disabled = true;
    try {
      const res = await fetch(`/api/tutor/${currentConversationId}/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: text }),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        setStatus(body.detail || UNAVAILABLE_MESSAGE, true);
        return;
      }
      const data = await res.json();
      setStatus("");
      appendMessageEl("assistant", data.reply);
    } catch (e) {
      setStatus(UNAVAILABLE_MESSAGE, true);
    } finally {
      el("tutor-send-btn").disabled = false;
    }
  }

  return { open, close };
})();
