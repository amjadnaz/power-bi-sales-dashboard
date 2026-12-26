// The sales chart and the December strip. Both are drawn only from window.DATA.
// The page and the launch video use this same file.
(function () {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const MONTHS = ["January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December"];
  const YEARS = ["2025", "2026"];
  const FILL = { 2025: "#A9CCD6", 2026: "#E0A458" };
  const TOP = 50000;
  const mix = (a, b, p) => a + (b - a) * p;

  function el(name, attrs, parent) {
    const node = document.createElementNS(NS, name);
    for (const k in attrs) node.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(node);
    return node;
  }

  // One month of one year, in one view: its sales, and whether the view counts it.
  function slot(view, year, m) {
    const D = window.DATA;
    if (view === "none") return { sales: 0, orders: 0, state: "none" };
    const src = view === "complete" ? "extended" : "original";
    const cell = D.months[src][year][m];
    const v = D.views[view];
    const key = year + "-" + String(m + 1).padStart(2, "0");
    let state = "counted";
    if (!cell.orders) state = "empty";
    else if (m + 1 < v.from || m + 1 > v.to) state = "out";
    else if (view === "complete" && D.added.months.includes(key)) state = "added";
    return { sales: cell.sales, orders: cell.orders, state: state };
  }

  // Draw the chart part of the way (p from 0 to 1) between two views.
  function sales(svg, o) {
    const D = window.DATA, W = o.width, H = o.height, p = o.p;
    const fs = o.font || 14, left = o.left === undefined ? 44 : o.left, top = fs * 2.6, bottom = fs * 2.1;
    const plotH = H - top - bottom, base = top + plotH, step = (W - left) / 12;
    const gap = Math.max(2, step * 0.05), bar = Math.min(step * 0.36, 60);
    const y = (v) => base - (v / TOP) * plotH;
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    svg.replaceChildren();
    const defs = el("defs", {}, svg);
    YEARS.forEach((yr) => {
      const pat = el("pattern", { id: o.id + "-hatch-" + yr, width: 8, height: 8, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, defs);
      el("rect", { width: 8, height: 8, fill: FILL[yr] }, pat);
      el("rect", { width: 3.4, height: 8, fill: "#1B2A41" }, pat);
    });

    // The window of months being counted
    const span = (view) => (view === "none" ? [0, 12] : [D.views[view].from - 1, D.views[view].to]);
    const a = span(o.from), b = span(o.to);
    const x0 = left + step * mix(a[0], b[0], p), x1 = left + step * mix(a[1], b[1], p);
    el("rect", { x: x0, y: top - 8, width: x1 - x0, height: plotH + 8, fill: "#25395A" }, svg);
    el("path", { d: `M${x0 + 1.5} ${top + 2}V${top - 8}H${x1 - 1.5}V${top + 2}`, fill: "none", stroke: "#fff", "stroke-width": o.stroke || 2.5 }, svg);
    const t = el("text", { x: (x0 + x1) / 2, y: top - 8 - fs * 0.6, "text-anchor": "middle", fill: "#fff", "font-size": fs }, svg);
    t.textContent = "Months counted";

    [0, 20000, 40000].forEach((v) => {
      el("line", { x1: left, x2: W, y1: y(v), y2: y(v), stroke: v ? "#3C4F6E" : "#8FA3BC", "stroke-width": 1 }, svg);
      if (left > 10) el("text", { x: left - 8, y: y(v) + fs * 0.35, "text-anchor": "end", fill: "#C6D3E1", "font-size": fs }, svg).textContent = v ? v / 1000 + "k" : "0";
    });

    for (let m = 0; m < 12; m++) {
      const mid = left + step * (m + 0.5);
      if (o.active === m) el("rect", { x: left + step * m, y: top - 6, width: step, height: plotH + 6, fill: "#fff", opacity: 0.12 }, svg);
      YEARS.forEach((yr, i) => {
        const s = slot(o.from, yr, m), e = slot(o.to, yr, m);
        const x = i ? mid + gap / 2 : mid - gap / 2 - bar;
        const q = o.stagger ? Math.max(0, Math.min(1, p * 1.6 - (m / 11) * 0.6)) : p;
        const h = (mix(s.sales, e.sales, q) / TOP) * plotH;
        const seen = (c) => (c.state === "out" ? 0.2 : 1);
        const hole = mix(s.state === "empty" ? 1 : 0, e.state === "empty" ? 1 : 0, p);
        if (h > 0.5) {
          const r = Math.min(4, h), d = `M${x} ${base}V${base - h + r}Q${x} ${base - h} ${x + r} ${base - h}H${x + bar - r}Q${x + bar} ${base - h} ${x + bar} ${base - h + r}V${base}Z`;
          const fill = e.state === "added" || s.state === "added" ? `url(#${o.id}-hatch-${yr})` : FILL[yr];
          el("path", { d: d, fill: fill, opacity: mix(seen(s), seen(e), p) }, svg);
        }
        if (hole > 0.01) el("rect", { x: x + 1, y: base - plotH * 0.2, width: bar - 2, height: plotH * 0.2 - 1, rx: 3, fill: "none", stroke: FILL[yr], "stroke-width": 1.5, "stroke-dasharray": "4 4", opacity: hole }, svg);
      });
      el("text", { x: mid, y: base + fs * 1.5, "text-anchor": "middle", fill: "#E4ECF3", "font-size": fs }, svg)
        .textContent = step < 38 ? MONTHS[m][0] : MONTHS[m].slice(0, 3);
    }
    return { left: left, step: step };
  }

  // December of the earlier year: one box per day, one dot per order.
  function december(svg, o) {
    const B = window.DATA.bug, W = o.width, cols = o.cols, cell = W / cols, rows = Math.ceil(31 / cols);
    const fs = o.font, p = o.p === undefined ? 1 : o.p, rowH = Math.max(cell * (cols > 20 ? 1.7 : 1), fs * 2.9);
    svg.setAttribute("viewBox", `0 0 ${W} ${rowH * rows}`);
    svg.replaceChildren();
    for (let d = 1; d <= 31; d++) {
      const x = ((d - 1) % cols) * cell, y = Math.floor((d - 1) / cols) * rowH;
      const late = d > B.cut_day, n = B.december_days.filter((k) => k === d).length;
      el("rect", { x: x + 1.5, y: y + 1.5, width: cell - 3, height: rowH - 3, rx: 3, fill: late ? "#FBE9EB" : "#DCE9EF", stroke: late ? "#D1495B" : "none", "stroke-width": 1.5, opacity: late ? p : 1 }, svg);
      el("text", { x: x + cell / 2, y: y + fs * 1.25, "text-anchor": "middle", fill: "#1B2A41", "font-size": fs }, svg).textContent = d;
      for (let k = 0; k < n; k++) el("circle", { cx: x + cell / 2, cy: y + rowH - fs * 0.95 - k * fs, r: Math.min(fs * 0.45, cell * 0.24), fill: late ? "#D1495B" : "#1F7A8C" }, svg);
    }
  }

  const pct = (v, sign) => (sign === false ? "" : v < 0 ? "\u2212" : "+") + (Math.abs(v) * 100).toFixed(1) + "%";
  const num = (v) => Math.round(v).toLocaleString("en-GB");
  window.Charts = { sales: sales, december: december, slot: slot, pct: pct, num: num, MONTHS: MONTHS, YEARS: YEARS };
})();
