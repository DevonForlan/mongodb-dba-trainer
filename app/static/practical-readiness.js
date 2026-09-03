const el = (id) => document.getElementById(id);

function levelBadgeClass(level) {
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

function renderDimensions(dimensions) {
  const container = el("dimension-list");
  container.innerHTML = "";
  dimensions.forEach((d) => {
    const pct = Math.round(d.score);
    const tone = d.score >= 75 ? "strong" : d.score >= 50 ? "moderate" : "weak";
    const row = document.createElement("div");
    row.className = "progress-row";
    row.innerHTML = `
      <span class="progress-row-label">${d.name}</span>
      <div class="progress-track"><div class="progress-fill tone-${tone}" style="width:${pct}%"></div></div>
      <span class="progress-row-value">${pct}%</span>
    `;
    container.appendChild(row);
    const detail = document.createElement("p");
    detail.className = "text-small text-muted";
    detail.style.margin = "0 0 10px 0";
    detail.textContent = d.detail;
    container.appendChild(detail);
  });
}

function renderNameList(containerId, names, emptyText) {
  const container = el(containerId);
  if (!names.length) {
    container.innerHTML = `<span class="text-small text-muted">${emptyText}</span>`;
    return;
  }
  container.innerHTML = names.map((n) => `<span class="badge badge-neutral" style="margin:2px;">${n}</span>`).join("");
}

function renderWeakDomains(domains) {
  const body = el("weak-domains-body");
  const table = el("weak-domains-table");
  const emptyEl = el("weak-domains-empty");
  body.innerHTML = "";

  const weak = (domains || []).filter((d) => d.level === "Weak" || d.level === "Moderate");
  if (weak.length === 0) {
    table.style.display = "none";
    emptyEl.style.display = "";
    return;
  }
  table.style.display = "";
  emptyEl.style.display = "none";
  weak.forEach((d) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${d.domain}</td>
      <td class="num">${UI.formatPercent(d.accuracy_rate)}</td>
      <td><span class="badge ${UI.levelClass(d.level)}">${d.level}</span></td>
    `;
    body.appendChild(tr);
  });
}

function renderTrainingPlan(recommendations) {
  const list = el("training-plan-list");
  list.innerHTML = "";
  if (!recommendations.length) {
    list.innerHTML = '<li class="text-small text-muted">No recommendations yet — do a bit of practice first.</li>';
    return;
  }
  for (let day = 1; day <= 7; day++) {
    const rec = recommendations[(day - 1) % recommendations.length];
    const li = document.createElement("li");
    li.className = "text-small";
    li.innerHTML = `<strong>Day ${day}:</strong> <a href="${rec.href}">${rec.action}</a> — ${rec.reason}`;
    list.appendChild(li);
  }
}

async function loadReport() {
  let practical, certification;
  try {
    const [practicalRes, certRes] = await Promise.all([fetch("/api/practical-readiness"), fetch("/api/readiness")]);
    practical = await practicalRes.json();
    certification = certRes.ok ? await certRes.json() : null;
  } catch (e) {
    UI.toast("Unable to load the Practical DBA Report. Please refresh the page.", "danger");
    return;
  }

  el("practical-disclaimer").textContent = practical.disclaimer;

  if (practical.level === "Insufficient Evidence") {
    el("insufficient-state").classList.remove("hidden");
    return;
  }
  el("report-body").classList.remove("hidden");

  el("report-level").innerHTML = `<span class="badge ${levelBadgeClass(practical.level)}" style="font-size:0.95rem; padding:5px 14px;">${practical.level}</span>`;
  el("report-score").textContent = `${practical.score} / 100`;
  el("report-confidence").textContent = `${practical.confidence_label} (${practical.confidence})`;

  const notesEl = el("report-gate-notes");
  notesEl.innerHTML = "";
  (practical.gate_notes || []).forEach((note) => {
    const p = document.createElement("p");
    p.className = "text-small";
    p.textContent = "• " + note;
    notesEl.appendChild(p);
  });

  renderDimensions(practical.dimensions);
  renderNameList("strengths-list", practical.strengths, "No strong areas with enough evidence yet.");
  renderNameList("risks-list", practical.risks, "No major risk areas right now.");
  renderNameList("evidence-gaps-list", practical.evidence_gaps, "No evidence gaps — you have enough activity across every dimension.");
  renderWeakDomains(certification ? certification.domains : []);
  renderTrainingPlan(practical.recommendations || []);
}

loadReport();
