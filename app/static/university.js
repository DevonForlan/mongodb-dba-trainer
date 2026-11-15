/* University Review page. Talks only to /api/university/* (local-only data), never to the
 * Certification Practice endpoints. All question text is inserted via textContent (it is
 * third-party content collected locally), never innerHTML. */
const U = {
  courses: [],
  list: [],          // current filtered list (ordered review)
  index: -1,         // position in list (ordered mode)
  mode: "ordered",   // "ordered" | "random"
  history: [],       // random-mode back stack of fingerprints
  seen: [],          // random-mode already-shown fingerprints
  current: null,
  answered: false,
};
const $ = (id) => document.getElementById(id);
const show = (id, on) => $(id).classList.toggle("hidden", !on);

async function api(path, opts) {
  const res = await fetch("/api/university" + path, opts);
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail || detail; } catch (_) {}
    throw new Error(detail);
  }
  return res.json();
}
const post = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

function filters() {
  return { course: $("f-course").value, unit: $("f-unit").value, lesson: $("f-lesson").value, status: $("f-status").value, provenance: $("f-prov").value, q: $("f-q").value.trim() };
}
function qs(obj) {
  const p = new URLSearchParams();
  Object.entries(obj).forEach(([k, v]) => { if (v) p.set(k, v); });
  const s = p.toString();
  return s ? "?" + s : "";
}

function showEmpty(title, detail) {
  ["setup-view", "list-view", "quiz-view"].forEach((v) => show(v, false));
  $("empty-title").textContent = title;
  $("empty-detail").textContent = detail;
  show("empty-view", true);
}

async function init() {
  Shell.init();
  let status;
  try {
    status = await api("/status");
  } catch (e) {
    return showEmpty("University Review is unavailable", "The local University store could not be reached: " + e.message);
  }
  if (!status.available) {
    if (status.reason === "error") return showEmpty("University data could not be read", "The local store reported an error (" + (status.detail || "unknown") + "). Certification Practice is unaffected.");
    return showEmpty("No University data yet",
      "Nothing has been collected into local_data/mongodb_university/ yet. Collect questions from your own logged-in MongoDB University session (see docs/university-review-implementation.md), then reload this page.");
  }
  try { U.courses = await api("/courses"); } catch (_) { U.courses = []; }
  fillCourses();
  ["f-course", "f-unit", "f-lesson", "f-status", "f-prov"].forEach((id) => $(id).addEventListener("change", onFilterChange));
  $("f-q").addEventListener("input", debounce(refreshList, 250));
  $("start-btn").addEventListener("click", () => startOrdered(0));
  $("random-btn").addEventListener("click", startRandom);
  $("submit-btn").addEventListener("click", submit);
  $("reveal-btn").addEventListener("click", revealOnly);
  $("next-btn").addEventListener("click", next);
  $("prev-btn").addEventListener("click", prev);
  $("back-btn").addEventListener("click", backToList);
  $("reviewed-cb").addEventListener("change", toggleReviewed);
  show("setup-view", true);
  const pc = status.provenance || {};
  const names = { platform_verified: "platform", official_source_verified: "official source", runtime_verified: "runtime", research_inferred: "inferred", ambiguous: "ambiguous", unresolved: "no answer" };
  $("uni-evidence").textContent = "Answer evidence: " + Object.keys(names).filter((k) => pc[k]).map((k) => `${pc[k]} ${names[k]}`).join(" · ") +
    ". Inferred and ambiguous answers are not confirmed by the platform; prefer the 'Trusted' filter when you need certainty.";
  if ((status.corrupt_entries || 0) + (status.corrupt_files || 0) > 0) {
    UI.toast(`${status.corrupt_entries} unreadable University entr${status.corrupt_entries === 1 ? "y" : "ies"} skipped.`);
  }
  await refreshList();
}

function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }

function setOptions(sel, placeholder, values) {
  const cur = sel.value;
  sel.innerHTML = "";
  const first = document.createElement("option");
  first.value = ""; first.textContent = placeholder;
  sel.appendChild(first);
  values.forEach((v) => { const o = document.createElement("option"); o.value = v; o.textContent = v; sel.appendChild(o); });
  if (values.includes(cur)) sel.value = cur;
}

function fillCourses() {
  setOptions($("f-course"), "All courses", U.courses.map((c) => c.course));
  onFilterChange(null, true);
}

function onFilterChange(ev, skipRefresh) {
  const course = U.courses.find((c) => c.course === $("f-course").value);
  const units = course ? course.units : U.courses.flatMap((c) => c.units);
  setOptions($("f-unit"), "All units", [...new Set(units.map((u) => u.unit))]);
  const unit = $("f-unit").value;
  const lessons = units.filter((u) => !unit || u.unit === unit).flatMap((u) => u.lessons.map((l) => l.lesson));
  setOptions($("f-lesson"), "All lessons", [...new Set(lessons)]);
  if (!skipRefresh) refreshList();
}

async function refreshList() {
  try {
    const data = await api("/items" + qs({ ...filters(), limit: 500 }));
    U.list = data.items;
    $("list-count").textContent = `${data.total} question${data.total === 1 ? "" : "s"}`;
    renderStats();
    renderList();
  } catch (e) {
    UI.toast("Could not load University questions: " + e.message, "danger");
  }
}

async function renderStats() {
  try {
    const p = await api("/progress" + qs({ course: $("f-course").value }));
    const tiles = [["Total", p.total], ["Seen", p.seen], ["Answered", p.answered], ["Correct", p.correct], ["Incorrect", p.incorrect], ["Reviewed", p.reviewed]];
    $("uni-stats").innerHTML = "";
    tiles.forEach(([label, n]) => {
      const d = document.createElement("div"); d.className = "uni-stat";
      const s = document.createElement("strong"); s.textContent = n;
      const l = document.createElement("span"); l.textContent = label;
      d.append(s, l); $("uni-stats").appendChild(d);
    });
  } catch (_) { $("uni-stats").textContent = ""; }
}

function statusBadge(status) {
  const map = { correct: ["Correct", "badge-green"], incorrect: ["Incorrect", "badge-red"], unknown: ["Answered", "badge-blue"],
    reviewed: ["Reviewed", "badge-green"], seen: ["Seen", "badge-neutral"], unseen: ["New", "badge-neutral"] };
  const [label, cls] = map[status] || ["—", "badge-neutral"];
  return { label, cls };
}

function renderList() {
  const box = $("item-list");
  box.innerHTML = "";
  show("list-view", true);
  if (!U.list.length) {
    const p = document.createElement("p"); p.className = "text-body text-muted";
    p.textContent = "No questions match this filter.";
    box.appendChild(p);
    return;
  }
  U.list.forEach((it, i) => {
    const b = document.createElement("button"); b.type = "button"; b.className = "uni-list-item";
    const q = document.createElement("div"); q.className = "uni-list-q";
    const t = document.createElement("div"); t.textContent = it.question.length > 160 ? it.question.slice(0, 160) + "…" : it.question;
    const m = document.createElement("div"); m.className = "text-small text-muted";
    m.textContent = [it.course, it.unit, it.lesson].filter(Boolean).join(" › ");
    q.append(t, m);
    const sb = statusBadge(it.progress.status);
    const badge = document.createElement("span"); badge.className = "badge " + sb.cls; badge.textContent = sb.label;
    const pv = document.createElement("span"); pv.className = "badge";
    pv.textContent = ({ platform_verified: "platform answer", official_source_verified: "official source",
      runtime_verified: "runtime verified", research_inferred: "inferred (" + (it.answer_confidence || "?") + ")",
      ambiguous: "ambiguous" })[it.answer_provenance] || "no answer";
    b.append(q, pv, badge);
    b.addEventListener("click", () => startOrdered(i));
    box.appendChild(b);
  });
}

function startOrdered(i) {
  if (!U.list.length) return UI.toast("No questions match this filter.");
  U.mode = "ordered"; U.index = i;
  openItem(U.list[i].fingerprint);
}

async function startRandom() {
  U.mode = "random"; U.history = []; U.seen = [];
  await randomNext();
}

async function randomNext() {
  try {
    const it = await api("/random" + qs({ ...filters(), exclude: U.seen.join(",") }));
    U.seen.push(it.fingerprint);
    U.history.push(it.fingerprint);
    render(it);
  } catch (e) {
    UI.toast(e.message, "danger");
  }
}

async function openItem(fp) {
  try { render(await api("/items/" + encodeURIComponent(fp))); }
  catch (e) { UI.toast("Could not open question: " + e.message, "danger"); }
}

function crumb(text) {
  const s = document.createElement("span"); s.className = "meta-chip"; s.textContent = text; return s;
}

function render(it) {
  U.current = it; U.answered = false;
  ["setup-view", "list-view", "empty-view"].forEach((v) => show(v, false));
  show("quiz-view", true);
  const crumbs = $("crumbs"); crumbs.innerHTML = "";
  [it.course, it.unit, it.lesson].filter(Boolean).forEach((c) => crumbs.appendChild(crumb(c)));
  $("meta-type").textContent = it.question_type === "multiple" ? "Select all that apply" : "Single choice";
  const sb = statusBadge(it.progress.status);
  $("meta-status").className = "badge " + sb.cls; $("meta-status").textContent = sb.label;
  $("progress-label").textContent = U.mode === "ordered"
    ? `Question ${U.index + 1} of ${U.list.length}` : `Random review · ${U.seen.length} viewed`;
  $("question-text").textContent = it.question;
  const box = $("options-container"); box.innerHTML = "";
  it.options.forEach((o) => {
    const label = document.createElement("label"); label.className = "option"; label.dataset.id = o.id;
    const input = document.createElement("input");
    input.type = it.question_type === "multiple" ? "checkbox" : "radio"; input.name = "uni-option"; input.value = o.id;
    const span = document.createElement("span"); span.textContent = o.text;
    label.append(input, span); box.appendChild(label);
  });
  show("answer-actions", true); show("result-block", false);
  $("submit-btn").disabled = false;
  $("reviewed-cb").checked = !!it.progress.reviewed;
  const link = $("source-link");
  if (it.source_url && /^https:\/\//.test(it.source_url)) { link.href = it.source_url; link.classList.remove("hidden"); } else { link.classList.add("hidden"); }
  $("prev-btn").disabled = U.mode === "ordered" ? U.index <= 0 : U.history.length <= 1;
  $("next-btn").disabled = U.mode === "ordered" ? U.index >= U.list.length - 1 : false;
}

function selectedIds() {
  return Array.from(document.querySelectorAll("#options-container input:checked")).map((i) => i.value);
}

function showResult(data, { revealedOnly }) {
  U.answered = true;
  const selected = data.selected_option_ids || [];
  const correct = data.correct_option_ids;
  document.querySelectorAll("#options-container .option").forEach((el) => {
    const id = el.dataset.id;
    el.querySelector("input").disabled = true;
    el.classList.remove("correct", "incorrect");
    if (correct && correct.includes(id)) el.classList.add("correct");
    else if (correct && selected.includes(id)) el.classList.add("incorrect");
  });
  const banner = $("result-banner");
  if (!correct) {
    banner.className = "result-banner";
    banner.textContent = "Correct answer not captured — this question was collected without its answer, so it can't be graded.";
  } else if (revealedOnly) {
    banner.className = "result-banner";
    banner.textContent = "Answer revealed (not counted as an attempt).";
  } else {
    banner.className = "result-banner " + (data.result === "correct" ? "correct" : "incorrect");
    banner.textContent = data.result === "correct" ? "Correct" : "Incorrect";
  }
  let pb = document.getElementById("provenance-block");
  if (!pb) { pb = document.createElement("div"); pb.id = "provenance-block"; pb.className = "muted"; $("explanation-block").before(pb); }
  const prov = data.answer_provenance || "unresolved";
  if (!correct) pb.textContent = "Answer basis: unresolved (no platform answer and research could not settle it).";
  else if (prov === "platform_verified") pb.textContent = "Answer basis: platform-verified (taken from the MongoDB University quiz review).";
  else {
    const r = data.research || {};
    const label = { official_source_verified: "official-source verified (MongoDB docs)", runtime_verified: "runtime verified",
                    research_inferred: "research-inferred (not confirmed by a source page — treat with care)",
                    ambiguous: "AMBIGUOUS question — more than one option is defensible; shown answer is the best-supported one" }[prov] || prov;
    pb.textContent = "Answer basis: " + label + " — NOT shown by the platform. Confidence " + (data.answer_confidence || "n/a") +
      (r.rationale ? ". Why: " + r.rationale : "") + (r.ambiguity_note ? " Note: " + r.ambiguity_note : "") +
      (r.source_url && /^https:\/\//.test(r.source_url) ? " Source: " + r.source_url : "");
  }
  $("explanation-block").textContent = data.explanation ? "Explanation: " + data.explanation : "Explanation not captured for this question.";
  const fb = $("feedback-block");
  fb.textContent = data.feedback ? "Site feedback: " + data.feedback : "";
  fb.classList.toggle("hidden", !data.feedback);
  show("answer-actions", false); show("result-block", true);
}

async function submit() {
  const sel = selectedIds();
  if (!sel.length) return UI.toast("Please select at least one option.");
  UI.setLoading($("submit-btn"), true);
  try {
    const data = await post(`/items/${encodeURIComponent(U.current.fingerprint)}/answer`, { selected: sel });
    showResult(data, { revealedOnly: false });
    $("meta-status").textContent = statusBadge(data.progress.status).label;
  } catch (e) {
    UI.toast(e.message, "danger");
  } finally {
    UI.setLoading($("submit-btn"), false);
  }
}

async function revealOnly() {
  try {
    const data = await post(`/items/${encodeURIComponent(U.current.fingerprint)}/reveal`, {});
    showResult({ ...data, selected_option_ids: [] }, { revealedOnly: true });
  } catch (e) { UI.toast(e.message, "danger"); }
}

async function toggleReviewed() {
  try {
    const it = await post(`/items/${encodeURIComponent(U.current.fingerprint)}/reviewed`, { reviewed: $("reviewed-cb").checked });
    U.current.progress = it.progress;
    const sb = statusBadge(it.progress.status);
    $("meta-status").className = "badge " + sb.cls; $("meta-status").textContent = sb.label;
  } catch (e) { UI.toast(e.message, "danger"); }
}

async function next() {
  if (U.mode === "random") return randomNext();
  if (U.index < U.list.length - 1) { U.index += 1; openItem(U.list[U.index].fingerprint); }
}

async function prev() {
  if (U.mode === "random") {
    if (U.history.length > 1) { U.history.pop(); openItem(U.history[U.history.length - 1]); }
    return;
  }
  if (U.index > 0) { U.index -= 1; openItem(U.list[U.index].fingerprint); }
}

async function backToList() {
  show("quiz-view", false); show("setup-view", true);
  await refreshList();
}

init();
