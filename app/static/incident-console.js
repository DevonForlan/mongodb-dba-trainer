const el = (id) => document.getElementById(id);

const DOCKER_BACKENDS = {
  "replica-set": { prefix: "/api/docker-lab", hasMembers: true },
  security: { prefix: "/api/security-lab-docker", hasMembers: false },
};

const state = {
  incidentId: new URLSearchParams(window.location.search).get("incident_id"),
  incident: null,
  attempt: null,
};

function backend() {
  return DOCKER_BACKENDS[(state.incident && state.incident.docker_backend) || "replica-set"];
}

function riskBadge(risk) {
  return risk === "risky" ? '<span class="badge badge-red">risky</span>' : '<span class="badge badge-green">safe</span>';
}

async function loadIncident() {
  if (!state.incidentId) {
    el("incident-not-found").classList.remove("hidden");
    return;
  }
  const res = await fetch(`/api/incidents/${encodeURIComponent(state.incidentId)}`);
  if (!res.ok) {
    el("incident-not-found").classList.remove("hidden");
    return;
  }
  const data = await res.json();
  state.incident = data.incident;
  state.attempt = data.active_attempt;

  el("incident-body").classList.remove("hidden");
  Shell.setHeader(state.incident.title, `${state.incident.domain} · ${state.incident.difficulty}`);

  el("incident-title").textContent = state.incident.title;
  el("incident-domain").textContent = state.incident.domain;
  el("incident-difficulty").textContent = state.incident.difficulty;
  el("incident-difficulty").className = `badge difficulty-${state.incident.difficulty}`;
  el("incident-scenario").textContent = state.incident.scenario;
  el("incident-symptoms").innerHTML = state.incident.symptoms.map((s) => `<li class="text-small">${s}</li>`).join("");
  el("incident-objectives").innerHTML = state.incident.objectives.map((o) => `<li class="text-small">${o}</li>`).join("");
  el("hints-list").innerHTML = state.incident.hints.map((h) => `<p class="text-small">${h}</p>`).join("");

  loadTargetOptions();
  refreshEnvironmentStatus();

  if (state.attempt) {
    el("start-incident-btn").classList.add("hidden");
    el("abandon-incident-btn").classList.remove("hidden");
    el("console-active").classList.remove("hidden");
    renderObservationsAndActions();
    renderTimeline();
  } else {
    el("start-incident-btn").classList.remove("hidden");
    el("abandon-incident-btn").classList.add("hidden");
    el("console-active").classList.add("hidden");
  }
}

// ---------------------------------------------------------------------------
// Environment (Docker) controls — same pattern as lab-runner.js
// ---------------------------------------------------------------------------

async function loadTargetOptions() {
  if (backend().prefix !== "/api/docker-lab") return;
  try {
    const res = await fetch("/api/docker-lab/containers");
    const data = await res.json();
    el("target-select").innerHTML = (data.containers || []).map((c) => `<option value="${c}">${c}</option>`).join("");
  } catch (e) {
    // non-fatal — only a couple of actions need this dropdown
  }
}

async function refreshEnvironmentStatus() {
  const b = backend();
  const res = await fetch(`${b.prefix}/status`);
  const data = await res.json();

  el("env-available-badge").className = `badge ${data.docker_available ? "badge-green" : "badge-red"}`;
  el("env-available-badge").textContent = data.docker_available ? "Docker Available" : "Docker Unavailable";
  el("env-unavailable-notice").classList.toggle("hidden", data.docker_available);

  const summary = el("env-status-summary");
  if (!data.docker_available) {
    summary.innerHTML = "";
    return;
  }
  if (b.hasMembers) {
    const members = data.members || [];
    summary.innerHTML = `
      <div class="metric-card"><div class="metric-value">${members.length}/3</div><div class="metric-label">Members Reporting</div></div>
      <div class="metric-card"><div class="metric-value">${data.primary || "—"}</div><div class="metric-label">Primary</div></div>
      <div class="metric-card"><div class="metric-value">${data.healthy ? "Healthy" : "Degraded"}</div><div class="metric-label">Set Health</div></div>
    `;
  } else {
    summary.innerHTML = `<div class="metric-card"><div class="metric-value">${data.running ? "Running" : "Stopped"}</div><div class="metric-label">Container</div></div>`;
  }
}

async function startEnvironment() {
  const btn = el("env-start-btn");
  UI.setLoading(btn, true);
  try {
    const res = await fetch(`${backend().prefix}/start`, { method: "POST" });
    const data = await res.json();
    UI.toast(data.ok ? "Environment starting — this can take a minute." : (data.error || data.stderr || "Unable to start."), data.ok ? "success" : "danger");
  } finally {
    UI.setLoading(btn, false);
    refreshEnvironmentStatus();
  }
}

async function resetEnvironment() {
  const confirmed = await UI.confirmModal({
    title: "Reset Docker Environment?",
    bodyHtml: "<p>This deletes this environment's own Docker volume(s) and starts fresh next time. It does not affect your study data or other labs/incidents on a different environment.</p>",
    confirmLabel: "Reset",
    danger: true,
  });
  if (!confirmed) return;
  const btn = el("env-reset-btn");
  UI.setLoading(btn, true);
  try {
    const res = await fetch(`${backend().prefix}/reset`, { method: "POST" });
    const data = await res.json();
    UI.toast(data.ok ? "Environment reset." : (data.error || data.stderr || "Unable to reset."), data.ok ? "success" : "danger");
  } finally {
    UI.setLoading(btn, false);
    refreshEnvironmentStatus();
  }
}

// ---------------------------------------------------------------------------
// Console: observations / actions / timeline
// ---------------------------------------------------------------------------

function needsTarget(entry) {
  return !!entry.requires_target;
}

function renderObservationsAndActions() {
  const anyNeedsTarget = state.incident.observations.some(needsTarget) || state.incident.available_actions.some(needsTarget);
  el("target-select-row").classList.toggle("hidden", !anyNeedsTarget);

  const obsContainer = el("observations-buttons");
  obsContainer.innerHTML = "";
  state.incident.observations.forEach((o) => {
    const btn = document.createElement("button");
    btn.className = "btn btn-secondary btn-sm";
    btn.type = "button";
    btn.textContent = o.label;
    btn.addEventListener("click", () => runEntry("observe", o.observation_id, needsTarget(o)));
    obsContainer.appendChild(btn);
  });

  const actContainer = el("actions-buttons");
  actContainer.innerHTML = "";
  state.incident.available_actions.forEach((a) => {
    const wrapper = document.createElement("span");
    wrapper.style.display = "inline-flex";
    wrapper.style.alignItems = "center";
    wrapper.style.gap = "4px";
    const btn = document.createElement("button");
    btn.className = "btn btn-secondary btn-sm";
    btn.type = "button";
    btn.textContent = a.label;
    btn.addEventListener("click", () => runEntry("act", a.action_id, needsTarget(a)));
    wrapper.appendChild(btn);
    wrapper.insertAdjacentHTML("beforeend", riskBadge(a.risk));
    actContainer.appendChild(wrapper);
  });
}

async function runEntry(kind, entryId, requiresTarget) {
  const params = {};
  if (requiresTarget) {
    params.container = el("target-select").value;
  }
  const path = kind === "observe" ? "observe" : "act";
  let result;
  try {
    const res = await fetch(`/api/incidents/${encodeURIComponent(state.incidentId)}/${path}/${encodeURIComponent(entryId)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ params }),
    });
    if (!res.ok) {
      const err = await res.json();
      UI.toast(err.detail || "That didn't work. Please try again.", "danger");
      return;
    }
    result = await res.json();
  } catch (e) {
    UI.toast("Unable to reach the server. Please try again.", "danger");
    return;
  }

  el("system-response").textContent = JSON.stringify(result.entry.result, null, 2);

  const attemptRes = await fetch(`/api/incidents/${encodeURIComponent(state.incidentId)}`);
  const attemptData = await attemptRes.json();
  state.attempt = attemptData.active_attempt;
  renderTimeline();
  refreshEnvironmentStatus();
}

function renderTimeline() {
  const list = el("timeline-list");
  list.innerHTML = "";
  if (!state.attempt || !state.attempt.timeline.length) {
    list.innerHTML = '<p class="text-small text-muted">Nothing recorded yet.</p>';
    return;
  }
  state.attempt.timeline.forEach((entry) => {
    if (entry.type === "setup") return;
    const ok = entry.result && entry.result.ok;
    const row = document.createElement("div");
    row.className = "progress-row";
    row.innerHTML = `
      <span class="badge badge-neutral">${entry.type}</span>
      <span class="progress-row-label" style="width:auto; flex:1;">${entry.label}</span>
      ${entry.risk ? riskBadge(entry.risk) : ""}
      <span class="badge ${ok ? "badge-green" : "badge-red"}">${ok ? "ok" : "failed"}</span>
      <span class="text-meta">${entry.timestamp}</span>
    `;
    list.appendChild(row);
  });
}

// ---------------------------------------------------------------------------
// Lifecycle actions
// ---------------------------------------------------------------------------

async function startIncident() {
  const btn = el("start-incident-btn");
  UI.setLoading(btn, true);
  try {
    const res = await fetch(`/api/incidents/${encodeURIComponent(state.incidentId)}/start`, { method: "POST" });
    if (!res.ok) {
      UI.toast("Unable to start this incident. Please try again.", "danger");
      return;
    }
  } finally {
    UI.setLoading(btn, false);
  }
  await loadIncident();
}

async function abandonIncident() {
  await fetch(`/api/incidents/${encodeURIComponent(state.incidentId)}/abandon`, { method: "POST" });
  await loadIncident();
}

async function resolveIncident() {
  const btn = el("resolve-incident-btn");
  UI.setLoading(btn, true);
  let result;
  try {
    const res = await fetch(`/api/incidents/${encodeURIComponent(state.incidentId)}/resolve`, { method: "POST" });
    if (!res.ok) {
      UI.toast("Unable to resolve this incident. Please try again.", "danger");
      return;
    }
    result = await res.json();
  } finally {
    UI.setLoading(btn, false);
  }
  renderReview(result);
}

function renderReview(result) {
  el("console-active").classList.add("hidden");
  el("review-view").classList.remove("hidden");

  const evaluation = result.attempt.evaluation;
  const timeline = result.attempt.timeline.filter((e) => e.type !== "setup");
  const debrief = result.debrief;

  el("review-disclaimer").textContent = evaluation.disclaimer;

  el("review-criteria").innerHTML = evaluation.criteria
    .map(
      (c) => `
      <div class="progress-row">
        <span class="badge ${c.passed ? "badge-green" : "badge-red"}">${c.passed ? "✓" : "✗"}</span>
        <span class="progress-row-label" style="width:180px;">${c.criterion}</span>
        <span class="text-small">${c.detail}</span>
      </div>`
    )
    .join("") + `<p class="text-small text-muted" style="margin-top:8px;">Score: ${evaluation.score}</p>`;

  const observed = timeline.filter((e) => e.type === "observe");
  const did = timeline.filter((e) => e.type === "action");

  el("review-observed").innerHTML = observed.length
    ? observed.map((e) => `<li class="text-small">${e.label} — ${e.result && e.result.ok ? "succeeded" : "failed"}</li>`).join("")
    : '<li class="text-small text-muted">Nothing observed.</li>';

  el("review-did").innerHTML = did.length
    ? did
        .map(
          (e) =>
            `<li class="text-small">${e.label} (${e.risk}) — ${e.result && e.result.ok ? "succeeded" : "failed"}${
              debrief.notes && debrief.notes[e.id] ? ` — <em>${debrief.notes[e.id]}</em>` : ""
            }</li>`
        )
        .join("")
    : '<li class="text-small text-muted">No action taken.</li>';

  const recovery = evaluation.criteria.find((c) => c.criterion === "Recovery");
  el("review-happened").textContent = (recovery && recovery.detail) || (evaluation.resolved ? "Resolved." : "Not resolved.");

  el("review-should-have").innerHTML = (debrief.correct_approach || []).map((step) => `<li class="text-small">${step}</li>`).join("");
}

async function resetIncident() {
  const confirmed = await UI.confirmModal({
    title: "Reset My Progress?",
    bodyHtml: "<p>This clears your attempt history for this incident. It does not touch the Docker environment or any of your study data.</p>",
    confirmLabel: "Reset",
  });
  if (!confirmed) return;
  await fetch(`/api/incidents/${encodeURIComponent(state.incidentId)}/reset`, { method: "POST" });
  el("review-view").classList.add("hidden");
  await loadIncident();
}

el("start-incident-btn").addEventListener("click", startIncident);
el("abandon-incident-btn").addEventListener("click", abandonIncident);
el("resolve-incident-btn").addEventListener("click", resolveIncident);
el("reset-incident-btn").addEventListener("click", resetIncident);
el("review-reset-btn").addEventListener("click", resetIncident);
el("env-start-btn").addEventListener("click", startEnvironment);
el("env-refresh-btn").addEventListener("click", refreshEnvironmentStatus);
el("env-reset-btn").addEventListener("click", resetEnvironment);

loadIncident();
