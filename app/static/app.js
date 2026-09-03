const state = {
  domains: [],
  selectedDomain: null,
  mode: "domain", // "domain" | "random" — which Practice Mode is currently selected
  sessionId: null,
  questions: [],
  currentIndex: 0,
  correctCount: 0,
  answered: false,
};

const el = (id) => document.getElementById(id);

async function loadDomains() {
  try {
    const res = await fetch("/api/domains");
    state.domains = await res.json();
  } catch (e) {
    UI.toast("Unable to load domains. Please refresh the page.", "danger");
    return;
  }

  const totalQuestions = state.domains.reduce((sum, d) => sum + d.question_count, 0);
  const randomContainer = el("random-practice-list");
  randomContainer.innerHTML = "";
  const randomBtn = document.createElement("button");
  randomBtn.type = "button";
  randomBtn.className = "domain-card random-card";
  randomBtn.innerHTML =
    `<span class="domain-card-name">🎲 Random Practice — all domains</span><span class="domain-card-count">${totalQuestions}</span>`;
  randomBtn.disabled = totalQuestions === 0;
  randomBtn.addEventListener("click", () => selectRandomPractice(randomBtn));
  randomContainer.appendChild(randomBtn);

  const container = el("domain-list");
  container.innerHTML = "";
  const preselect = new URLSearchParams(window.location.search).get("domain");
  state.domains.forEach((d) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "domain-card";
    btn.innerHTML = `<span class="domain-card-name">${d.domain}</span><span class="domain-card-count">${d.question_count}</span>`;
    btn.disabled = d.question_count === 0;
    if (d.question_count === 0) btn.title = "No questions available yet in this domain";
    btn.addEventListener("click", () => selectDomain(d, btn));
    container.appendChild(btn);
    if (preselect && d.domain === preselect && d.question_count > 0) selectDomain(d, btn);
  });
}

function clearModeSelection() {
  document.querySelectorAll(".domain-card").forEach((b) => b.classList.remove("selected"));
}

function selectDomain(domain, btnEl) {
  state.mode = "domain";
  state.selectedDomain = domain;
  clearModeSelection();
  btnEl.classList.add("selected");
  el("count-input").max = domain.question_count;
  if (Number(el("count-input").value) > domain.question_count) {
    el("count-input").value = domain.question_count;
  }
  el("start-btn").disabled = false;
}

function selectRandomPractice(btnEl) {
  state.mode = "random";
  state.selectedDomain = null;
  clearModeSelection();
  btnEl.classList.add("selected");
  const totalQuestions = state.domains.reduce((sum, d) => sum + d.question_count, 0);
  el("count-input").max = totalQuestions;
  if (Number(el("count-input").value) > totalQuestions) {
    el("count-input").value = totalQuestions;
  }
  el("start-btn").disabled = false;
}

async function startQuiz() {
  const btn = el("start-btn");
  const count = Number(el("count-input").value) || 5;
  UI.setLoading(btn, true);
  const payload =
    state.mode === "random" ? { random: true, count } : { domain: state.selectedDomain.domain, count };
  try {
    const res = await fetch("/api/quiz/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      UI.toast("Unable to start practice quiz. Please try again.", "danger");
      return;
    }
    const data = await res.json();
    state.sessionId = data.session_id;
    state.questions = data.questions;
    state.currentIndex = 0;
    state.correctCount = 0;

    el("setup-view").classList.add("hidden");
    el("summary-view").classList.add("hidden");
    el("quiz-view").classList.remove("hidden");
    renderQuestion();
  } finally {
    UI.setLoading(btn, false);
  }
}

function renderQuestion() {
  state.answered = false;
  if (typeof TutorPanel !== "undefined") TutorPanel.close();
  const q = state.questions[state.currentIndex];

  el("meta-domain").textContent = q.domain || "—";
  el("meta-difficulty").textContent = q.difficulty ? q.difficulty[0].toUpperCase() + q.difficulty.slice(1) : "—";
  el("progress-label").textContent =
    `Question ${state.currentIndex + 1} of ${state.questions.length} · ${q.question_type === "multiple" ? "Multiple choice" : "Single choice"}`;
  el("question-text").textContent = q.question_text;
  el("objective-chip").textContent = q.objective_id ? `Objective ${q.objective_id}` : "";

  const container = el("options-container");
  container.innerHTML = "";
  q.options.forEach((optionText, idx) => {
    const wrapper = document.createElement("label");
    wrapper.className = "option";
    wrapper.dataset.index = idx;

    const input = document.createElement("input");
    input.type = q.question_type === "multiple" ? "checkbox" : "radio";
    input.name = "answer-option";
    input.value = idx;

    const span = document.createElement("span");
    span.textContent = optionText;

    wrapper.appendChild(input);
    wrapper.appendChild(span);
    container.appendChild(wrapper);
  });

  el("answer-actions").classList.remove("hidden");
  el("result-block").classList.add("hidden");
  el("submit-btn").disabled = false;
}

function getSelectedIndices() {
  return Array.from(document.querySelectorAll('#options-container input:checked')).map((i) => Number(i.value));
}

async function submitAnswer() {
  if (state.answered) return;
  const selected = getSelectedIndices();
  if (selected.length === 0) {
    UI.toast("Please select at least one option.");
    return;
  }
  const btn = el("submit-btn");
  UI.setLoading(btn, true);
  const q = state.questions[state.currentIndex];
  let data;
  try {
    const res = await fetch(`/api/quiz/${state.sessionId}/answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question_id: q.question_id, selected }),
    });
    if (!res.ok) {
      UI.toast("Unable to submit your answer. Please try again.", "danger");
      return;
    }
    data = await res.json();
  } finally {
    UI.setLoading(btn, false);
  }

  state.answered = true;
  if (data.is_correct) state.correctCount += 1;

  const optionEls = document.querySelectorAll("#options-container .option");
  optionEls.forEach((optEl) => {
    const idx = Number(optEl.dataset.index);
    optEl.querySelector("input").disabled = true;
    const existingNote = optEl.querySelector(".option-explanation");
    if (existingNote) existingNote.remove();

    let note = "";
    if (data.correct_answer.includes(idx)) {
      optEl.classList.add("correct");
      note = "✓ " + (data.explanation || "Correct answer");
    } else if (data.wrong_answer_explanations && data.wrong_answer_explanations[String(idx)]) {
      if (selected.includes(idx)) optEl.classList.add("incorrect");
      note = "✗ " + data.wrong_answer_explanations[String(idx)];
    } else if (selected.includes(idx)) {
      optEl.classList.add("incorrect");
    }
    if (note) {
      const noteEl = document.createElement("div");
      noteEl.className = "option-explanation";
      noteEl.textContent = note;
      noteEl.setAttribute("aria-live", "polite");
      optEl.appendChild(noteEl);
    }
  });

  const banner = el("result-banner");
  banner.textContent = data.is_correct ? "✓ Correct" : "✗ Incorrect";
  banner.className = "result-banner " + (data.is_correct ? "correct" : "incorrect");
  banner.setAttribute("aria-live", "polite");

  el("explanation-block").textContent = "Explanation: " + (data.explanation || "(none)");
  el("keywords-block").textContent = data.keywords && data.keywords.length
    ? "Keywords: " + data.keywords.join(", ")
    : "";

  el("answer-actions").classList.add("hidden");
  el("result-block").classList.remove("hidden");
}

async function nextQuestion() {
  state.currentIndex += 1;
  if (state.currentIndex < state.questions.length) {
    renderQuestion();
  } else {
    await finishQuiz();
  }
}

async function finishQuiz() {
  const res = await fetch(`/api/quiz/${state.sessionId}/finish`, { method: "POST" });
  const data = await res.json();

  el("quiz-view").classList.add("hidden");
  el("summary-view").classList.remove("hidden");
  el("summary-score").textContent = `${data.score_percent}%`;
  el("summary-detail").textContent = `${data.correct_count} correct out of ${data.total_questions} questions`;
}

function restart() {
  el("summary-view").classList.add("hidden");
  el("quiz-view").classList.add("hidden");
  el("setup-view").classList.remove("hidden");
}

el("start-btn").addEventListener("click", startQuiz);
el("submit-btn").addEventListener("click", submitAnswer);
el("next-btn").addEventListener("click", nextQuestion);
el("restart-btn").addEventListener("click", restart);
el("ask-ai-btn").addEventListener("click", () => {
  const q = state.questions[state.currentIndex];
  TutorPanel.open(state.sessionId, q.question_id);
});

async function maybeStartWeakReview() {
  const params = new URLSearchParams(window.location.search);
  if (params.get("mode") !== "weak_review") return false;

  const stored = sessionStorage.getItem("weakReviewTopicIds");
  sessionStorage.removeItem("weakReviewTopicIds");
  const topicIds = stored ? JSON.parse(stored) : [];
  if (topicIds.length === 0) return false;

  const res = await fetch("/api/quiz/start", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic_ids: topicIds, count: 10, mode: "weak_review" }),
  });
  if (!res.ok) {
    UI.toast("Unable to start weak-area review. Please try again.", "danger");
    return false;
  }
  const data = await res.json();
  state.sessionId = data.session_id;
  state.questions = data.questions;
  state.currentIndex = 0;
  state.correctCount = 0;

  el("setup-view").classList.add("hidden");
  el("summary-view").classList.add("hidden");
  el("quiz-view").classList.remove("hidden");
  renderQuestion();
  return true;
}

function resumeDailyReviewIfPresent() {
  const params = new URLSearchParams(window.location.search);
  if (params.get("mode") !== "daily_review") return false;

  const stored = sessionStorage.getItem("dailyReviewSession");
  sessionStorage.removeItem("dailyReviewSession");
  if (!stored) return false;

  const data = JSON.parse(stored);
  if (!data.questions || data.questions.length === 0) return false;

  state.sessionId = data.session_id;
  state.questions = data.questions;
  state.currentIndex = 0;
  state.correctCount = 0;

  el("setup-view").classList.add("hidden");
  el("summary-view").classList.add("hidden");
  el("quiz-view").classList.remove("hidden");
  renderQuestion();
  return true;
}

async function init() {
  if (resumeDailyReviewIfPresent()) return;
  const startedWeakReview = await maybeStartWeakReview();
  if (!startedWeakReview) loadDomains();
}

init();
