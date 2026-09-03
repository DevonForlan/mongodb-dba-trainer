function renderSummary(rows) {
  const counts = { Active: 0, Learning: 0, Mastered: 0 };
  rows.forEach((r) => { counts[r.status] = (counts[r.status] || 0) + 1; });
  document.getElementById("stat-active").textContent = counts.Active;
  document.getElementById("stat-learning").textContent = counts.Learning;
  document.getElementById("stat-mastered").textContent = counts.Mastered;
}

async function loadMistakes() {
  let rows;
  try {
    const res = await fetch("/api/mistakes");
    rows = await res.json();
  } catch (e) {
    UI.toast("Unable to load mistake book. Please refresh the page.", "danger");
    return;
  }

  const body = document.getElementById("mistakes-body");
  const emptyMsg = document.getElementById("empty-message");
  const table = document.getElementById("mistakes-table");
  body.innerHTML = "";

  renderSummary(rows);

  if (rows.length === 0) {
    table.style.display = "none";
    emptyMsg.style.display = "";
    return;
  }
  table.style.display = "";
  emptyMsg.style.display = "none";

  rows.forEach((row) => {
    const tr = document.createElement("tr");

    const questionTd = document.createElement("td");
    questionTd.className = "truncate";
    questionTd.textContent = row.question_text;
    questionTd.title = row.question_text;

    const domainTd = document.createElement("td");
    domainTd.innerHTML = `${row.domain}<div class="text-meta">${row.topic}</div>`;

    const wrongCountTd = document.createElement("td");
    wrongCountTd.className = "num";
    wrongCountTd.textContent = row.wrong_count;

    const streakTd = document.createElement("td");
    streakTd.className = "num";
    streakTd.textContent = row.consecutive_correct;

    const statusTd = document.createElement("td");
    const badge = document.createElement("span");
    badge.className = "badge " + UI.statusClass(row.status);
    badge.textContent = row.status;
    statusTd.appendChild(badge);

    const actionTd = document.createElement("td");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn btn-ghost btn-sm";
    btn.textContent = row.mastered ? "Mark active" : "Mark mastered";
    btn.addEventListener("click", () => toggleMastered(row.question_id, !row.mastered, btn));
    actionTd.appendChild(btn);

    tr.append(questionTd, domainTd, wrongCountTd, streakTd, statusTd, actionTd);
    body.appendChild(tr);
  });
}

async function toggleMastered(questionId, mastered, btnEl) {
  UI.setLoading(btnEl, true);
  try {
    await fetch(`/api/mistakes/${questionId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mastered }),
    });
    await loadMistakes();
  } catch (e) {
    UI.toast("Unable to update this question. Please try again.", "danger");
    UI.setLoading(btnEl, false);
  }
}

loadMistakes();
