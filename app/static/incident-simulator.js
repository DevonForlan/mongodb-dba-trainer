const el = (id) => document.getElementById(id);

function statusBadge(status, resolved) {
  if (status === "resolved" && resolved) return '<span class="badge badge-green">Resolved</span>';
  if (status === "resolved") return '<span class="badge badge-amber">Attempted</span>';
  if (status === "in_progress") return '<span class="badge badge-amber">In Progress</span>';
  if (status === "abandoned") return '<span class="badge badge-neutral">Abandoned</span>';
  return '<span class="badge badge-neutral">Not Started</span>';
}

async function loadIncidents() {
  let incidents = [];
  try {
    const res = await fetch("/api/incidents");
    const data = await res.json();
    incidents = data.incidents || [];
  } catch (e) {
    UI.toast("Unable to load incidents. Please refresh the page.", "danger");
    return;
  }

  const grid = el("incidents-grid");
  grid.innerHTML = "";
  incidents.forEach((incident) => {
    const card = document.createElement("a");
    card.href = `/incident-console.html?incident_id=${encodeURIComponent(incident.incident_id)}`;
    card.style.textDecoration = "none";
    card.className = "domain-card";
    card.style.flexDirection = "column";
    card.style.alignItems = "flex-start";
    card.style.gap = "8px";
    card.style.minHeight = "110px";
    card.innerHTML = `
      <div class="domain-card-name">${incident.title}</div>
      <div style="display:flex; gap:6px; flex-wrap:wrap;">
        <span class="badge badge-neutral">${incident.domain}</span>
        <span class="badge difficulty-${incident.difficulty}">${incident.difficulty}</span>
      </div>
      ${statusBadge(incident.status, incident.resolved)}
    `;
    grid.appendChild(card);
  });
}

loadIncidents();
