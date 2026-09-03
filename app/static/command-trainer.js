const el = (id) => document.getElementById(id);

const state = {
  category: null,
  scenarios: [],
  currentIndex: 0,
  answered: false,
};

async function loadCategories() {
  let categories = [];
  try {
    const res = await fetch("/api/command-trainer/categories");
    const data = await res.json();
    categories = data.categories || [];
  } catch (e) {
    UI.toast("Unable to load Command Trainer categories. Please refresh the page.", "danger");
    return;
  }

  const container = el("category-grid");
  container.innerHTML = "";
  categories.forEach((category) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "domain-card";
    btn.innerHTML = `<span class="domain-card-name">${category}</span>`;
    btn.addEventListener("click", () => selectCategory(category, btn));
    container.appendChild(btn);
  });
}

function selectCategory(category, btnEl) {
  state.category = category;
  document.querySelectorAll(".domain-card").forEach((b) => b.classList.remove("selected"));
  btnEl.classList.add("selected");
  el("start-btn").disabled = false;
}

async function startPractice() {
  if (!state.category) return;
  const btn = el("start-btn");
  UI.setLoading(btn, true);
  try {
    const res = await fetch(`/api/command-trainer/scenarios?category=${encodeURIComponent(state.category)}`);
    const data = await res.json();
    state.scenarios = data.scenarios || [];
  } finally {
    UI.setLoading(btn, false);
  }

  if (state.scenarios.length === 0) {
    UI.toast("No scenarios found for this category.", "danger");
    return;
  }

  state.currentIndex = 0;
  el("setup-view").classList.add("hidden");
  el("done-view").classList.add("hidden");
  el("practice-view").classList.remove("hidden");
  renderScenario();
}

function renderScenario() {
  state.answered = false;
  const s = state.scenarios[state.currentIndex];

  el("meta-category").textContent = s.category;
  el("meta-difficulty").className = `badge difficulty-${s.difficulty}`;
  el("meta-difficulty").textContent = s.difficulty;
  el("progress-label").textContent = `Scenario ${state.currentIndex + 1} of ${state.scenarios.length}`;
  el("scenario-text").textContent = s.scenario;
  el("prompt-text").textContent = s.prompt;

  const container = el("options-container");
  container.innerHTML = "";
  s.options.forEach((optionText, idx) => {
    const wrapper = document.createElement("label");
    wrapper.className = "option";
    wrapper.dataset.index = idx;

    const input = document.createElement("input");
    input.type = "radio";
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
}

function getSelectedIndex() {
  const checked = document.querySelector("#options-container input:checked");
  return checked ? Number(checked.value) : null;
}

async function submitAnswer() {
  if (state.answered) return;
  const selected = getSelectedIndex();
  if (selected === null) {
    UI.toast("Please select an option.");
    return;
  }

  const s = state.scenarios[state.currentIndex];
  const btn = el("submit-btn");
  UI.setLoading(btn, true);
  let data;
  try {
    const res = await fetch("/api/command-trainer/answer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scenario_id: s.scenario_id, selected: [selected] }),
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

  document.querySelectorAll("#options-container .option").forEach((optEl) => {
    const idx = Number(optEl.dataset.index);
    optEl.querySelector("input").disabled = true;
    let note = "";
    if (data.correct_answer.includes(idx)) {
      optEl.classList.add("correct");
      note = "✓ " + data.explanation;
    } else if (data.wrong_answer_explanations && data.wrong_answer_explanations[String(idx)]) {
      if (idx === selected) optEl.classList.add("incorrect");
      note = "✗ " + data.wrong_answer_explanations[String(idx)];
    } else if (idx === selected) {
      optEl.classList.add("incorrect");
    }
    if (note) {
      const noteEl = document.createElement("div");
      noteEl.className = "option-explanation";
      noteEl.textContent = note;
      optEl.appendChild(noteEl);
    }
  });

  const banner = el("result-banner");
  banner.textContent = data.correct ? "✓ Correct" : "✗ Incorrect";
  banner.className = "result-banner " + (data.correct ? "correct" : "incorrect");
  el("explanation-block").textContent = "Explanation: " + data.explanation;

  el("answer-actions").classList.add("hidden");
  el("result-block").classList.remove("hidden");
}

function nextScenario() {
  state.currentIndex += 1;
  if (state.currentIndex < state.scenarios.length) {
    renderScenario();
  } else {
    el("practice-view").classList.add("hidden");
    el("done-view").classList.remove("hidden");
    el("done-summary").textContent = `You've been through all ${state.scenarios.length} scenarios in ${state.category}.`;
  }
}

function restart() {
  el("done-view").classList.add("hidden");
  el("practice-view").classList.add("hidden");
  el("setup-view").classList.remove("hidden");
  el("start-btn").disabled = true;
  document.querySelectorAll(".domain-card").forEach((b) => b.classList.remove("selected"));
}

el("start-btn").addEventListener("click", startPractice);
el("submit-btn").addEventListener("click", submitAnswer);
el("next-btn").addEventListener("click", nextScenario);
el("restart-btn").addEventListener("click", restart);

loadCategories();
