const RING_CIRCUMFERENCE = 326.7;

function accuracyTone(accuracy) {
  if (accuracy === null || accuracy === undefined) return "not-enough-data";
  if (accuracy >= 0.75) return "strong";
  if (accuracy >= 0.5) return "moderate";
  return "weak";
}

function setReadinessRing(score) {
  const offset = RING_CIRCUMFERENCE * (1 - score / 100);
  document.getElementById("readiness-ring-fill").style.strokeDashoffset = String(offset);
  document.getElementById("readiness-ring-value").textContent = Math.round(score);
}

function levelHeroTone(level) {
  if (level === "Ready") return "strong";
  if (level === "Not Ready") return "weak";
  return "moderate"; // Developing / Nearly Ready — both read as "in progress"
}

function renderHero(summary) {
  const readiness = summary.readiness;
  const heroEl = document.getElementById("readiness-hero");
  const emptyEl = document.getElementById("readiness-hero-empty");

  if (!readiness || readiness.level === "Insufficient Evidence") {
    heroEl.classList.add("hidden");
    emptyEl.classList.remove("hidden");
    return;
  }
  emptyEl.classList.add("hidden");
  heroEl.classList.remove("hidden");

  setReadinessRing(readiness.score);
  document.getElementById("readiness-ring-fill").style.stroke =
    readiness.level === "Ready" ? "#12b76a" : readiness.level === "Not Ready" ? "#e5484d" : "#f5a623";

  document.getElementById("readiness-headline").textContent = `${readiness.level} — ${readiness.score} / 100`;

  const mainFocus = readiness.risks && readiness.risks.length ? readiness.risks[0] : null;
  let sub = `Confidence: ${readiness.confidence_label}.`;
  sub += mainFocus ? ` Main focus: ${mainFocus}.` : " No major risk areas right now.";
  document.getElementById("readiness-sub").textContent = sub;
}

function setMetric(id, value, isEmpty) {
  const el = document.getElementById(id);
  el.textContent = value;
  el.classList.toggle("is-empty", Boolean(isEmpty));
}

function renderMetrics(summary) {
  setMetric("metric-question-bank", summary.question_bank_size);
  setMetric("metric-coverage", `${Math.round(summary.objective_coverage.coverage_percent)}%`);
  setMetric("metric-review-due", summary.daily_review.due_count);

  const accuracy = summary.overall.overall_accuracy_rate;
  setMetric("metric-accuracy", UI.formatPercent(accuracy), accuracy === null);

  const lastMock = summary.mock_exam_history[0];
  setMetric("metric-last-mock", lastMock ? `${lastMock.score}%` : "No attempts yet", !lastMock);
}

function aggregateByDomain(topics) {
  const byDomain = new Map();
  topics.forEach((t) => {
    if (!byDomain.has(t.domain)) byDomain.set(t.domain, { domain: t.domain, attempted: 0, correct: 0 });
    const entry = byDomain.get(t.domain);
    entry.attempted += t.attempted;
    entry.correct += t.correct;
  });
  return Array.from(byDomain.values())
    .map((d) => ({ domain: d.domain, attempted: d.attempted, accuracy: d.attempted ? d.correct / d.attempted : null }))
    .sort((a, b) => a.domain.localeCompare(b.domain));
}

function renderDomainProgress(topics) {
  const container = document.getElementById("domain-progress");
  const emptyEl = document.getElementById("domain-progress-empty");
  container.innerHTML = "";

  const domains = aggregateByDomain(topics);
  const withData = domains.filter((d) => d.attempted > 0);
  if (withData.length === 0) {
    emptyEl.style.display = "";
    return;
  }
  emptyEl.style.display = "none";

  domains.forEach((d) => {
    const row = document.createElement("div");
    row.className = "progress-row";
    const pct = d.accuracy === null ? 0 : Math.round(d.accuracy * 100);
    row.innerHTML = `
      <span class="progress-row-label">${d.domain}</span>
      <div class="progress-track"><div class="progress-fill tone-${accuracyTone(d.accuracy)}" style="width:${pct}%"></div></div>
      <span class="progress-row-value">${d.accuracy === null ? "—" : pct + "%"}</span>
    `;
    container.appendChild(row);
  });
}

function renderFocusAreas(topics) {
  const container = document.getElementById("focus-list");
  const emptyEl = document.getElementById("focus-empty");
  container.innerHTML = "";

  const weak = topics
    .filter((t) => t.level === "Weak" || t.level === "Moderate")
    .sort((a, b) => b.weakness_score - a.weakness_score)
    .slice(0, 3);

  if (weak.length === 0) {
    emptyEl.style.display = "";
    return;
  }
  emptyEl.style.display = "none";

  weak.forEach((t) => {
    const item = document.createElement("div");
    item.className = "focus-item";
    item.innerHTML = `
      <div>
        <div class="focus-item-name">${t.topic}</div>
        <div class="focus-item-sub text-muted">${t.domain} · ${UI.formatPercent(t.accuracy_rate)} accuracy</div>
      </div>
      <span class="badge ${UI.levelClass(t.level)}">${t.level}</span>
    `;
    container.appendChild(item);
  });
}

function renderMockHistory(history) {
  const body = document.getElementById("mock-history-body");
  const emptyEl = document.getElementById("mock-history-empty");
  const table = document.getElementById("mock-history-table");
  body.innerHTML = "";

  if (history.length === 0) {
    table.style.display = "none";
    emptyEl.style.display = "";
    return;
  }
  table.style.display = "";
  emptyEl.style.display = "none";

  history.forEach((row) => {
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

function practicalLevelBadgeClass(level) {
  switch (level) {
    case "Ready":
      return "level-strong";
    case "Nearly Ready":
      return "badge-blue";
    case "Developing":
      return "level-moderate";
    case "Beginner":
      return "level-weak";
    default:
      return "level-not-enough-data";
  }
}

function renderPracticalReadiness(practical, recommendations) {
  document.getElementById("practical-level").innerHTML =
    `<span class="badge ${practicalLevelBadgeClass(practical.level)}" style="font-size:0.9rem; padding:4px 12px;">${practical.level}</span>`;
  document.getElementById("practical-score").textContent = practical.level === "Insufficient Evidence" ? "—" : `${practical.score} / 100`;

  const top = recommendations && recommendations[0];
  document.getElementById("practical-top-recommendation").innerHTML = top
    ? `<a href="${top.href}"><button class="btn btn-primary btn-sm" type="button">${top.action}</button></a> <span class="text-small text-muted">${top.reason}</span>`
    : '<span class="text-small text-muted">No recommendation yet.</span>';
}

function renderPracticalProgressMetrics(commandTrainer, labs, incidents) {
  setMetric("metric-command-trainer", commandTrainer.total ? UI.formatPercent(commandTrainer.accuracy) : "No attempts yet", !commandTrainer.total);

  const labsCompleted = labs.filter((l) => l.status === "completed").length;
  setMetric("metric-labs", `${labsCompleted} / ${labs.length}`, labsCompleted === 0);

  const incidentsResolved = incidents.filter((i) => i.resolved).length;
  setMetric("metric-incidents", `${incidentsResolved} / ${incidents.length}`, incidentsResolved === 0);
}

function renderMistakeBook(mistakeBook) {
  document.getElementById("stat-active").textContent = mistakeBook.Active;
  document.getElementById("stat-learning").textContent = mistakeBook.Learning;
  document.getElementById("stat-mastered").textContent = mistakeBook.Mastered;
}

async function reviewWeakAreas() {
  const btn = document.getElementById("hero-weak-areas-btn");
  UI.setLoading(btn, true);
  try {
    const res = await fetch("/api/stats/weaknesses");
    const weaknesses = await res.json();
    if (weaknesses.length === 0) {
      UI.toast("Not enough weakness data to build a review yet.");
      return;
    }
    const topicIds = weaknesses.slice(0, 3).map((w) => w.topic_id);
    sessionStorage.setItem("weakReviewTopicIds", JSON.stringify(topicIds));
    window.location.href = "/index.html?mode=weak_review";
  } catch (e) {
    UI.toast("Unable to start weak-area review. Please try again.", "danger");
  } finally {
    UI.setLoading(btn, false);
  }
}

async function loadDashboard() {
  try {
    const res = await fetch("/api/dashboard/summary");
    if (!res.ok) throw new Error("bad response");
    const data = await res.json();

    renderHero(data);
    renderMetrics(data);
    renderPracticalReadiness(data.practical_readiness, data.recommendations);
    renderPracticalProgressMetrics(data.command_trainer, data.labs, data.incidents);
    renderDomainProgress(data.weakness_overview);
    renderFocusAreas(data.weakness_overview);
    renderMockHistory(data.mock_exam_history);
    renderMistakeBook(data.mistake_book);
  } catch (e) {
    UI.toast("Unable to load dashboard data. Please refresh the page.", "danger");
  }
}

document.getElementById("hero-weak-areas-btn").addEventListener("click", reviewWeakAreas);

loadDashboard();
