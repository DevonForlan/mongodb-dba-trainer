const RELEVANCE_PRIORITY = { exam_objective: 3, official_learning_path: 2, supporting_documentation: 1, NEEDS_VERIFICATION: 0 };

function levelBadgeClass(level) {
  switch (level) {
    case "Ready":
      return "level-strong";
    case "Nearly Ready":
      return "badge-blue";
    case "Developing":
      return "level-moderate";
    case "Not Ready":
      return "level-weak";
    default:
      return "level-not-enough-data";
  }
}

function statusBadgeClass(status) {
  return UI.levelClass(status);
}

function renderSummary(report) {
  document.getElementById("readiness-level").innerHTML =
    `<span class="badge ${levelBadgeClass(report.level)}" style="font-size:0.95rem; padding:5px 14px;">${report.level}</span>`;
  document.getElementById("readiness-score").textContent = `${report.score} / 100`;
  document.getElementById("readiness-confidence").textContent = `${report.confidence_label} (${report.confidence})`;

  const notesEl = document.getElementById("gate-notes");
  notesEl.innerHTML = "";
  if (report.gate_notes && report.gate_notes.length) {
    report.gate_notes.forEach((note) => {
      const p = document.createElement("p");
      p.className = "text-small";
      p.textContent = "• " + note;
      notesEl.appendChild(p);
    });
  }
}

function renderDomains(domains) {
  const container = document.getElementById("domain-list");
  container.innerHTML = "";
  domains.forEach((d) => {
    const pct = d.accuracy_rate === null ? 0 : Math.round(d.accuracy_rate * 100);
    const row = document.createElement("div");
    row.className = "progress-row";
    row.innerHTML = `
      <span class="progress-row-label">${d.domain}</span>
      <div class="progress-track"><div class="progress-fill tone-${d.level.toLowerCase().replace(/\s+/g, "-")}" style="width:${pct}%"></div></div>
      <span class="progress-row-value">${d.accuracy_rate === null ? "—" : pct + "%"}</span>
      <span class="badge ${statusBadgeClass(d.level)}" style="margin-left:8px;">${d.level}</span>
      <a href="/index.html?domain=${encodeURIComponent(d.domain)}" style="margin-left:8px;"><button class="btn btn-ghost btn-sm" type="button">Practice</button></a>
    `;
    container.appendChild(row);
  });
}

function renderObjectives(objectives) {
  const body = document.getElementById("objective-body");
  const table = document.getElementById("objective-table");
  const emptyEl = document.getElementById("objective-empty");
  body.innerHTML = "";

  const gaps = objectives
    .filter((o) => o.level !== "Strong")
    .sort((a, b) => {
      const relDelta = (RELEVANCE_PRIORITY[b.certification_relevance] ?? 0) - (RELEVANCE_PRIORITY[a.certification_relevance] ?? 0);
      if (relDelta !== 0) return relDelta;
      return (b.weakness_score || 0) - (a.weakness_score || 0);
    })
    .slice(0, 15);

  if (gaps.length === 0) {
    table.style.display = "none";
    emptyEl.style.display = "";
    return;
  }
  table.style.display = "";
  emptyEl.style.display = "none";

  gaps.forEach((o) => {
    const tr = document.createElement("tr");
    const pct = o.accuracy_rate === null ? "—" : `${Math.round(o.accuracy_rate * 100)}%`;
    const relevanceLabel = o.certification_relevance === "NEEDS_VERIFICATION" ? "Unverified" : o.certification_relevance;
    tr.innerHTML = `
      <td>${o.objective_id}</td>
      <td>${o.topic}</td>
      <td class="text-small">${relevanceLabel}</td>
      <td class="num">${o.attempted}</td>
      <td class="num">${pct}</td>
      <td><span class="badge ${statusBadgeClass(o.level)}">${o.level}</span></td>
    `;
    body.appendChild(tr);
  });
}

function renderList(containerId, items, emptyText) {
  const container = document.getElementById(containerId);
  container.innerHTML = "";
  if (!items || items.length === 0) {
    container.innerHTML = `<span class="text-body text-muted">${emptyText}</span>`;
    return;
  }
  items.forEach((label) => {
    const badge = document.createElement("span");
    badge.className = "badge level-strong";
    badge.style.marginRight = "6px";
    badge.style.marginBottom = "6px";
    badge.textContent = label;
    container.appendChild(badge);
  });
}

function renderRisks(risks) {
  const container = document.getElementById("risks-list");
  container.innerHTML = "";
  if (!risks || risks.length === 0) {
    container.innerHTML = '<span class="text-body text-muted">No significant risk areas identified.</span>';
    return;
  }
  risks.forEach((label) => {
    const badge = document.createElement("span");
    badge.className = "badge level-weak";
    badge.style.marginRight = "6px";
    badge.style.marginBottom = "6px";
    badge.textContent = label;
    container.appendChild(badge);
  });
}

function renderChecklist(checklist) {
  const container = document.getElementById("checklist");
  container.innerHTML = "";
  checklist.forEach((item) => {
    const row = document.createElement("div");
    row.style.cssText = "display:flex; align-items:center; gap:8px; padding:6px 0;";
    row.innerHTML = `<span style="font-weight:700; color: ${item.done ? "var(--color-success)" : "var(--color-text-faint)"};">${item.done ? "✓" : "✗"}</span><span class="text-body">${item.label}</span>`;
    container.appendChild(row);
  });
}

function renderRecommendations(recommendations) {
  const container = document.getElementById("recommendation-list");
  container.innerHTML = "";
  if (!recommendations || recommendations.length === 0) {
    container.innerHTML = '<li class="text-body text-muted">No specific actions right now — keep up the consistent practice.</li>';
    return;
  }
  recommendations.forEach((rec) => {
    const li = document.createElement("li");
    li.className = "text-body";
    li.textContent = rec;
    container.appendChild(li);
  });
}

async function load() {
  let report;
  try {
    const res = await fetch("/api/readiness");
    report = await res.json();
  } catch (e) {
    UI.toast("Unable to load readiness data. Please refresh the page.", "danger");
    return;
  }

  if (report.level === "Insufficient Evidence") {
    document.getElementById("insufficient-state").classList.remove("hidden");
    document.getElementById("readiness-body").classList.add("hidden");
    return;
  }
  document.getElementById("insufficient-state").classList.add("hidden");
  document.getElementById("readiness-body").classList.remove("hidden");

  renderSummary(report);
  renderDomains(report.domains);
  renderObjectives(report.objectives);
  renderList("strengths-list", report.strengths, "No standout strengths yet — keep practicing across all domains.");
  renderRisks(report.risks);
  renderChecklist(report.checklist);
  renderRecommendations(report.recommendations);
}

load();
