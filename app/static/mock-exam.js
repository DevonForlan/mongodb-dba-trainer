const el = (id) => document.getElementById(id);

const state = {
  sessionId: null,
  questions: [],
  currentIndex: 0,
  answers: {}, // question_id -> selected index array
  answeredIds: [], // question_id list, in the order answered
  totalCount: 0,
  deadline: null, // ISO string, server-authoritative
  timerHandle: null,
};

function saveStateToStorage() {
  sessionStorage.setItem(
    "mockExamState",
    JSON.stringify({
      sessionId: state.sessionId,
      questions: state.questions,
      currentIndex: state.currentIndex,
      answers: state.answers,
      answeredIds: state.answeredIds,
      totalCount: state.totalCount,
      deadline: state.deadline,
    })
  );
}

function loadStateFromStorage() {
  const raw = sessionStorage.getItem("mockExamState");
  if (!raw) return false;
  try {
    const parsed = JSON.parse(raw);
    Object.assign(state, parsed);
    return Boolean(state.sessionId);
  } catch (e) {
    return false;
  }
}

function clearStoredState() {
  sessionStorage.removeItem("mockExamState");
}

async function loadLandingConfig() {
  const res = await fetch("/api/mock-exam/config");
  const config = await res.json();

  el("config-questions").textContent = config.actual_question_count;
  el("config-time").textContent = `${config.time_limit_minutes} min`;
  el("config-language").textContent = config.language;

  const noteEl = el("config-note");
  if (config.actual_question_count < config.configured_question_count) {
    noteEl.textContent =
      `Practice Mock Exam — only ${config.actual_question_count} of ${config.configured_question_count} configured questions ` +
      `are currently available in the question bank.`;
    noteEl.classList.remove("hidden");
  } else {
    noteEl.classList.add("hidden");
  }
}

async function loadHistory() {
  const res = await fetch("/api/mock-exam/history");
  if (!res.ok) return;
  const rows = await res.json();
  if (rows.length === 0) return;

  el("history-view").classList.remove("hidden");
  const body = el("history-body");
  body.innerHTML = "";
  rows.forEach((row) => {
    const tr = document.createElement("tr");
    [
      { text: row.date },
      { text: `${row.score}%`, num: true },
      { text: row.question_count, num: true },
      { text: UI.formatDuration(row.duration_seconds), num: true },
    ].forEach(({ text, num }) => {
      const td = document.createElement("td");
      if (num) td.className = "num";
      td.textContent = text;
      tr.appendChild(td);
    });
    body.appendChild(tr);
  });
}

async function startExam() {
  const btn = el("start-exam-btn");
  UI.setLoading(btn, true);
  try {
    const res = await fetch("/api/mock-exam/start", { method: "POST" });
    if (!res.ok) {
      UI.toast("Unable to start Mock Exam. Please try again.", "danger");
      return;
    }
    const data = await res.json();
    state.sessionId = data.session_id;
    state.questions = data.questions;
    state.currentIndex = 0;
    state.answers = {};
    state.answeredIds = [];
    state.totalCount = data.questions.length;
    state.deadline = data.deadline;
    saveStateToStorage();

    showExamView();
  } finally {
    UI.setLoading(btn, false);
  }
}

function showExamView() {
  el("landing-view").classList.add("hidden");
  el("history-view").classList.add("hidden");
  el("exam-view").classList.remove("hidden");
  renderNav();
  renderQuestion();
  startTimer();
}

function renderNav() {
  const nav = el("exam-nav");
  nav.innerHTML = "";
  state.questions.forEach((q, idx) => {
    const btn = document.createElement("button");
    btn.type = "button";
    const answered = Object.prototype.hasOwnProperty.call(state.answers, q.question_id);
    btn.className = "nav-item " + (answered ? "answered" : "unanswered") + (idx === state.currentIndex ? " current" : "");
    btn.textContent = `${idx + 1}`;
    btn.setAttribute("aria-label", `Question ${idx + 1}${answered ? ", answered" : ", unanswered"}${idx === state.currentIndex ? ", current" : ""}`);
    btn.addEventListener("click", () => {
      state.currentIndex = idx;
      renderQuestion();
      renderNav();
    });
    nav.appendChild(btn);
  });
}

function renderQuestion() {
  const q = state.questions[state.currentIndex];
  el("exam-progress").textContent = `Question ${state.currentIndex + 1} of ${state.questions.length}`;
  el("exam-question-text").textContent = q.question_text;

  const container = el("exam-options-container");
  container.innerHTML = "";
  const selected = state.answers[q.question_id] || [];

  q.options.forEach((optionText, idx) => {
    const wrapper = document.createElement("label");
    wrapper.className = "option";

    const input = document.createElement("input");
    input.type = q.question_type === "multiple" ? "checkbox" : "radio";
    input.name = "exam-answer-option";
    input.value = idx;
    input.checked = selected.includes(idx);
    input.addEventListener("change", onAnswerChange);

    const span = document.createElement("span");
    span.textContent = optionText;

    wrapper.appendChild(input);
    wrapper.appendChild(span);
    container.appendChild(wrapper);
  });

  el("prev-btn").disabled = state.currentIndex === 0;
  el("next-btn").disabled = state.currentIndex === state.questions.length - 1;
}

function getSelectedIndices() {
  return Array.from(document.querySelectorAll('#exam-options-container input:checked')).map((i) => Number(i.value));
}

async function onAnswerChange() {
  const q = state.questions[state.currentIndex];
  const selected = getSelectedIndices();
  if (selected.length === 0) return;

  state.answers[q.question_id] = selected;
  if (!state.answeredIds.includes(q.question_id)) state.answeredIds.push(q.question_id);
  saveStateToStorage();
  renderNav();

  try {
    await fetch(`/api/quiz/${state.sessionId}/answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question_id: q.question_id, selected }),
    });
  } catch (e) {
    // A network failure here shouldn't block answering; the answer is already in
    // sessionStorage, and switching questions before finishing will re-trigger the
    // change event, which retries the save.
  }
}

function goPrev() {
  if (state.currentIndex > 0) {
    state.currentIndex -= 1;
    renderQuestion();
    renderNav();
  }
}

function goNext() {
  if (state.currentIndex < state.questions.length - 1) {
    state.currentIndex += 1;
    renderQuestion();
    renderNav();
  }
}

function startTimer() {
  if (state.timerHandle) clearInterval(state.timerHandle);
  updateTimerDisplay();
  state.timerHandle = setInterval(updateTimerDisplay, 1000);
}

function updateTimerDisplay() {
  const deadline = new Date(state.deadline).getTime();
  const remainingMs = deadline - Date.now();
  const remainingSeconds = Math.max(0, Math.floor(remainingMs / 1000));

  const h = String(Math.floor(remainingSeconds / 3600)).padStart(2, "0");
  const m = String(Math.floor((remainingSeconds % 3600) / 60)).padStart(2, "0");
  const s = String(remainingSeconds % 60).padStart(2, "0");
  const timerEl = el("exam-timer");
  timerEl.textContent = `${h}:${m}:${s}`;
  timerEl.classList.toggle("low-time", remainingSeconds > 0 && remainingSeconds <= 300);

  if (remainingSeconds <= 0) {
    clearInterval(state.timerHandle);
    autoSubmitOnTimeout();
  }
}

async function autoSubmitOnTimeout() {
  el("exam-timer").textContent = "00:00:00";
  UI.toast("Time's up — submitting your exam.");
  await submitExam();
}

function unansweredCount() {
  return state.totalCount - Object.keys(state.answers).length;
}

async function requestSubmit() {
  const unanswered = unansweredCount();
  const confirmed = await UI.confirmModal({
    title: "Submit Mock Exam?",
    bodyHtml: `
      <div class="confirm-stats">
        <div><div class="confirm-stat-value">${state.totalCount - unanswered}</div><div class="text-small">Answered</div></div>
        <div><div class="confirm-stat-value">${unanswered}</div><div class="text-small">Unanswered</div></div>
      </div>
      ${unanswered > 0 ? '<p class="text-body text-muted">Unanswered questions will be marked incorrect.</p>' : ""}
    `,
    confirmLabel: "Submit Exam",
    cancelLabel: "Continue Exam",
    danger: true,
  });
  if (confirmed) submitExam();
}

async function submitExam() {
  if (state.timerHandle) clearInterval(state.timerHandle);
  await fetch(`/api/mock-exam/${state.sessionId}/finish`, { method: "POST" });
  clearStoredState();
  window.location.href = `/mock-result.html?session_id=${state.sessionId}`;
}

async function resumeIfInProgress() {
  if (!loadStateFromStorage()) return false;

  const res = await fetch(`/api/mock-exam/${state.sessionId}/status`);
  if (!res.ok) {
    clearStoredState();
    return false;
  }
  const status = await res.json();
  if (status.finished) {
    clearStoredState();
    window.location.href = `/mock-result.html?session_id=${state.sessionId}`;
    return true;
  }

  state.deadline = status.deadline;
  saveStateToStorage();
  showExamView();
  return true;
}

el("start-exam-btn").addEventListener("click", startExam);
el("prev-btn").addEventListener("click", goPrev);
el("next-btn").addEventListener("click", goNext);
el("submit-exam-btn").addEventListener("click", requestSubmit);

async function init() {
  const resumed = await resumeIfInProgress();
  if (resumed) return;
  await loadLandingConfig();
  await loadHistory();
}

init();
