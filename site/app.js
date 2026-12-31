"use strict";

const repo = "https://github.com/storozhukkk/khipu-research";
const $ = selector => document.querySelector(selector);
let number;
const outcomes = {reproduction: "Reproduction", negative: "Negative", positive: "Positive", inconclusive: "Inconclusive"};
const topics = {numbers: "Numbers", meaning: "Meaning", ai: "AI & computation"};
const statuses = {
  documented: "Documented", supported: "Supported", open: "Open question",
  contested: "Contested", disfavored: "Evidence against", work: "Reported by authors"
};
let data, page, limit;

// Keep all contributed text as text, including labels and report values.
function el(tag, className, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...children.map(child => typeof child === "string" ? t(child) : child));
  return node;
}

function link(text, href, className = "") {
  const a = el("a", className, text);
  a.href = href;
  return a;
}

function file(path) {
  return repo + "/blob/" + (data.runId ? data.revision : "main") + "/" + path;
}

function external(text, path) {
  return link(t(text) + " ↗", file(path));
}

function format(value) {
  if (typeof value === "number") return number.format(value);
  if (typeof value === "boolean") return value ? "Yes" : "No";
  return value === null ? "Unavailable" : String(value);
}

function metric(label, value) {
  return el("div", "metric", el("span", "", label), el("strong", "", format(value)));
}

function inventory() {
  const icons = [
    "M3 5Q12 8 21 5M5 6v8m4-7v12m6-12v14m4-15v10M4 11h2m2 4h2m4-3h2m-2 4h2m2-6h2",
    "M3 8c6-13 12 13 18 0M3 12c6-13 12 13 18 0M3 16c6-13 12 13 18 0",
    "M9 3v5m6-5v2M9 19v2m6-5v5M6 9l10-3a2 2 0 1 1 1 4L7 13a2 2 0 1 1-1-4Zm1 4a2 2 0 1 0 1 4l10-3a2 2 0 1 0-1-4",
    "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z"
  ];
  const items = [
    ["Khipu records", data.inventory.objects, "methods"], ["Cords", data.inventory.cords, "methods"],
    ["Knots", data.inventory.knots, "methods"], ["Catalogue entries", data.catalog.length, "catalogue"]
  ];
  items.forEach(([label, count, hash], i) => {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const path = document.createElementNS(svg.namespaceURI, "path");
    path.setAttribute("d", icons[i]);
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    svg.append(path);
    const tile = link(el("span", "icon", svg), "#" + hash);
    tile.append(metric(label, count));
    $("#counts").append(tile);
  });
}

function milestones() {
  const states = {done: "Complete", preparing: "In progress", planned: "Planned"};
  const current = data.progress.stages.find(item => item.status === "preparing")
    || data.progress.stages.find(item => item.status === "planned") || data.progress.stages.at(-1);
  if (current) $("#latest").replaceChildren(el("span", "eyebrow", states[current.status]),
    el("h3", "", current.title), el("p", "", current.note), link("Research roadmap", "#roadmap"));
  for (const item of data.progress.stages) {
    const stage = el("details", item.status);
    stage.name = "stages";
    stage.open = item.status === "preparing";
    stage.append(el("summary", "", item.title, el("span", "", states[item.status] || item.status)),
      el("p", "", item.note, " ", external("Read more", item.source)));
    $("#stages").append(stage);
  }
  $("#log").href = file("LOG.md");
}

// Grouped comparisons share a zero baseline. A plain metrics record makes no
// assertion about units, so each numeric row has its own labelled range.
function axis(values, chart) {
  if (chart.total) return {max: chart.total, signed: false};
  if (chart.scale === "fraction") return {max: 1, signed: false};
  let peak = 0, signed = false;
  for (const value of values) {
    peak = Math.max(peak, Math.abs(value));
    if (value < 0) signed = true;
  }
  const step = 10 ** Math.floor(Math.log10(peak || 1));
  const max = [1, 2, 5, 10].map(n => n * step).find(n => n >= peak && Number.isFinite(n));
  return {max: max || peak || 1, signed};
}

function bar(value, {max, signed}, total) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 300 18");
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("aria-hidden", "true");
  const zero = signed ? 150 : 0;
  const length = Math.abs(value) / max * (300 - zero);
  function rect(x, width, role) {
    const segment = document.createElementNS(svg.namespaceURI, "rect");
    for (const [k, v] of Object.entries({x, width, y: 1, height: 16, rx: 2, class: role})) {
      segment.setAttribute(k, v);
    }
    svg.append(segment);
  }
  rect(0, 300, "track");
  if (value !== 0) rect(value < 0 ? zero - length : zero, length, value < 0 ? "minus" : "fill");
  // For small denominators each division is an actual observation.
  if (total && total <= 32) {
    for (let i = 1; i < total; i++) rect(300 * i / total - 1, 2, "division");
  }
  if (signed || value === 0) rect(signed ? zero - 1 : 0, 2, "origin");
  return svg;
}

function axisLabels({max, signed}, chart) {
  return el("div", "axis", el("span", "", signed ? format(-max) : "0"),
    el("span", "", signed ? "0" : ""),
    el("span", "", chartValue(max, chart.scale)));
}

function chartValue(value, scale) {
  if (scale !== "fraction") return Number.isInteger(value) ? value.toLocaleString(language) : format(value);
  if (value < 1 && value > 0.9999) return ">" + chartValue(0.9999, scale);
  return value.toLocaleString(language, {style: "percent", maximumSignificantDigits: 4});
}

function plotValues(chart) {
  const profile = chart.scale === "profile";
  const values = chart.rows.map(row => row.value).filter(Number.isFinite);
  const range = axis(values, chart);
  const plot = el("div", "bars");
  for (const {label, value} of chart.rows) {
    const row = el("div", "bar-row", el("span", "bar-label", label));
    if (Number.isFinite(value)) {
      const bounds = profile ? axis([value], chart) : range;
      const track = el("div", "measure", bar(value, bounds, chart.total));
      if (profile) track.append(axisLabels(bounds, chart));
      const score = el("strong", "score", chartValue(value, chart.scale));
      if (chart.total) score.append(el("span", "", " / " + chart.total.toLocaleString(language)));
      row.append(track, score);
    } else {
      row.append(el("strong", "reading-text", format(value)));
    }
    plot.append(row);
  }
  if (!profile) plot.append(el("div", "bar-row ticks", axisLabels(range, chart)));
  return plot;
}

function chartTable(chart) {
  const table = el("table", "chart-table");
  const head = el("tr", "", el("th", "", "Metric"), el("th", "", chart.scale === "fraction" ? "Fraction" : "Value"));
  if (chart.total) head.append(el("th", "", "Total"));
  table.append(el("thead", "", head));
  const body = el("tbody");
  for (const {label, value} of chart.rows) {
    const row = el("tr", "", el("th", "", label), el("td", "", String(value)));
    if (chart.total) row.append(el("td", "", String(chart.total)));
    body.append(row);
  }
  table.append(body);
  return table;
}

function figure(item) {
  const charts = item.charts;
  const selector = el("select", "view-select");
  selector.setAttribute("aria-label", t("Comparison for {id}", {id: item.id}));
  charts.forEach((chart, index) => selector.add(new Option(t(chart.title), String(index))));
  const toggle = el("button", "table-toggle", "Table");
  const content = el("div", "chart-content");
  content.setAttribute("aria-live", "polite");
  let tabular = false;
  function refresh() {
    const chart = charts[selector.selectedIndex];
    toggle.textContent = t(tabular ? "Chart" : "Table");
    toggle.setAttribute("aria-label", t(tabular ? "Show {id} chart" : "Show {id} data table", {id: item.id}));
    content.replaceChildren(tabular ? chartTable(chart) : plotValues(chart),
      el("p", "chart-note", chart.note));
  }
  toggle.onclick = () => {
    tabular = !tabular;
    refresh();
  };
  selector.onchange = refresh;
  refresh();
  const controls = charts.length > 1 ? selector : el("strong", "one-title", charts[0].title);
  const element = el("figure", "chart", el("figcaption", "", controls, toggle), content);
  element.dataset.study = item.id;
  return element;
}

function studyCard(item, single) {
  const details = el("details", "study-details", el("summary", "", "Study details"), studyBody(item));
  details.dataset.id = item.id;
  details.open = single;
  const href = "#experiments/" + item.id;
  const header = el("div", "row", link(item.id + " ↗", href, "id"),
    el("span", "badge " + item.outcome, outcomes[item.outcome]));
  const card = el("article", "box study-card", header, el("h2", "", link(item.title, href)));
  if (item.charts) card.append(figure(item));
  else details.open = true;
  card.append(details);
  return card;
}

function studyBody(item) {
  const metrics = Object.entries(item.metrics).map(([k, v]) => metric(k, v));
  const links = [external("Study", "experiments/" + item.id + ".md")];
  if (item.plan) links.push(external("Plan", item.plan));
  if (item.forecast) links.push(external("Forecast", item.forecast));
  links.push(external("Code", item.implementation), external("Verification", item.verification),
    external("Report", item.reports[0]));
  const body = el("div", "body");
  if (page === "overview" && item.charts) {
    body.append(figure(item));
    links.unshift(link("Open experiment →", "#experiments/" + item.id));
  }
  if (item.charts?.[0].scale !== "profile") body.append(el("div", "metrics", ...metrics));
  body.append(el("h3", "", "Baseline"), el("p", "", item.baseline),
    el("h3", "", "Limitation"), el("p", "", item.limitation),
    el("div", "links", ...links));
  return body;
}

function claimBody(item) {
  const body = el("div", "body", el("p", "scope", item.scope));
  for (const [label, text] of item.parts) body.append(el("h3", "", label), el("p", "", text));
  body.append(el("div", "links", ...item.links.map(([label, url]) => link((label.startsWith("Source ") ? t("Source") + label.slice(6) : t(label)) + " ↗", url))));
  return body;
}

function record(item) {
  const status = item.status || item.outcome;
  const summary = el("summary", "", el("span", "id", item.id), el("span", "title", item.title),
    el("span", "badge " + status, statuses[status] || outcomes[status]));
  const result = el("details", "", summary);
  result.dataset.id = item.id;
  result.addEventListener("toggle", () => {
    if (result.open && result.childElementCount === 1) {
      result.append(item.topic ? claimBody(item) : studyBody(item));
    }
  });
  return result;
}

function matches(text, query) {
  const variants = Object.hasOwn(translations, text) ? translations[text] : [];
  return [text, ...variants].some(value => value.toLowerCase().includes(query));
}

function filter(append = false, single = null, minimum = 0) {
  const catalogue = page === "catalogue";
  const rows = catalogue ? data.catalog : single ? [single] : [...data.studies].reverse();
  const query = $("#search").value.trim().toLowerCase();
  const status = $("#status").value;
  const topic = $("#topic").value;
  const subset = rows.filter(item => (!topic || item.topic === topic)
    && (!status || (item.status || item.outcome) === status)
    && (!query || [item.id, item.title, item.scope, item.baseline, item.limitation,
      ...Object.values(item.metrics || {}), ...Object.keys(item.metrics || {}),
      ...(item.charts || []).flatMap(c => [c.title, c.note, ...c.rows.map(r => r.label)]),
      ...(item.parts || []).flat()].some(value => value != null && matches(String(value), query))));
  if (!append) {
    limit = 0;
    $("#results").replaceChildren();
  }
  const next = subset.slice(limit, limit + (page === "overview" ? 4 : Math.max(20, minimum)))
    .map(item => page === "experiments" ? studyCard(item, Boolean(single)) : record(item));
  limit += next.length;
  $("#results").append(...next);
  $("#results").hidden = !limit;
  $("#total").hidden = page === "overview" || Boolean(single);
  $("#total").textContent = limit ? t("Showing {count} of {total} results", {count: limit, total: subset.length}) : t("No results. Try a different search or reset the filters.");
  $("#more").hidden = page === "overview" || limit === subset.length;
  if (append && next.length) next[0].querySelector("summary, a").focus();
}

function options(selector, label, items) {
  $(selector).replaceChildren(new Option(t(label), ""),
    ...Object.entries(items).map(([value, name]) => new Option(t(name), value)));
}

function renderRecords(single, saved) {
  const catalogue = page === "catalogue";
  const home = page === "overview";
  $("#section-heading").hidden = !home && !single;
  $("#section-heading").replaceChildren(el("h2", "", "Recent experiments"),
    link(t("All experiments ({count}) →", {count: data.studies.length}), "#experiments"));
  if (single) $("#section-heading").replaceChildren(link("← All experiments", "#experiments"));
  $("#results").className = page === "experiments" ? single ? "gallery single" : "gallery" : "box";
  $(".filters").hidden = home || Boolean(single);
  $("#search").value = saved?.search || "";
  $("#search").placeholder = t(catalogue ? "Search claims, studies or authors" : "Search experiments or metrics");
  $("#topic").hidden = !catalogue;
  options("#topic", "All topics", topics);
  options("#status", catalogue ? "All statuses" : "All outcomes", catalogue ? statuses : outcomes);
  if (saved) {
    $("#topic").value = saved.topic;
    $("#status").value = saved.status;
  }
  filter(false, single, saved?.limit);
}

function methods() {
  const inv = data.inventory;
  $("#method-cards").replaceChildren(
    el("section", "box", el("h2", "", "What the counts include"),
      el("p", "", t("The Open Khipu Repository (OKR) lists {objects} records. {withCords} have cord rows. Knots and cords are counted as recorded, including {missing} knot rows without a matching cord. Related records and editions can describe the same object.",
        {objects: format(inv.objects), withCords: format(inv.objects_with_cords), missing: format(inv.unmatched_knots)})),
      el("p", "", "A broken cord, an unrecorded knot and a recorded zero have different meanings. The Khipu Field Guide (KFG) editions let us trace changes in readings."),
      el("div", "links", external("Source ledger", "SOURCES.md"), external("Inventory", "reports/inventory.json"))),
    el("section", "box", el("h2", "", "What the evidence supports"),
      el("p", "", "Can one khipu predict a reading on another? We compare proposed rules with simpler alternatives, keep related objects together and report counterexamples."),
      el("p", "", "CI reproduces the arithmetic on the same data. A new physical observation is a stronger test. A numerical match alone cannot establish word meanings or the direction of information flow."),
      el("div", "links", external("Review history", "DISCOVERY_REVIEWS.md"), external("Open questions", "theories/current/README.md"))),
    el("section", "box", el("h2", "", "Join the research"),
      el("p", "", "Start with the roadmap. You can check a source, correct a record or test an approved question. If the evidence runs out, explain what would let the work resume."),
      el("div", "links", link("Research roadmap", "#roadmap"), link("Copy the AI agent prompt ↗", repo + "#join-the-research-with-your-ai-agent"),
        link("Contribute evidence →", "#contribute"), external("Contributor guide", "CONTRIBUTING.md"),
        external("Research log", "LOG.md"))));
}

// Draw a twisted thread along a sampled centreline. The coils are illustrative.
// Only length, colour and position encode data.
function thread(ctx, points, width, [shadow, mid, light]) {
  function stroke(path, color, size) {
    ctx.beginPath();
    ctx.moveTo(...path[0]);
    for (const point of path.slice(1)) ctx.lineTo(...point);
    ctx.strokeStyle = color;
    ctx.lineWidth = size;
    ctx.stroke();
  }
  stroke(points, shadow, width);
  stroke(points, mid, width * 0.83);
  let distance = 0;
  const samples = points.map(([x, y], i) => {
    const [px, py] = points[i - 1] || points[0];
    const [nx, ny] = points[i + 1] || points[i];
    const length = Math.hypot(nx - px, ny - py) || 1;
    distance += Math.hypot(x - px, y - py);
    return [x, y, (ny - py) / length, (px - nx) / length, distance];
  });
  for (let fiber = 0; fiber < 3; fiber++) {
    for (const [shift, color, size] of [[0, shadow, 0.13], [0.48, light, 0.15]]) {
      const path = samples.map(([x, y, dx, dy, d]) => {
        const radius = width * 0.38 * Math.sin(d * 2.8 / width + fiber * 2.094 + shift);
        return [x + dx * radius, y + dy * radius];
      });
      stroke(path, color, size * width);
    }
  }
}

function draw() {
  const canvas = $("#plot canvas");
  const w = canvas.clientWidth;
  const h = canvas.clientHeight;
  if (!w || !rows.length) return;
  const ratio = Math.min(3, Math.max(window.devicePixelRatio, 2));
  canvas.width = w * ratio;
  canvas.height = h * ratio;
  const ctx = canvas.getContext("2d");
  ctx.scale(ratio, ratio);
  ctx.lineCap = ctx.lineJoin = "round";
  const palette = {
    match: ["#124d46", "#277d71", "#82afa0"],
    difference: ["#8b351c", "#c2542e", "#f69a6b"],
    excluded: ["#815b16", "#b3832a", "#ebc16a"]
  };
  const spacing = w / rows.length;
  const top = x => 17 + 9 * Math.sin(Math.PI * x / w);
  const sample = (length, fn) => Array.from({length: Math.ceil(length) + 1}, (_, i) => fn(i / Math.ceil(length)));
  thread(ctx, sample(w, t => [4 + (w - 8) * t, top(t * w)]), 8.5, ["#735337", "#aa8057", "#e2c297"]);
  const maximum = Math.max(...rows.map(row => row.source));
  rows.forEach(({source, kind}, i) => {
    const colors = palette[kind];
    const x = (i + 0.5) * spacing;
    const y = top(x);
    const length = 42 + (h - 79) * Math.log1p(source) / Math.log1p(maximum);
    const sway = t => 2.2 * Math.sin(i * 5 + t * 5) * t + 1.6 * Math.sin(12 * t) * t;
    const axis = t => [x + sway(t), y + t * length];
    thread(ctx, sample(length, axis), 4.6, colors);
    for (const side of [-1, 1]) {
      thread(ctx, sample(21, t => [x + side * (1.5 + 2 * Math.sin(t * Math.PI) - t), y - 5 + 16 * t]), 3.9, colors);
    }
    const wrap = (a, b, turns) => {
      for (let j = 0; j < turns; j++) {
        thread(ctx, sample(12, t => [a - 3 + 6 * t, b + j * 3 + 1.5 * Math.sin(t * Math.PI) - t]), 4, colors);
      }
    };
    wrap(x, y + 7, 2);
    if (source) {
      wrap(...axis(0.65), 2);
      if (length > 99) wrap(...axis(0.37), 2);
      if (length > 140) wrap(...axis(0.83), 2);
    }
    for (const side of [-1, 0, 1]) {
      thread(ctx, sample(7, t => [x + sway(1) + side * t * 2, y + length + t * (5 + side)]), 1.3, colors);
    }
  });
}

let rows = [], selected = 16;
function pick(index, moveFocus = false, reveal = true) {
  selected = index;
  const buttons = $("#positions").children;
  const row = rows[index];
  for (const button of buttons) {
    const active = button === buttons[index];
    button.setAttribute("aria-pressed", String(active));
    button.tabIndex = active ? 0 : -1;
  }
  const button = buttons[index];
  if (moveFocus) button.focus({preventScroll: true});
  const scroll = $("#scroll");
  if (reveal && (button.offsetLeft < scroll.scrollLeft ||
      button.offsetLeft + button.offsetWidth > scroll.scrollLeft + scroll.clientWidth)) {
    scroll.scrollLeft = button.offsetLeft - scroll.clientWidth / 2 + button.offsetWidth / 2;
  }
  const loop = $("#target").value === "UR006";
  const diff = row.source - row.value;
  const delta = row.kind === "excluded" ? t("Excluded") : (diff > 0 ? "+" : "") + format(diff);
  const label = t(loop ? "Pair {n}" : "Position {n}", {n: row.index});
  $("#selection").textContent = t("{label} of {count}", {label, count: rows.length});
  $("#previous").disabled = index === 0;
  $("#next").disabled = index === rows.length - 1;
  $("#reading").replaceChildren(metric(label, "p" + row.cord),
    metric(loop ? "Figure 8" : "UR068 sum", row.source),
    metric(loop ? "Loop count" : $("#target").value, row.value ?? "Abstain"),
    metric("Difference", delta));
  $("#reading").className = row.kind;
}

function compare(reset = false) {
  const target = $("#target").value;
  const loop = target === "UR006";
  const skip = $("#rule").value === "skip";
  $("#edition").hidden = loop;
  $("#rule").hidden = !loop;
  if (reset) selected = loop ? 7 : 16;
  if (loop) {
    rows = data.ur006.map(row => ({
      index: row.pair, source: row.figure_loop, cord: skip ? row.post_carrier : row.carrier,
      value: skip ? row.post_loop : row.abstained ? null : row.loop
    }));
    $("#context").textContent = t("Laguna de los Cóndores · Figure 8 vs. loop counts") + (skip ? t(" (post hoc)") : "");
  } else {
    rows = data.puruchuco.filter(row => row.edition === $("#edition").value).map(row => ({
      index: row.index, source: row.sum_068, cord: row.index + 12, value: row[target.toLowerCase()],
      damaged: row["broken_" + target.slice(2)] === 1
    }));
    $("#context").textContent = t("Puruchuco · UR068 sums vs. {target} readings", {target});
  }
  const labels = {match: "Match", difference: "Mismatch", excluded: loop ? "Abstention" : "Broken or cut"};
  const buttons = rows.map((row, i) => {
    row.kind = row.damaged || row.value === null ? "excluded" : row.value === row.source ? "match" : "difference";
    const button = el("button", row.kind, el("span", "", String(row.index)));
    button.setAttribute("aria-label", t(loop ? "Pair {n}" : "Position {n}", {n: row.index}) +
      ", p" + row.cord + ", " + t(labels[row.kind]) + ", " +
      t("{first} versus {second}", {first: row.source, second: row.value ?? t("unobserved")}));
    button.addEventListener("click", () => pick(i));
    button.addEventListener("pointermove", event => {
      if (event.pointerType === "mouse" && i !== selected && !$("#positions").contains(document.activeElement)) {
        pick(i, false, false);
      }
    });
    button.addEventListener("focus", () => pick(i));
    return button;
  });
  $("#positions").replaceChildren(...buttons);
  $("#legend").replaceChildren(...Object.entries(labels).map(([key, label]) =>
    el("span", key, t(label) + " ", el("b", "", format(rows.filter(row => row.kind === key).length)))));
  const explanation = loop
    ? "Each position compares the loop count in Urton’s Figure 8 with the number of immediate children on an OKR carrier. The fixed rule abstains at pair 3. Skipping the marker is a post hoc change. The forecast differs from the figure at pair 8."
    : "Each position compares a sum across three UR068 blocks with a pendant on the target. We exclude a position if any of its four cords is marked broken or cut. A recorded zero on a damaged cord does not establish its original value.";
  $("#explanation").replaceChildren(t(explanation) + " " + t("Length uses a log scale for the first value. Difference subtracts the second from the first. The knots are illustrative.") + " ", external(loop ? "E04" : "E01", loop ? "experiments/E04.md" : "experiments/E01.md"));
  pick(selected);
  draw();
}

function bindExplorer() {
  $("#positions").addEventListener("keydown", event => {
    const jump = {ArrowLeft: selected - 1, ArrowRight: selected + 1, Home: 0, End: rows.length - 1};
    if (!Object.hasOwn(jump, event.key)) return;
    event.preventDefault();
    pick(Math.max(0, Math.min(rows.length - 1, jump[event.key])), true);
  });
  $("#target").onchange = () => compare(true);
  $("#previous").onclick = () => pick(selected - 1);
  $("#next").onclick = () => pick(selected + 1);
  $("#edition").onchange = $("#rule").onchange = () => compare();
  new ResizeObserver(() => {
    if (!$("#dashboard").hidden) {
      $("#stepper").hidden = $("#scroll").scrollWidth <= $("#scroll").clientWidth;
      draw();
      pick(selected);
    }
  }).observe($("#scroll"));
}

// The register describes scientific decisions. Check live availability on GitHub.
const directions = {
  open: "Ready to investigate", "needs-data": "Needs evidence", blocked: "Blocked",
  exhausted: "Approach exhausted", resolved: "Answered"
};
const levels = {
  proposal: "Proposal", candidate: "Candidate source", exploratory: "Exploratory",
  tested: "Tested", replicated: "Independently replicated", withdrawn: "Withdrawn"
};

function questionCard(entry, tasks) {
  const card = el("article", "box direction");
  card.dataset.status = entry.status;
  card.append(el("div", "direction-state", el("span", "", directions[entry.status]),
    el("span", "reference", entry.id)), el("h2", "", entry.question),
    el("p", "", entry.finding));
  const step = entry.status === "exhausted" || entry.status === "blocked" ? "When to revisit" :
    entry.status === "resolved" ? "What this tells us" : "Next check";
  card.append(el("div", "next-check", el("h3", "", step), el("p", "", entry.next)));
  const refs = el("div", "evidence-links");
  for (const item of entry.evidence) {
    const study = /^experiments\/(E\d+)\.md$/.exec(item.path);
    const title = t(levels[item.level]);
    refs.append(study ? link(title + " · " + study[1] + " →", "#experiments/" + study[1]) :
      external(title, item.path));
  }
  card.append(refs);
  for (const id of entry.issues) {
    const task = tasks.get(id);
    const type = task.type === "source" ? "Source review" : "Experiment";
    card.append(link(el("span", "", el("small", "", t(type) + " · #" + id), task.title),
      repo + "/issues/" + id, "task-link"));
  }
  return card;
}

function renderRoadmap() {
  const root = $("#research-map");
  const entries = data.roadmap.directions;
  const tasks = new Map(data.roadmap.tasks.map(task => [task.number, task]));
  const welcome = el("div", "road-intro",
    el("div", "", el("h2", "", "How to help"),
      el("p", "", "You can trace a source without writing code. Check GitHub for current openings and reserve one approved task before starting."),
      link("Contribute evidence →", "#contribute")),
    link("Find available tasks ↗", "https://github.com/storozhukkk/khipu-research/issues?q=is%3Aissue+is%3Aopen+label%3Aready+-label%3A%22in+progress%22+-label%3Ablocked+-label%3A%22needs+data%22+-label%3Aproposal+no%3Aassignee", "available"));
  const filters = el("div", "road-filters");
  filters.setAttribute("role", "group");
  filters.setAttribute("aria-label", t("Filter questions"));
  const cards = el("div", "questions");
  const summary = el("span", "sr-only");
  summary.setAttribute("role", "status");
  function show(key) {
    root.dataset.filter = key;
    for (const button of filters.children) button.setAttribute("aria-pressed", String(button.value === key));
    const rows = entries.filter(item => key === "all" || item.status === key);
    cards.replaceChildren(...rows.map(entry => questionCard(entry, tasks)));
    summary.textContent = t("Questions shown: {count}", {count: rows.length});
  }
  for (const [key, label] of Object.entries({all: "All questions", ...directions})) {
    const count = key === "all" ? entries.length : entries.filter(item => item.status === key).length;
    if (!count) continue;
    const button = el("button", "", label, el("span", "", String(count)));
    button.type = "button";
    button.value = key;
    button.onclick = () => show(key);
    filters.append(button);
  }
  const more = el("div", "links road-links", external("How we assess evidence", "docs/directions.md"),
    external("How to reserve a task", "docs/coordination.md"),
    link("Propose a question ↗", repo + "/issues/new?template=research.yml"));
  root.replaceChildren(welcome, filters, summary, cards, more);
  show(root.dataset.filter || "all");
}

function showEdition(edition) {
  const record = data.puruchuco.find(row => row.index === 1 && row.edition === edition);
  for (const button of document.querySelectorAll(".switch button")) {
    button.setAttribute("aria-pressed", String(button.value === edition));
  }
  const label = edition === "2024" ? "Earlier entry" : "Corrected entry";
  $("#entry").replaceChildren(String(record.ur067), el("small", "", label));
}

const sections = {
  home: ["Home", ""],
  contribute: ["Contribute evidence", "A guide for museums, archives, Andean communities and anyone checking a catalogue."],
  overview: ["Research overview", "Explore the numbers and patterns recorded on Andean knotted cords."],
  experiments: ["Experiments", "Switch comparisons, inspect the underlying values and open study details for methods and limitations."],
  catalogue: ["Evidence catalogue", "Search claims about khipus and published computational work. Expand an entry to inspect its sources."],
  about: ["About the project", ""],
  inkawasi: ["The Inkawasi archive", ""],
  roadmap: ["Research roadmap", "What we know, what we can test and where we need new observations."],
  methods: ["Methods", "How we count records, test predictions and evaluate new evidence."]
};

function navigate(saved) {
  const hash = location.hash === "#content" && saved ? page : location.hash.slice(1);
  if (hash === "content" && page && !saved) return;
  const single = data.studies.find(item => hash === "experiments/" + item.id);
  const study = [...document.querySelectorAll(".ia-study")].find(section =>
    hash === "inkawasi/" + section.id.slice(3));
  page = study ? "inkawasi" : single ? "experiments" : Object.hasOwn(sections, hash) ? hash : "home";
  const [title, subtitle] = sections[page];
  document.title = t(single ? single.title : title) + " · Khipu Research";
  for (const a of document.querySelectorAll("nav a")) {
    const parent = {experiments: "overview", contribute: "roadmap"}[page] || page;
    if (a.hash === "#" + parent) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  const date = new Date(data.updated + "T00:00:00Z").toLocaleDateString(language === "en" ? "en-GB" : language,
    {day: "numeric", month: "short", year: "numeric", timeZone: "UTC"});
  const meta = data.runId
    ? link("CI passed", repo + "/actions/runs/" + data.runId, "verified")
    : el("span", "", "Local preview");
  const intro = el("div", "", el("h1", "", title), el("p", "", subtitle));
  if (page === "overview") {
    intro.lastChild.append(" ", link("What is a khipu? →", "#about"), " ", link("Explore Inkawasi →", "#inkawasi"));
  }
  $("#heading").replaceChildren(intro, el("div", "meta", meta,
    el("span", "", t("Updated {date}", {date}))));
  $("#heading").hidden = ["home", "about", "inkawasi"].includes(page);
  $("#inkawasi-page").hidden = page !== "inkawasi";
  if (page === "inkawasi") renderInkawasi(data.inkawasi);
  $("#welcome").hidden = page !== "home";
  $("#evidence").hidden = page !== "contribute";
  if (page === "home" || page === "about") {
    // Share the diagram and its selected example without duplicating SVG IDs.
    const container = page === "home" ? $("#worked-example") : $("#story .intro");
    if ($("#lesson").parentElement !== container) container.append($("#lesson"));
    if (page === "home") showEdition($('.switch [aria-pressed="true"]').value);
  }
  $("#story").hidden = page !== "about";
  $("#dashboard").hidden = page !== "overview";
  $("#method-cards").hidden = page !== "methods";
  $("#research-map").hidden = page !== "roadmap";
  if (page === "roadmap") renderRoadmap();
  $("#records").hidden = !["overview", "experiments", "catalogue"].includes(page);
  if (!$("#records").hidden) renderRecords(single, saved);
  if (page === "overview") compare();
  if (study && !saved) {
    study.tabIndex = -1;
    study.focus({preventScroll: true});
    study.scrollIntoView();
  } else if (!saved) window.scrollTo(0, 0);
}

function renderLanguage(value, preserve = false) {
  const saved = preserve && page && {
    search: $("#search").value, status: $("#status").value, topic: $("#topic").value, limit,
    stage: [...$("#stages").children].findIndex(node => node.open),
    open: new Set([...document.querySelectorAll("#results details[open]")].map(d => d.dataset.id)),
    charts: new Map([...document.querySelectorAll("#results figure")].map(f => [f.dataset.study, {
      index: f.querySelector("select")?.selectedIndex, table: Boolean(f.querySelector("table"))
    }]))
  };
  localizePage(value);
  selectExample($("#lesson").dataset.example);
  number = new Intl.NumberFormat(value, {maximumSignificantDigits: 6});
  $("#counts").replaceChildren();
  $("#stages").replaceChildren();
  inventory();
  milestones();
  methods();
  $("#provenance").replaceChildren();
  if (data.runId) $("#provenance").append(link(data.revision.slice(0, 7), repo + "/commit/" + data.revision), " · ");
  $("#provenance").append(link("Dashboard data ↓", "./data.json"), " · ", external("Sources", "SOURCES.md"));
  navigate(saved);
  if (!saved) return;
  [...$("#stages").children].forEach((node, i) => { node.open = i === saved.stage; });
  if ($("#records").hidden) return;
  for (const node of document.querySelectorAll("#results details")) {
    node.open = saved.open.has(node.dataset.id);
    if (node.open && node.childElementCount === 1) node.dispatchEvent(new Event("toggle"));
  }
  for (const figure of document.querySelectorAll("#results figure")) {
    const state = saved.charts.get(figure.dataset.study);
    const selector = figure.querySelector("select");
    if (selector && state?.index) {
      selector.selectedIndex = state.index;
      selector.dispatchEvent(new Event("change"));
    }
    if (state?.table) figure.querySelector("button").click();
  }
}

// Keep the question below the diagram in sync with the selected example.
const question = [...document.querySelectorAll("#story .question [data-i18n]")]
  .map(node => [node, node.textContent]);

function selectExample(value) {
  $("#lesson").dataset.example = value;
  for (const option of $("#examples").children) {
    option.setAttribute("aria-pressed", String(option.value === value));
  }
  for (const [node, source] of question) node.textContent = t(source).replace("123", value);
}

async function loadFile(name) {
  const response = await fetch("./" + name, {cache: "no-cache"});
  if (!response.ok) throw new Error(name + " HTTP " + response.status);
  return response.json();
}

async function init() {
  try {
    // The core dataset remains usable if the translation asset is unavailable.
    const [records, messages] = await Promise.all([
      loadFile("data.json"), loadFile("i18n.json").catch(() => null)
    ]);
    data = records;
    translations = messages || {};
    $("#license-code").href = file("LICENSE");
    $("#license-content").href = file("LICENSE-CONTENT.md");
    $("#license-third-party").href = file("THIRD_PARTY_NOTICES.md");
    let current = location.href;
    $("#language").disabled = !messages;
    $("#language").onchange = event => {
      rememberLanguage(event.target.value);
      current = location.href;
      renderLanguage(event.target.value, true);
    };
    // A second visit to the same chapter produces no hashchange.
    for (const a of document.querySelectorAll('#inkawasi-page a[href^="#inkawasi"]')) {
      a.onclick = event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        if (a.hash === "#inkawasi") $("#inkawasi-page h1").focus({preventScroll: true});
        if (a.hash === location.hash) navigate();
      };
    }
    bindExplorer();
    $("#search").oninput = $("#topic").onchange = $("#status").onchange = () => filter();
    $("#clear").onclick = () => {
      renderRecords();
      $("#search").focus();
    };
    $("#more").onclick = () => filter(true);
    $(".skip").onclick = event => {
      event.preventDefault();
      $("#content").focus();
    };
    for (const button of $("#examples").children) button.onclick = () => selectExample(button.value);
    for (const button of document.querySelectorAll(".switch button")) button.onclick = () => showEdition(button.value);
    const photo = $("#photo");
    for (const button of document.querySelectorAll(".photographs button")) {
      button.onclick = () => {
        const source = button.querySelector("img");
        const enlarged = photo.querySelector("img");
        enlarged.src = source.src;
        enlarged.alt = source.alt;
        photo.showModal();
        const frame = enlarged.parentElement;
        frame.scrollLeft = (frame.scrollWidth - frame.clientWidth) / 2;
      };
    }
    photo.onclick = () => photo.close();
    renderLanguage(messages ? initialLanguage() : "en");
    // A history entry may restore both the language query and the route.
    function followLink() {
      if (current === location.href) return;
      if (photo.open) photo.close();
      current = location.href;
      const next = messages ? initialLanguage() : "en";
      if (language !== next) renderLanguage(next);
      else navigate();
    }
    window.addEventListener("popstate", followLink);
    window.addEventListener("hashchange", followLink);
    $("#message").hidden = true;
  } catch (error) {
    console.error(error);
    $("#message").replaceChildren(t("Could not load the dashboard. Refresh the page or "), link("read the research on GitHub", repo), ".");
  }
}

init();
