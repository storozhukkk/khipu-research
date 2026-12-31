"use strict";

// The four studies share one page. Keep selections when changing language or chapter.
function renderInkawasi({structure, arithmetic, repeated, alignment, summaries}) {
  for (const section of document.querySelectorAll(".ia-study")) {
    const report = section.id.slice(3);
    const target = section.querySelector(".story-lead");
    const source = external("Full report", "docs/inkawasi/" + report + "/README.md");
    source.setAttribute("aria-describedby", section.getAttribute("aria-labelledby"));
    target.querySelector("a")?.remove();
    target.append(source);
  }
  inkawasiRows(structure);
  inkawasiSums(arithmetic, repeated);
  inkawasiLinks(alignment);
  inkawasiPairs(summaries);
}

function inkawasiRows(totals) {
  $("#ia-reading").textContent = t("Across four series, this reading accounts for all {printed} rows. The catalogues disagree on the branches in two groups. A repeated row alone cannot tell us whether to add its value twice.",
    {printed: format(totals.printed)});
  $("#ia-counts").replaceChildren(
    metric("Distinct cords", totals.paths), metric("Repeated rows", totals.repeat_references),
    metric("Printed rows", totals.printed)
  );

  // UR267A, printed data rows 24–28. Numbers are position labels, never amounts.
  const labels = ["Pendant 22", "First branch", "Second branch", "First branch, listed again", "Second branch, listed again"];
  const list = $("#ia-positions");
  const buttons = [22, 1, 2, 1, 2].map((position, i) => {
    const row = i + 24;
    const name = t("Row {row} · position {position}", {row, position});
    const button = el("button", "", el("span", "", row), el("strong", "", position));
    button.setAttribute("aria-label", name + " · " + t(labels[i]));
    button.onclick = () => {
      list.dataset.index = i;
      for (const other of buttons) other.setAttribute("aria-pressed", other === button);
      for (const cord of document.querySelectorAll("#ia-branch [data-cord]")) {
        cord.classList.toggle("ia-active", Number(cord.dataset.cord) === position);
      }
      $("#ia-row").textContent = name + "  ·  " + t(labels[i]);
    };
    return button;
  });
  list.replaceChildren(...buttons);
  buttons[list.dataset.index ?? 3].click();
}

function inkawasiSums(series, {lines_only: lines, distinct_only: cords, neither: other}) {
  $("#ia-repeats").textContent = t("In {cases} marked sections, counting every row and counting each cord once gave different sums. The published total matched only the rows in {lines} cases, only the cords in {cords} and neither in {other}.",
    {cases: lines + cords + other, lines, cords, other});
  const list = $("#ia-series");
  const all = $("#ia-all");
  const statuses = {strict: "Both conditions met", balanced: "Sum only", mismatch: "Sum differs", unscored: "Set aside"};
  const total = key => series.reduce((sum, entry) => sum + entry[key], 0);
  $("#ia-result").textContent = t("{strict} of {scored} groups we could check met both conditions. We set {skipped} aside. The arithmetic alone cannot tell us whether the deduction was a tax or seed for planting.",
    {strict: total("strict"), scored: total("scored"), skipped: total("total") - total("scored")});

  function show(id) {
    list.dataset.series = id;
    all.setAttribute("aria-pressed", !id);
    for (const row of list.children) row.setAttribute("aria-pressed", row.value === id);
    const current = series.filter(row => !id || row.id === id);
    const groups = current.flatMap(row => row.groups);
    const details = $("#ia-group-list");
    details.replaceChildren();
    for (const entry of current) {
      const list = el("dl");
      for (const [status, label] of Object.entries(statuses)) {
        const matches = entry.groups.flatMap((value, i) => value === status ? [i + 1] : []);
        if (matches.length) list.append(el("dt", "", label), el("dd", "", matches.join(", ")));
      }
      details.append(el("h3", "", entry.id), list);
    }
    $("#ia-legend").replaceChildren(...Object.entries(statuses).map(([status, label]) =>
      el("div", "", el("i", "ia-" + status), label,
        el("strong", "", groups.filter(group => group === status).length))
    ));
  }

  list.replaceChildren(...series.map(({id, groups, strict, scored}) => {
    const marks = el("span", "ia-marks", ...groups.map(status => el("i", "ia-" + status)));
    const row = el("button", "", el("span", "", id), marks, el("strong", "", strict + "/" + scored));
    row.value = id;
    row.setAttribute("aria-label", t("{series} · {strict} of {scored} checked groups meet both conditions", {series: id, strict, scored}));
    row.onclick = () => show(id);
    return row;
  }));
  all.onclick = () => show("");
  show(list.dataset.series || "");
}

function inkawasiLinks([first, second]) {
  $("#ia-links").textContent = t("In the second pair, {left} and {right}, two links occur in all {count} best arrangements in catalogue order. Neither pair keeps a single link across all the checks, even with the direction fixed.",
    {left: second.left, right: second.right, count: format(second.forward.alignments)});
  $("#ia-ways").textContent = format(first.forward.alignments);
  const plot = $("#ia-pair");
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 480 124");
  svg.setAttribute("aria-hidden", "true");
  plot.replaceChildren(el("strong", "", first.left), svg, el("strong", "", first.right));
  function draw(tag, className, attributes) {
    const shape = document.createElementNS(svg.namespaceURI, tag);
    shape.setAttribute("class", className);
    for (const [name, value] of Object.entries(attributes)) shape.setAttribute(name, value);
    svg.append(shape);
  }

  // Only the 16 and 11 identical three-pendant shapes are shown. The rest
  // of the groups cannot take part in a maximum match for this pair.
  const upper = 16, lower = first.forward.maximum;
  function display() {
    svg.replaceChildren();
    const chosen = [];
    for (let i = 0; i < upper; ++i) {
      if (!omitted.has(i)) chosen.push(i);
    }
    chosen.forEach((i, j) => {
      const x = 15 + i * 30;
      const y = 15 + j * 450 / (lower - 1);
      draw("path", "", {d: `M${x} 14 C${x} 61 ${y} 63 ${y} 110`});
      draw("circle", "", {cx: y, cy: 110, r: 8});
    });
    for (let i = 0; i < upper; ++i) {
      draw("circle", omitted.has(i) ? "ia-omit" : "", {cx: 15 + i * 30, cy: 14, r: 8});
    }
    $("#ia-selection").textContent = t("Selected groups on the upper row, from left to right") +
      " — " + chosen.map(i => i + 1).join(", ");
    plot.dataset.omitted = [...omitted].join(",");
  }
  const omitted = new Set((plot.dataset.omitted || "1,4,8,9,14").split(",").map(Number));
  $("#ia-next").onclick = () => {
    // Swap one omitted and one selected group so every click changes the pairing.
    const pick = items => items[Math.floor(Math.random() * items.length)];
    const selected = Array.from({length: upper}, (_, i) => i).filter(i => !omitted.has(i));
    omitted.delete(pick([...omitted]));
    omitted.add(pick(selected));
    display();
  };
  display();
}

function inkawasiPairs(pairs) {
  const modes = [...$("#ia-modes").children];
  function show(conservative) {
    modes.forEach((button, i) => button.setAttribute("aria-pressed", i === Number(conservative)));
    $("#ia-totals").replaceChildren(...pairs.map((pair, i) => {
      const input = conservative ? pair.knownInput : pair.input;
      const output = conservative ? pair.knownOutput : pair.output;
      function bar(code, value) {
        const fill = el("span", "");
        fill.style.width = 100 * value / Math.max(input, output) + "%";
        return el("div", "ia-bar", code, el("div", "", fill), el("strong", "", format(value)));
      }
      const block = el("div", "", el("h3", "", i ? "Hall" : "Corridor"),
        bar(pair.long, input), bar(pair.short, output));
      const note = conservative
        ? t("The {count} unknown outputs would need to add up to at least {amount}.",
          {count: pair.unknownOutputs, amount: format(input - output)})
        : t("Largest single entry on {code} · {peak}", {code: pair.long, peak: format(pair.peak)});
      block.append(el("p", "", note));
      return block;
    }));
    $("#ia-note").textContent = t(conservative
      ? "With uncertain readings set aside, the missing amounts have no known upper limit. The bars now show subtotals."
      : "Each pair has its own scale. The bars show the sums of the recorded values on the main pendants.");
  }
  modes.forEach((button, i) => { button.onclick = () => show(i === 1); });
  show(modes[1].getAttribute("aria-pressed") === "true");
}
