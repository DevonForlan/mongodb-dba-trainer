const el = (id) => document.getElementById(id);

function statusBadge(status) {
  const map = {
    not_started: { cls: "badge-neutral", label: "Not Started" },
    in_progress: { cls: "badge-amber", label: "In Progress" },
    completed: { cls: "badge-green", label: "Completed" },
  };
  const m = map[status] || map.not_started;
  return `<span class="badge ${m.cls}">${m.label}</span>`;
}

async function loadCommandTrainerStats() {
  try {
    const res = await fetch("/api/command-trainer/stats");
    if (!res.ok) return;
    const data = await res.json();
    const container = el("command-trainer-stats");
    container.innerHTML = `
      <div class="metric-card"><div class="metric-value">${data.total}</div><div class="metric-label">Attempts</div></div>
      <div class="metric-card"><div class="metric-value">${UI.formatPercent(data.total ? data.accuracy : null)}</div><div class="metric-label">Accuracy</div></div>
      <div class="metric-card"><div class="metric-value">${data.by_category.length}</div><div class="metric-label">Categories Practiced</div></div>
    `;
  } catch (e) {
    // stats are a nice-to-have on this page; silently skip if unavailable
  }
}

async function loadLabs() {
  let labs = [];
  try {
    const res = await fetch("/api/labs");
    const data = await res.json();
    labs = data.labs || [];
  } catch (e) {
    UI.toast("Unable to load labs. Please refresh the page.", "danger");
    return;
  }

  const grid = el("labs-grid");
  const empty = el("labs-empty");
  grid.innerHTML = "";

  if (labs.length === 0) {
    empty.classList.remove("hidden");
    return;
  }
  empty.classList.add("hidden");

  labs.forEach((lab) => {
    const card = document.createElement("a");
    card.href = `/lab-runner.html?lab_id=${encodeURIComponent(lab.lab_id)}`;
    card.style.textDecoration = "none";
    card.className = "domain-card";
    card.style.flexDirection = "column";
    card.style.alignItems = "flex-start";
    card.style.gap = "8px";
    card.style.minHeight = "120px";
    card.innerHTML = `
      <div class="domain-card-name">${lab.title}</div>
      <div style="display:flex; gap:6px; flex-wrap:wrap;">
        <span class="badge badge-neutral">${lab.domain}</span>
        <span class="badge difficulty-${lab.difficulty}">${lab.difficulty}</span>
        ${lab.requires_docker ? '<span class="badge badge-blue">Docker</span>' : ""}
      </div>
      <div class="text-small text-muted">${lab.step_count} steps</div>
      ${statusBadge(lab.status)}
    `;
    grid.appendChild(card);
  });
}

loadCommandTrainerStats();
loadLabs();
