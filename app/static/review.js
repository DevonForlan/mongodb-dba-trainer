function renderTable(items) {
  const body = document.getElementById("review-body");
  body.innerHTML = "";

  items.forEach((item) => {
    const tr = document.createElement("tr");

    [
      { text: item.domain },
      { text: item.topic },
      { text: item.next_review_due },
      { text: item.consecutive_correct, num: true },
    ].forEach(({ text, num }) => {
      const td = document.createElement("td");
      if (num) td.className = "num";
      td.textContent = text;
      tr.appendChild(td);
    });

    const statusTd = document.createElement("td");
    const badge = document.createElement("span");
    badge.className = "badge " + UI.statusClass(item.status);
    badge.textContent = item.status;
    statusTd.appendChild(badge);
    tr.appendChild(statusTd);

    body.appendChild(tr);
  });
}

async function loadToday() {
  let data;
  try {
    const res = await fetch("/api/review/today");
    data = await res.json();
  } catch (e) {
    UI.toast("Unable to load today's review. Please refresh the page.", "danger");
    return;
  }

  document.getElementById("due-count-value").textContent = data.due_count;
  document.getElementById("due-count-label").textContent =
    data.due_count === 1 ? "question due today" : "questions due today";
  renderTable(data.items);

  const startBlock = document.getElementById("start-block");
  const emptyBlock = document.getElementById("empty-block");
  if (data.due_count === 0) {
    startBlock.classList.add("hidden");
    emptyBlock.style.display = "";
  } else {
    startBlock.classList.remove("hidden");
    emptyBlock.style.display = "none";
  }
}

async function startDailyReview() {
  const btn = document.getElementById("start-review-btn");
  UI.setLoading(btn, true);
  try {
    const res = await fetch("/api/review/start", { method: "POST" });
    if (!res.ok) {
      UI.toast("Unable to start Daily Review. Please try again.", "danger");
      return;
    }
    const data = await res.json();
    sessionStorage.setItem("dailyReviewSession", JSON.stringify(data));
    window.location.href = "/index.html?mode=daily_review";
  } finally {
    UI.setLoading(btn, false);
  }
}

document.getElementById("start-review-btn").addEventListener("click", startDailyReview);

loadToday();
