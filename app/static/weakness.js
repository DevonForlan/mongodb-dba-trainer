function renderChart(rows) {
  const container = document.getElementById("weakness-chart");
  const emptyMsg = document.getElementById("chart-empty");
  container.innerHTML = "";

  const withData = rows.filter((r) => r.weakness_score !== null);
  if (withData.length === 0) {
    emptyMsg.style.display = "";
    return;
  }
  emptyMsg.style.display = "none";

  withData
    .slice()
    .sort((a, b) => b.weakness_score - a.weakness_score)
    .forEach((row) => {
      const rowEl = document.createElement("div");
      rowEl.className = "progress-row";
      rowEl.innerHTML = `
        <span class="progress-row-label">${row.topic}</span>
        <div class="progress-track"><div class="progress-fill tone-${row.level.toLowerCase().replace(/\s+/g, "-")}" style="width:${row.weakness_score}%"></div></div>
        <span class="progress-row-value">${row.weakness_score}</span>
      `;
      container.appendChild(rowEl);
    });
}

function renderTable(rows) {
  const body = document.getElementById("weakness-body");
  body.innerHTML = "";

  rows.forEach((row) => {
    const tr = document.createElement("tr");

    [
      { text: row.domain },
      { text: row.topic },
      { text: row.attempted, num: true },
      { text: row.correct, num: true },
      { text: UI.formatPercent(row.accuracy_rate), num: true },
    ].forEach(({ text, num }) => {
      const td = document.createElement("td");
      if (num) td.className = "num";
      td.textContent = text;
      tr.appendChild(td);
    });

    const scoreTd = document.createElement("td");
    scoreTd.className = "num";
    scoreTd.textContent = row.weakness_score === null ? "—" : row.weakness_score;
    tr.appendChild(scoreTd);

    const levelTd = document.createElement("td");
    const badge = document.createElement("span");
    badge.className = "badge " + UI.levelClass(row.level);
    badge.textContent = row.level;
    levelTd.appendChild(badge);
    tr.appendChild(levelTd);

    body.appendChild(tr);
  });
}

async function loadWeaknessStats() {
  try {
    const res = await fetch("/api/stats/topics");
    const rows = await res.json();
    renderChart(rows);
    renderTable(rows);
  } catch (e) {
    UI.toast("Unable to load weakness data. Please refresh the page.", "danger");
  }
}

async function reviewWeakAreas() {
  const btn = document.getElementById("review-btn");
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

document.getElementById("review-btn").addEventListener("click", reviewWeakAreas);

loadWeaknessStats();
