function getSessionId() {
  const params = new URLSearchParams(window.location.search);
  return Number(params.get("session_id"));
}

function renderScore(result) {
  document.getElementById("result-score").textContent = `${result.percentage}%`;
  document.getElementById("result-correct").textContent = `${result.correct} / ${result.total_questions}`;
  document.getElementById("result-answered").textContent = `${result.answered} / ${result.unanswered}`;
  document.getElementById("result-time").textContent = UI.formatDuration(result.duration_seconds);
}

function renderBreakdown(domainBreakdown) {
  const body = document.getElementById("breakdown-body");
  body.innerHTML = "";
  domainBreakdown.forEach((entry) => {
    const tr = document.createElement("tr");
    [
      { text: entry.domain },
      { text: `${entry.correct} / ${entry.total}`, num: true },
      { text: `${entry.percentage}%`, num: true },
    ].forEach(({ text, num }) => {
      const td = document.createElement("td");
      if (num) td.className = "num";
      td.textContent = text;
      tr.appendChild(td);
    });
    body.appendChild(tr);
  });
}

function renderReview(items, sessionId) {
  const container = document.getElementById("review-list");
  container.innerHTML = "";

  items.forEach((item, idx) => {
    const disclosure = document.createElement("div");
    disclosure.className = "disclosure";

    const trigger = document.createElement("button");
    trigger.type = "button";
    trigger.className = "disclosure-trigger";
    trigger.setAttribute("aria-expanded", "false");
    const statusBadge = item.is_correct
      ? '<span class="badge level-strong">Correct</span>'
      : (item.user_answer.length ? '<span class="badge level-weak">Incorrect</span>' : '<span class="badge level-not-enough-data">Not answered</span>');
    trigger.innerHTML = `<span>Q${idx + 1} · ${item.domain} / ${item.topic}</span>${statusBadge}`;

    const body = document.createElement("div");
    body.className = "disclosure-body hidden";

    const questionText = document.createElement("div");
    questionText.className = "question-text";
    questionText.textContent = item.question_text;
    body.appendChild(questionText);

    const optionsContainer = document.createElement("div");
    item.options.forEach((optionText, optIdx) => {
      const optEl = document.createElement("div");
      optEl.className = "option";
      if (item.correct_answer.includes(optIdx)) optEl.classList.add("correct");
      else if (item.user_answer.includes(optIdx)) optEl.classList.add("incorrect");

      const span = document.createElement("span");
      const marker = item.user_answer.includes(optIdx) ? "→ " : "";
      span.textContent = marker + optionText;
      optEl.appendChild(span);

      if (item.correct_answer.includes(optIdx) && item.explanation) {
        const note = document.createElement("div");
        note.className = "option-explanation";
        note.textContent = "✓ " + item.explanation;
        optEl.appendChild(note);
      } else if (item.wrong_answer_explanations[String(optIdx)]) {
        const note = document.createElement("div");
        note.className = "option-explanation";
        note.textContent = "✗ " + item.wrong_answer_explanations[String(optIdx)];
        optEl.appendChild(note);
      }

      optionsContainer.appendChild(optEl);
    });
    body.appendChild(optionsContainer);

    const askBtn = document.createElement("button");
    askBtn.type = "button";
    askBtn.className = "btn btn-ghost ask-ai-btn";
    askBtn.textContent = "Ask AI Tutor";
    askBtn.addEventListener("click", () => TutorPanel.open(sessionId, item.question_id));
    body.appendChild(askBtn);

    trigger.addEventListener("click", () => {
      const expanded = trigger.getAttribute("aria-expanded") === "true";
      trigger.setAttribute("aria-expanded", String(!expanded));
      body.classList.toggle("hidden", expanded);
    });

    disclosure.appendChild(trigger);
    disclosure.appendChild(body);
    container.appendChild(disclosure);
  });
}

async function load() {
  const sessionId = getSessionId();
  if (!sessionId) {
    UI.toast("Missing session_id in the URL.", "danger");
    return;
  }

  let result;
  try {
    const finishRes = await fetch(`/api/mock-exam/${sessionId}/finish`, { method: "POST" });
    if (!finishRes.ok) {
      UI.toast("Unable to load your score. Please try again.", "danger");
      return;
    }
    result = await finishRes.json();
  } catch (e) {
    UI.toast("Unable to load your score. Please try again.", "danger");
    return;
  }

  renderScore(result);
  renderBreakdown(result.domain_breakdown);

  try {
    const reviewRes = await fetch(`/api/mock-exam/${sessionId}/review`);
    if (reviewRes.ok) {
      const review = await reviewRes.json();
      renderReview(review.items, sessionId);
    }
  } catch (e) {
    UI.toast("Unable to load question review.", "danger");
  }
}

document.getElementById("back-to-exam-btn").addEventListener("click", () => {
  window.location.href = "/mock-exam.html";
});

load();
