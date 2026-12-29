const $ = (id) => document.getElementById(id);
const names = {
  direct: "Direct",
  evidence_first: "Evidence first",
  explicit_rule: "Explicit rules",
};
let data,
  family = "F01",
  truncated = true,
  causal = false,
  arm = "evidence_first",
  collection = "first",
  current,
  row,
  timer = null,
  saved = "",
  notes = {};
const sessionValues = new Map();
const storage = {
  get(key) {
    if (sessionValues.has(key)) return sessionValues.get(key);
    try {
      return localStorage.getItem(key) || "";
    } catch {
      return "";
    }
  },
  set(key, value) {
    sessionValues.set(key, value);
    try {
      localStorage.setItem(key, value);
      return true;
    } catch {
      return false;
    }
  },
};
let notesPersistent = true;
function available(ready) {
  document
    .querySelectorAll("#app button,#app select,#app textarea")
    .forEach((node) => (node.disabled = !ready));
}
const points = (n) => (100 * n).toFixed(1);
function stop() {
  clearInterval(timer);
  timer = null;
  $("play").textContent = "Walk through four cells";
  $("play").setAttribute("aria-pressed", "false");
  $("play").hidden = matchMedia("(prefers-reduced-motion: reduce)").matches;
}
function noteKey() {
  return [current.id, collection, arm].join(":");
}
function loadNote() {
  saved = notes[noteKey()] || "";
  $("note").value = saved;
  $("note-status").textContent = notesPersistent
    ? "Save before switching examples. Unsaved text is discarded."
    : "Saved notes are kept in this tab only. Export before closing or reloading; browser storage is unavailable.";
}
function render() {
  if (!data) return;
  current = data.cases.find(
    (c) =>
      c.family === family && c.truncated === truncated && c.causal === causal,
  );
  if (!current) throw Error("Missing saved case");
  row = data.collections[collection].evaluated.find(
    (r) => r.case_id === current.id && r.arm === arm,
  );
  if (!row) throw Error("Missing saved case");
  $("axis").setAttribute("aria-pressed", String(truncated));
  $("caption").setAttribute("aria-pressed", String(causal));
  const image = $("chart"),
    sourceUrl = new URL(current.image, location.href);
  if (
    !image.hasAttribute("src") ||
    new URL(image.src).pathname !== sourceUrl.pathname
  ) {
    $("image-status").textContent = "Loading source chart…";
    $("image-retry").hidden = true;
    image.src = current.image;
  } else if (image.complete && image.naturalWidth > 0) {
    $("image-status").textContent = "";
    $("image-retry").hidden = true;
  }

  $("chart").alt =
    "Authored two-bar output chart, " +
    family +
    ". Axis baseline " +
    current.axis_start +
    "; Week 1 value " +
    current.first_value +
    "; Week 2 value " +
    current.second_value +
    ".";
  $("caption-text").textContent = current.caption;
  $("source-values").textContent =
    "Source values: baseline " +
    current.axis_start +
    " · Week 1 " +
    current.first_value +
    " · Week 2 " +
    current.second_value;
  $("full-chart").href = current.image;
  $("geometry").textContent =
    "Known source geometry: the second bar is " +
    (
      (current.second_value - current.axis_start) /
      (current.first_value - current.axis_start)
    ).toFixed(2) +
    "× as tall; the underlying value is " +
    (current.second_value / current.first_value).toFixed(2) +
    "× as large. This describes the authored drawing, not a new model prediction.";
  $("case-id").textContent =
    current.id + " · " + collection + " collection · " + row.request_id;
  document
    .querySelectorAll("#arms button")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.arm === arm)),
    );
  $("verdict").textContent = !row.valid
    ? "Invalid or truncated response; scored incorrect."
    : row.exact
      ? "Both judgments match the authored labels."
      : "At least one judgment differs from the authored labels.";
  const pred = row.valid ? row.parsed : null;
  $("reasoning-flag").textContent = pred
    ? pred.reasoning_error
      ? "Flagged"
      : "Not flagged"
    : "Unknown";
  $("visual-flag").textContent = pred
    ? pred.visualization_error
      ? "Flagged"
      : "Not flagged"
    : "Unknown";
  $("evidence-values").replaceChildren();
  let grid = document.createElement("div");
  grid.className = "evidence-grid";
  for (const [key, label] of [
    ["axis_start", "Baseline"],
    ["first_value", "Week 1"],
    ["second_value", "Week 2"],
  ]) {
    const cell = document.createElement("div"),
      name = document.createElement("span"),
      value = document.createElement("strong");
    name.textContent = label;
    value.textContent =
      pred && pred[key] !== null ? String(pred[key]) : "Not read";
    value.classList.toggle("missing-value", !pred || pred[key] === null);
    cell.append(name, value);
    grid.append(cell);
  }
  $("evidence-values").append(grid);
  $("model-reason").textContent = pred
    ? pred.reason
    : "The response did not satisfy the frozen scoring rules. The original text is retained below.";
  $("raw").textContent = row.raw_text;
  $("workload").textContent =
    "Prompt tokens: " +
    row.prompt_tokens +
    " · output tokens: " +
    row.output_tokens +
    " · wall time: " +
    row.wall_seconds.toFixed(2) +
    " s · completion: " +
    row.done_reason +
    ". Timings are observations from this machine, not a latency benchmark.";
  $("truth").innerHTML = [
    ["Axis baseline", current.axis_start],
    ["Week 1", current.first_value],
    ["Week 2", current.second_value],
    ["Unsupported causal claim", causal ? "Yes" : "No"],
    ["Exaggerated bar baseline", truncated ? "Yes" : "No"],
  ]
    .map(
      ([label, value]) =>
        '<tr><th scope="row">' + label + "</th><td>" + value + "</td></tr>",
    )
    .join("");
  $("export-status").textContent = "";
  loadNote();
  const url = new URL(location.href);
  url.searchParams.set("family", family);
  url.searchParams.set("axis", truncated ? "truncated" : "zero");
  url.searchParams.set("caption", causal ? "causal" : "descriptive");
  url.searchParams.set("arm", arm);
  url.searchParams.set("collection", collection);
  history.replaceState(null, "", url);
}
function overview() {
  const s = data.collections.first.summary,
    delta = s.primary_joint_accuracy_difference,
    more = s.arms.evidence_first.joint_exact - s.arms.direct.joint_exact;
  $("finding").textContent = Object.values(s.arms).every(
    (a) => a.invalid === a.n,
  )
    ? "All responses were invalid. There is no usable comparison between prompts."
    : more === 0
      ? "First collection: evidence-first and direct tied on joint accuracy."
      : "First collection: evidence-first had " +
        Math.abs(more) +
        (more > 0 ? " more" : " fewer") +
        " fully correct judgments than direct, out of 48. The paired difference is " +
        (delta > 0 ? "+" : "") +
        points(delta) +
        " percentage points.";
  $("axis-finding").textContent =
    "Truncated-axis cases detected in the first amended collection (out of 24 each, invalid outputs included): " +
    Object.entries(names)
      .map(
        ([k, n]) =>
          n + " " + s.arms[k].confusion.visualization_error.tp + "/24",
      )
      .join("; ") +
    ". Readable numbers alone do not establish a correct judgment.";
  $("accuracy-chart").innerHTML = Object.entries(names)
    .map(([key, label]) => {
      const n = s.arms[key].joint_exact;
      return `<div class="bar-row"><span>${label}</span><div class="bar"><i style="width:${(n / 48) * 100}%"></i></div><strong>${n}/48</strong></div>`;
    })
    .join("");
  $("accuracy-chart").setAttribute(
    "aria-label",
    "First collection joint accuracy: " +
      Object.entries(names)
        .map(([k, n]) => n + " " + s.arms[k].joint_exact + " of 48")
        .join("; ") +
      ". Bars start at zero.",
  );
  $("interval").textContent = Object.values(s.arms).every(
    (a) => a.invalid === a.n,
  )
    ? "All outputs failed the scoring rules. A zero-width interval here reflects shared failure and does not establish equivalent prompt performance."
    : "Amended first-collection difference: " +
      (delta > 0 ? "+" : "") +
      points(delta) +
      " percentage points. Conditional 12-family bootstrap interval: [" +
      s.conditional_family_bootstrap95.map(points).join(", ") +
      "] percentage points. Evidence-first minus explicit rules: " +
      points(s.evidence_minus_rule) +
      " percentage points.";
  let html =
    '<div class="table-wrap" role="region" tabindex="0" aria-label="All saved response quality counts"><table><caption>All responses remain in the denominator</caption><thead><tr><th>Collection</th><th>Prompt</th><th>Joint correct /48</th><th>Invalid</th><th>Clean false flags /12</th><th>Clean review incl. invalid /12</th><th>Numbers correct /48</th></tr></thead><tbody>';
  for (const [run, record] of Object.entries(data.collections))
    for (const [key, label] of Object.entries(names)) {
      const a = record.summary.arms[key];
      html += `<tr><td>${run}</td><td>${label}</td><td>${a.joint_exact}</td><td>${a.invalid}</td><td>${a.clean_false_positives}</td><td>${a.clean_review_including_invalid}</td><td>${a.numeric_exact}</td></tr>`;
    }
  $("quality-summary").innerHTML = html + "</tbody></table></div>";
  const r = data.reproduction;
  $("fresh-agreement").textContent =
    "One unchanged fresh collection: " +
    r.text_equal +
    "/144 response texts equal; " +
    r.decision_equal +
    "/144 validity-and-label decisions agree (including " +
    (144 - r.both_valid) +
    " shared invalid responses). " +
    r.numeric_equal +
    "/144 numerical outputs agree. Differences are retained in the repository. Fresh joint exact counts: " +
    Object.entries(names)
      .map(
        ([k, n]) =>
          n + " " + data.collections.fresh.summary.arms[k].joint_exact + "/48",
      )
      .join("; ") +
    ".";
  $("aggregate").hidden = false;
}
async function load() {
  stop();
  data = null;
  current = null;
  row = null;
  available(false);
  $("finding").textContent = "Loading checked results…";
  $("axis-finding").textContent = "";
  $("quality-summary").replaceChildren();
  $("fresh-agreement").textContent = "";
  $("loading").hidden = false;
  $("error").hidden = true;
  $("app").hidden = true;
  $("aggregate").hidden = true;
  try {
    const response = await fetch("data.json");
    if (!response.ok) throw Error(response.status);
    const next = await response.json();
    if (
      !Array.isArray(next.cases) ||
      next.cases.length !== 48 ||
      !["first", "fresh"].every(
        (k) =>
          Array.isArray(next.collections?.[k]?.evaluated) &&
          next.collections[k].evaluated.length === 144,
      )
    )
      throw Error("Incomplete evidence");
    data = next;
    const families = [...new Set(data.cases.map((c) => c.family))];
    $("family").innerHTML = families
      .map((f) => {
        const c = data.cases.find((x) => x.family === f);
        return `<option value="${f}">${f} · ${c.first_value} → ${c.second_value}</option>`;
      })
      .join("");
    const params = new URLSearchParams(location.search);
    if (families.includes(params.get("family"))) family = params.get("family");
    truncated = params.get("axis") !== "zero";
    causal = params.get("caption") === "causal";
    if (Object.hasOwn(names, params.get("arm"))) arm = params.get("arm");
    collection = params.get("collection") === "fresh" ? "fresh" : "first";
    $("family").value = family;
    $("collection").value = collection;
    overview();
    $("app").hidden = false;
    available(true);
    render();
  } catch (error) {
    data = null;
    current = null;
    row = null;
    available(false);
    $("axis-finding").textContent = "";
    $("quality-summary").replaceChildren();
    $("fresh-agreement").textContent = "";
    $("error-message").textContent =
      "Completed study data could not load (" +
      error.message +
      "). The review desk is unavailable; the study record remains readable.";
    $("app").hidden = true;
    $("aggregate").hidden = true;
    $("error").hidden = false;
    $("finding").textContent =
      "Completed checked data is unavailable. No measured result is shown.";
  } finally {
    $("loading").hidden = true;
  }
}
for (const [key, name] of Object.entries(names)) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = name;
  button.dataset.arm = key;
  button.onclick = () => {
    stop();
    arm = key;
    render();
  };
  $("arms").append(button);
}
$("family").onchange = () => {
  stop();
  family = $("family").value;
  render();
};
$("collection").onchange = () => {
  stop();
  collection = $("collection").value;
  render();
};
$("axis").onclick = () => {
  stop();
  truncated = !truncated;
  render();
};
$("caption").onclick = () => {
  stop();
  causal = !causal;
  render();
};
function next() {
  let cell = (truncated ? 2 : 0) + (causal ? 1 : 0);
  cell = (cell + 1) % 4;
  truncated = cell >= 2;
  causal = Boolean(cell % 2);
  render();
}
$("next").onclick = () => {
  stop();
  next();
};
$("play").onclick = () => {
  if (!data) return;
  if (timer) {
    stop();
    return;
  }
  truncated = false;
  causal = false;
  render();
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  let count = 0;
  $("play").textContent = "Stop walkthrough";
  $("play").setAttribute("aria-pressed", "true");
  timer = setInterval(() => {
    next();
    count++;
    if (count === 3) stop();
  }, 900);
};
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stop();
});
new IntersectionObserver((entries) => {
  if (!entries[0].isIntersecting) stop();
}).observe($("desk"));
try {
  notes = JSON.parse(storage.get("chart-evidence-notes") || "{}");
  if (!notes || typeof notes !== "object" || Array.isArray(notes)) notes = {};
} catch {
  notes = {};
}
$("note-form").onsubmit = (e) => {
  e.preventDefault();
  if (!current) return;
  stop();
  notes = { ...notes, [noteKey()]: $("note").value };
  saved = $("note").value;
  notesPersistent = storage.set("chart-evidence-notes", JSON.stringify(notes));
  $("note-status").textContent = notesPersistent
    ? "Saved for this case, prompt and collection."
    : "Note kept in this tab. Export before closing or reloading; browser storage is unavailable.";
};
$("cancel").onclick = () => {
  stop();
  $("note").value = saved;
  $("note-status").textContent = "Unsaved changes discarded.";
};
$("export").onclick = () => {
  if (!data || !current || !row) return;
  stop();
  const receipt = {
    schema: "chart-evidence-v1",
    source_paper: "https://arxiv.org/abs/2603.22368v2",
    scope:
      "New authored fixture, not an original benchmark post or live prediction",
    protocol_commit: data.protocol_commit,
    protocol_sha256: data.protocol_sha256,
    study_url: location.href,
    repository: "https://github.com/Harsh23Kashyap/chart-evidence",
    model: data.model,
    case: current,
    collection,
    prompt: arm,
    evaluated: row,
    saved_note: saved,
  };
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(receipt, null, 2) + "\n"], {
      type: "application/json",
    }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download =
    "chart-evidence-" + current.id + "-" + arm + "-" + collection + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  $("export-status").textContent =
    "Receipt download requested with the saved output and saved local note.";
};
$("retry").onclick = load;
function preference(id, cls, key) {
  const enabled = storage.get(key) === "true";
  document.body.classList.toggle(cls, enabled);
  $(id).setAttribute("aria-pressed", String(enabled));
  $(id).onclick = () => {
    const value = document.body.classList.toggle(cls);
    storage.set(key, String(value));
    $(id).setAttribute("aria-pressed", String(value));
  };
}
preference("theme", "dark", "chart-evidence-dark");
preference("font", "larger", "chart-evidence-larger");
matchMedia("(prefers-reduced-motion: reduce)").addEventListener("change", stop);
function imageState(image, status, retry) {
  image.addEventListener("load", () => {
    status.textContent = "";
    retry.hidden = true;
  });
  image.addEventListener("error", () => {
    status.textContent =
      "Source image unavailable. The saved numbers and model output remain readable.";
    retry.hidden = false;
  });
  retry.onclick = () => {
    if (!current) return;
    status.textContent = "Retrying source image…";
    retry.hidden = true;
    const url = new URL(current.image, location.href);
    url.searchParams.set("image_retry", Date.now());
    image.src = url.href;
  };
}
imageState($("chart"), $("image-status"), $("image-retry"));
imageState($("viewer-chart"), $("viewer-status"), $("viewer-retry"));
function imageSize(actual) {
  $("source-viewport").dataset.size = actual ? "actual" : "fit";
  $("source-fit").setAttribute("aria-pressed", String(!actual));
  $("source-actual").setAttribute("aria-pressed", String(actual));
  $("source-viewport").scrollTo(0, 0);
}
$("source-fit").onclick = () => imageSize(false);
$("source-actual").onclick = () => imageSize(true);
$("full-chart").onclick = (e) => {
  if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  e.preventDefault();
  if (!current) return;
  stop();
  imageSize(false);
  $("source-title").textContent = current.id + " · source chart";
  $("viewer-caption").textContent = current.caption;
  $("viewer-status").textContent = "Loading source chart…";
  $("viewer-retry").hidden = true;
  $("viewer-chart").alt = $("chart").alt;
  $("viewer-chart").src = current.image;
  $("source-viewer").showModal();
};
$("source-viewer").addEventListener("close", () => {
  const active = document.activeElement;
  if (
    data &&
    !$("app").hidden &&
    (active === document.body || $("source-viewer").contains(active))
  ) {
    $("full-chart").focus({ preventScroll: true });
  }
});
load();
