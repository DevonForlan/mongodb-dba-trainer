/* App Shell — sidebar + top header, shared by every page so nav/branding only
 * lives in one place. Each HTML page provides two empty mount points:
 *   <aside class="sidebar" id="shell-sidebar"></aside>
 *   <header class="top-header" id="shell-header"></header>
 * and sets `data-page` on <body> to one of the NAV_ITEMS keys below.
 */
const Shell = (() => {
  const ICONS = {
    dashboard:
      '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="8" height="8" rx="1.5"/><rect x="13" y="3" width="8" height="5" rx="1.5"/><rect x="13" y="10" width="8" height="11" rx="1.5"/><rect x="3" y="13" width="8" height="8" rx="1.5"/></svg>',
    readiness:
      '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3a9 9 0 1 0 9 9"/><path d="M12 3v9l6 3"/></svg>',
    practice:
      '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 19.5V6a2 2 0 0 1 2-2h9l5 5v10.5a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2Z"/><path d="M14 4v5h5"/><path d="M8 13h8M8 17h5"/></svg>',
    university:
      '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M2 9l10-5 10 5-10 5L2 9Z"/><path d="M6 11.5V16c0 1.2 2.7 3 6 3s6-1.8 6-3v-4.5"/></svg>',
    review:
      '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l3 2"/><path d="M9 2h6"/></svg>',
    weakness:
      '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 20V10M11 20V4M18 20v-7"/></svg>',
    mistakes:
      '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M6 3h9l3 3v15l-6-3-6 3V3Z"/></svg>',
    "mock-exam":
      '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="4" y="3" width="16" height="18" rx="1.5"/><path d="M8 8h8M8 12h8M8 16h5"/></svg>',
    labs:
      '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M9 2v6L4 19a2 2 0 0 0 1.8 2.9h12.4A2 2 0 0 0 20 19l-5-11V2"/><path d="M9 2h6"/><path d="M7 15h10"/></svg>',
    incidents:
      '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 9v4"/><path d="M12 17h.01"/><path d="M10.3 3.9 2.5 17.5A1.8 1.8 0 0 0 4.1 20.2h15.8a1.8 1.8 0 0 0 1.6-2.7L13.7 3.9a1.7 1.7 0 0 0-3.4 0Z"/></svg>',
    "practical-readiness":
      '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M9 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z"/><path d="M9 8h6M9 12h6M9 16h3"/></svg>',
  };

  const NAV_ITEMS = [
    { key: "dashboard", label: "Dashboard", href: "/dashboard.html" },
    { key: "readiness", label: "Readiness", href: "/readiness.html" },
    { key: "practical-readiness", label: "DBA Report", href: "/practical-readiness.html" },
    { key: "practice", label: "Practice", href: "/index.html" },
    { key: "university", label: "University Review", href: "/university.html", sub: true },
    { key: "review", label: "Daily Review", href: "/review.html" },
    { key: "weakness", label: "Weakness", href: "/weakness.html" },
    { key: "mistakes", label: "Mistake Book", href: "/mistakes.html" },
    { key: "mock-exam", label: "Mock Exam", href: "/mock-exam.html" },
    { key: "labs", label: "Labs", href: "/labs.html" },
    { key: "incidents", label: "Incident Simulator", href: "/incident-simulator.html" },
  ];

  const PAGE_META = {
    dashboard: { title: "Dashboard", desc: "Track certification readiness and study progress" },
    readiness: { title: "Certification Readiness", desc: "An internal study indicator — not an official MongoDB score" },
    practice: { title: "Practice Quiz", desc: "Strengthen your MongoDB DBA knowledge" },
    university: { title: "University Review", desc: "Private, local-only review of MongoDB University course quizzes — separate from Certification Practice" },
    review: { title: "Daily Review", desc: "Spaced repetition for the questions you've missed" },
    weakness: { title: "Weakness Analysis", desc: "See where to focus your study time" },
    mistakes: { title: "Mistake Book", desc: "Track and master the questions you've gotten wrong" },
    "mock-exam": { title: "Mock Exam", desc: "Simulate the MongoDB Associate DBA certification exam" },
    "mock-result": { title: "Mock Exam Result", desc: "Review your performance and plan next steps" },
    labs: { title: "Practical DBA Labs", desc: "Command Trainer and hands-on labs against a local, isolated Docker MongoDB" },
    "command-trainer": { title: "Command Trainer", desc: "Practical MongoDB command scenarios — separate from the certification question bank" },
    "lab-runner": { title: "Lab", desc: "Work through a guided practical lab step by step" },
    "incident-simulator": { title: "Incident Simulator", desc: "Open-ended DBA incident scenarios against a real local Docker MongoDB" },
    "incident-console": { title: "Incident Console", desc: "Observe, act, and resolve a live incident" },
    "practical-readiness": { title: "Practical DBA Report", desc: "An internal indicator combining certification and hands-on evidence — not an official assessment" },
  };

  const BRAND_MARK = `
    <svg class="sidebar-brand-mark" viewBox="0 0 32 32" fill="none">
      <path d="M16 2C10 8 7 14 7 19a9 9 0 0 0 18 0c0-5-3-11-9-17Z" fill="#12b76a"/>
      <path d="M16 6v22" stroke="#0a2540" stroke-width="1.6" stroke-linecap="round"/>
    </svg>`;

  function renderSidebar(activeKey) {
    const el = document.getElementById("shell-sidebar");
    if (!el) return;
    const navHtml = NAV_ITEMS.map((item) => {
      const active = item.key === activeKey ? " active" : "";
      const subCls = item.sub ? " sidebar-nav-sub" : "";
      return `<a class="sidebar-nav-item${subCls}${active}" href="${item.href}"${active ? ' aria-current="page"' : ""}>${ICONS[item.key] || ""}<span>${item.label}</span></a>`;
    }).join("");

    el.innerHTML = `
      <div class="sidebar-brand">
        ${BRAND_MARK}
        <div class="sidebar-brand-text">
          <div class="sidebar-brand-name">MongoDB DBA Trainer</div>
          <div class="sidebar-brand-sub">Certification Learning</div>
        </div>
      </div>
      <div class="sidebar-nav-label">Menu</div>
      <nav class="sidebar-nav">${navHtml}</nav>
      <div class="sidebar-spacer"></div>
      <div class="sidebar-footer">
        <div class="sidebar-stat"><span>Question Bank</span><strong id="sidebar-question-count">—</strong></div>
        <div class="sidebar-stat"><span>Objective Coverage</span><strong id="sidebar-coverage">—</strong></div>
      </div>
    `;

    fetch("/api/dashboard/summary")
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data) return;
        const countEl = document.getElementById("sidebar-question-count");
        const coverageEl = document.getElementById("sidebar-coverage");
        if (countEl && typeof data.question_bank_size === "number") {
          countEl.textContent = data.question_bank_size;
        }
        if (coverageEl && data.objective_coverage) {
          coverageEl.textContent = `${Math.round(data.objective_coverage.coverage_percent)}%`;
        }
      })
      .catch(() => {});
  }

  function renderHeader(pageKey, actionsHtml) {
    const el = document.getElementById("shell-header");
    if (!el) return;
    const meta = PAGE_META[pageKey] || { title: "MongoDB DBA Trainer", desc: "" };
    el.innerHTML = `
      <button class="sidebar-toggle btn btn-ghost btn-sm" id="shell-sidebar-toggle" type="button" aria-label="Toggle navigation">☰</button>
      <div class="top-header-text">
        <h1 class="page-title" id="shell-header-title">${meta.title}</h1>
        <p class="top-header-desc" id="shell-header-desc">${meta.desc}</p>
      </div>
      <div class="top-header-actions" id="shell-header-actions">${actionsHtml || ""}</div>
    `;
    const toggle = document.getElementById("shell-sidebar-toggle");
    const sidebar = document.getElementById("shell-sidebar");
    if (toggle && sidebar) {
      toggle.addEventListener("click", () => sidebar.classList.toggle("open"));
    }
  }

  function setHeader(title, desc) {
    const titleEl = document.getElementById("shell-header-title");
    const descEl = document.getElementById("shell-header-desc");
    if (title !== undefined && titleEl) titleEl.textContent = title;
    if (desc !== undefined && descEl) descEl.textContent = desc;
  }

  function init(actionsHtml) {
    const pageKey = document.body.dataset.page || "";
    renderSidebar(pageKey);
    renderHeader(pageKey, actionsHtml);
    document.title = `${(PAGE_META[pageKey] || {}).title || "MongoDB DBA Trainer"} — MongoDB DBA Trainer`;
  }

  return { init, setHeader };
})();

Shell.init();
