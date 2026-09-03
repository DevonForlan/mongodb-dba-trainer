const el = (id) => document.getElementById(id);

const state = {
  labId: new URLSearchParams(window.location.search).get("lab_id"),
  lab: null,
  currentStepIndex: 0,
  previousPrimary: null,
  selectedContainer: null,
  stepPassed: {},
};

const DOCKER_BACKENDS = {
  "replica-set": { prefix: "/api/docker-lab", hasMembers: true },
  security: { prefix: "/api/security-lab-docker", hasMembers: false },
};

function currentBackend() {
  return DOCKER_BACKENDS[state.lab.docker_backend || "replica-set"];
}

function statusBadgeClass(status) {
  return { not_started: "badge-neutral", in_progress: "badge-amber", completed: "badge-green" }[status] || "badge-neutral";
}

function statusBadgeLabel(status) {
  return { not_started: "Not Started", in_progress: "In Progress", completed: "Completed" }[status] || status;
}

async function loadLab() {
  if (!state.labId) {
    el("lab-not-found").classList.remove("hidden");
    return;
  }
  const res = await fetch(`/api/labs/${encodeURIComponent(state.labId)}`);
  if (!res.ok) {
    el("lab-not-found").classList.remove("hidden");
    return;
  }
  state.lab = await res.json();
  el("lab-body").classList.remove("hidden");
  Shell.setHeader(state.lab.title, `${state.lab.domain} · ${state.lab.difficulty}`);

  el("lab-title").textContent = state.lab.title;
  el("lab-domain").textContent = state.lab.domain;
  el("lab-difficulty").textContent = state.lab.difficulty;
  el("lab-difficulty").className = `badge difficulty-${state.lab.difficulty}`;
  el("lab-status-badge").className = `badge ${statusBadgeClass(state.lab.progress.status)}`;
  el("lab-status-badge").textContent = statusBadgeLabel(state.lab.progress.status);

  el("lab-objectives").innerHTML = state.lab.objectives.map((o) => `<li class="text-small">${o}</li>`).join("");
  el("lab-prerequisites").innerHTML = state.lab.prerequisites.map((p) => `<li class="text-small">${p}</li>`).join("");

  el("docker-panel").classList.toggle("hidden", !state.lab.requires_docker);
  if (state.lab.requires_docker) {
    if (currentBackend().hasMembers) loadContainerOptions();
    refreshDockerStatus();
  }

  renderStep();
}

// ---------------------------------------------------------------------------
// Docker infrastructure controls
// ---------------------------------------------------------------------------

async function loadContainerOptions() {
  try {
    const res = await fetch("/api/docker-lab/containers");
    const data = await res.json();
    const select = el("container-select");
    select.innerHTML = (data.containers || [])
      .map((c) => `<option value="${c}">${c}</option>`)
      .join("");
  } catch (e) {
    // container dropdown is only needed for a couple of steps; ignore failures here
  }
}

async function refreshDockerStatus() {
  const backend = currentBackend();
  const res = await fetch(`${backend.prefix}/status`);
  const data = await res.json();

  el("docker-available-badge").className = `badge ${data.docker_available ? "badge-green" : "badge-red"}`;
  el("docker-available-badge").textContent = data.docker_available ? "Docker Available" : "Docker Unavailable";
  el("docker-unavailable-notice").classList.toggle("hidden", data.docker_available);

  const summary = el("docker-status-summary");
  if (!data.docker_available) {
    summary.innerHTML = "";
    return;
  }
  if (backend.hasMembers) {
    const members = data.members || [];
    summary.innerHTML = `
      <div class="metric-card"><div class="metric-value">${members.length}/3</div><div class="metric-label">Members Reporting</div></div>
      <div class="metric-card"><div class="metric-value">${data.primary || "—"}</div><div class="metric-label">Primary</div></div>
      <div class="metric-card"><div class="metric-value">${data.healthy ? "Healthy" : "Degraded"}</div><div class="metric-label">Set Health</div></div>
    `;
  } else {
    summary.innerHTML = `
      <div class="metric-card"><div class="metric-value">${data.running ? "Running" : "Stopped"}</div><div class="metric-label">Container</div></div>
    `;
  }
}

async function startDockerLab() {
  const backend = currentBackend();
  const btn = el("docker-start-btn");
  UI.setLoading(btn, true);
  try {
    const res = await fetch(`${backend.prefix}/start`, { method: "POST" });
    const data = await res.json();
    UI.toast(data.ok ? "Lab environment starting — this can take a minute." : (data.error || data.stderr || "Unable to start the lab environment."), data.ok ? "success" : "danger");
  } finally {
    UI.setLoading(btn, false);
    refreshDockerStatus();
  }
}

async function stopDockerLab() {
  const backend = currentBackend();
  const btn = el("docker-stop-btn");
  UI.setLoading(btn, true);
  try {
    const res = await fetch(`${backend.prefix}/stop`, { method: "POST" });
    const data = await res.json();
    UI.toast(data.ok ? "Lab environment stopped." : (data.error || data.stderr || "Unable to stop the lab environment."), data.ok ? "success" : "danger");
  } finally {
    UI.setLoading(btn, false);
    refreshDockerStatus();
  }
}

async function resetDockerLab() {
  const backend = currentBackend();
  const confirmed = await UI.confirmModal({
    title: "Reset Docker Lab Environment?",
    bodyHtml: "<p>This deletes this lab's own MongoDB Docker volume(s) and starts fresh next time you click Start Lab. It only affects this isolated lab environment — your study progress and question bank are untouched.</p>",
    confirmLabel: "Reset",
    danger: true,
  });
  if (!confirmed) return;

  const btn = el("docker-reset-btn");
  UI.setLoading(btn, true);
  try {
    const res = await fetch(`${backend.prefix}/reset`, { method: "POST" });
    const data = await res.json();
    UI.toast(data.ok ? "Lab environment reset." : (data.error || data.stderr || "Unable to reset the lab environment."), data.ok ? "success" : "danger");
  } finally {
    UI.setLoading(btn, false);
    refreshDockerStatus();
  }
}

// ---------------------------------------------------------------------------
// Step flow
// ---------------------------------------------------------------------------

function needsContainerParam(step) {
  return step.action === "stop_node" || step.action === "start_node";
}

function renderStep() {
  const step = state.lab.steps[state.currentStepIndex];

  el("step-title").textContent = step.title;
  el("step-progress").textContent = `Step ${state.currentStepIndex + 1} of ${state.lab.steps.length}`;
  el("step-instructions").innerHTML = step.instructions.map((i) => `<li class="text-small">${i}</li>`).join("");
  el("hints-body").innerHTML = step.hints.map((h) => `<p class="text-small">${h}</p>`).join("");
  el("hints-body").classList.add("hidden");

  el("container-select-row").classList.toggle("hidden", !needsContainerParam(step));
  if (needsContainerParam(step) && state.selectedContainer) {
    el("container-select").value = state.selectedContainer;
  }

  el("step-result").classList.add("hidden");
  el("prev-step-btn").disabled = state.currentStepIndex === 0;
  el("next-step-btn").disabled = !state.stepPassed[step.step_id];
  el("run-step-btn").textContent = state.stepPassed[step.step_id] ? "Run Again" : "Run This Step";

  el("lab-complete-view").classList.add("hidden");
  document.querySelectorAll(".card").forEach((c) => {
    if (c.id !== "lab-complete-view") c.classList.remove("hidden");
  });
  el("docker-panel").classList.toggle("hidden", !state.lab.requires_docker);
}

function buildParams(step) {
  const params = {};
  if (needsContainerParam(step)) {
    const container = el("container-select").value;
    params.container = container;
    state.selectedContainer = container;
  }
  if (step.step_id === "confirm-new-primary" && state.previousPrimary) {
    params.previous_primary = state.previousPrimary;
  }
  return params;
}

async function runStep() {
  const step = state.lab.steps[state.currentStepIndex];
  const btn = el("run-step-btn");
  UI.setLoading(btn, true);
  let result;
  try {
    const res = await fetch(`/api/labs/${encodeURIComponent(state.labId)}/steps/${encodeURIComponent(step.step_id)}/run`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ params: buildParams(step) }),
    });
    result = await res.json();
  } catch (e) {
    UI.toast("Unable to run this step. Please try again.", "danger");
    return;
  } finally {
    UI.setLoading(btn, false);
  }

  if (result.previous_primary) state.previousPrimary = result.previous_primary;
  state.stepPassed[step.step_id] = !!result.passed;

  el("step-result").classList.remove("hidden");
  const banner = el("step-result-banner");
  banner.textContent = result.passed ? "✓ Looks good" : "✗ Not yet";
  banner.className = "result-banner " + (result.passed ? "correct" : "incorrect");
  el("step-expected-outcome").textContent = "Expected: " + result.expected_outcome;
  el("step-message").textContent = result.message || "";

  el("next-step-btn").disabled = !result.passed;
  el("run-step-btn").textContent = "Run Again";

  if (state.lab.requires_docker) refreshDockerStatus();
}

async function completeLab() {
  await fetch(`/api/labs/${encodeURIComponent(state.labId)}/complete`, { method: "POST" });
  document.querySelectorAll(".card").forEach((c) => {
    if (c.id !== "lab-complete-view") c.classList.add("hidden");
  });
  el("lab-complete-view").classList.remove("hidden");
}

function nextStep() {
  if (state.currentStepIndex < state.lab.steps.length - 1) {
    state.currentStepIndex += 1;
    renderStep();
  } else {
    completeLab();
  }
}

function prevStep() {
  if (state.currentStepIndex > 0) {
    state.currentStepIndex -= 1;
    renderStep();
  }
}

async function resetProgress() {
  const confirmed = await UI.confirmModal({
    title: "Reset My Progress?",
    bodyHtml: "<p>This clears your completion status for this lab. It does not touch the Docker environment or any of your study data.</p>",
    confirmLabel: "Reset",
  });
  if (!confirmed) return;
  await fetch(`/api/labs/${encodeURIComponent(state.labId)}/reset`, { method: "POST" });
  state.currentStepIndex = 0;
  state.stepPassed = {};
  state.previousPrimary = null;
  loadLab();
}

el("hints-toggle").addEventListener("click", () => el("hints-body").classList.toggle("hidden"));
el("run-step-btn").addEventListener("click", runStep);
el("next-step-btn").addEventListener("click", nextStep);
el("prev-step-btn").addEventListener("click", prevStep);
el("reset-progress-btn").addEventListener("click", resetProgress);
el("docker-start-btn").addEventListener("click", startDockerLab);
el("docker-stop-btn").addEventListener("click", stopDockerLab);
el("docker-refresh-btn").addEventListener("click", refreshDockerStatus);
el("docker-reset-btn").addEventListener("click", resetDockerLab);

loadLab();
