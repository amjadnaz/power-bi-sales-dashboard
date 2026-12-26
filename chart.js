// The star schema, the blank month, the sales chart and the December strip. All are drawn only from window.DATA.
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

  // The 23 sheets move into the tables they feed. p: 0 is the workbook, 1 is the star.
  const PLACE = {
    fact_sales: [0, 0], fact_order_process: [0, 1], fact_sales_target: [0, 2],
    dim_order_flags: [1, 0], dim_geo: [1, 1], dim_customer: [1, 2], dim_date: [1, 3], dim_products: [1, 4], dim_campaign: [1, 5],
    fact_inventory: [2, 0], fact_promo_coverage: [2, 1], fact_campaign: [2, 2],
  };
  const clamp = (x) => Math.max(0, Math.min(1, x));
  const smooth = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
  function star(svg, o) {
    const D = window.DATA, W = o.width, H = o.height, p = o.p, fs = o.font;
    const nw = W * (fs ? 0.215 : 0.2), nh = H * (fs ? 0.105 : 0.1);
    const at = (t) => { const [c, r] = PLACE[t]; return [nw / 2 + 2 + c * (W - nw - 4) / 2, c === 1 ? H * (r + 0.5) / 6 : H * (r + 0.5) / 3]; };
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.replaceChildren();
    const wire = smooth((p - 0.72) / 0.28), line = "#6F879C";
    D.links.forEach((l) => {
      if (!wire) return;
      const a = at(l.one), b = at(l.many), side = b[0] > a[0] ? 1 : -1;
      const x1 = a[0] + side * nw / 2, x2 = b[0] - side * nw / 2, m = (x1 + x2) / 2, x3 = a[0] + nw / 2, out = x3 + nw * 0.3;
      const d = a[0] === b[0] ? `M${x3} ${a[1]}C${out} ${a[1]} ${out} ${b[1]} ${x3} ${b[1]}` : `M${x1} ${a[1]}C${m} ${a[1]} ${m} ${b[1]} ${x2} ${b[1]}`; // same column: go round the side
      const w = el("path", { d: d, fill: "none", stroke: line, "stroke-width": o.stroke || 1.5, pathLength: 1 }, svg);
      if (l.active) { w.setAttribute("stroke-dasharray", "1 1"); w.setAttribute("stroke-dashoffset", 1 - wire); }
      else { w.removeAttribute("pathLength"); w.setAttribute("stroke-dasharray", "2 6"); w.setAttribute("opacity", wire * 0.8); }
    });
    const node = smooth((p - 0.5) / 0.2), cols = 5, rows = 5, tw = W / cols * 0.88, th = H / rows * 0.6;
    if (node) Object.keys(PLACE).forEach((t) => {
      const [x, y] = at(t), fact = t.startsWith("fact"), g = el("g", { opacity: node }, svg);
      el("rect", { x: x - nw / 2, y: y - nh / 2, width: nw, height: nh, rx: fact ? nh / 2 : 3, fill: fact ? "#1F7A8C" : "#fff", stroke: fact ? "#1F7A8C" : "#1B2A41", "stroke-width": o.stroke || 1.5 }, g);
      if (fs) el("text", { x: x, y: y + fs * 0.35, "text-anchor": "middle", "font-size": fs, "font-weight": 600, fill: fact ? "#fff" : "#1B2A41", opacity: smooth((p - 0.64) / 0.08) }, g).textContent = t;
    });
    D.sheets.forEach((s, i) => {
      const c = i % cols, r = Math.floor(i / cols), x0 = W * (c + 0.5) / cols, y0 = H * (r + 0.5) / rows;
      const tilt = o.tilt ? [-5, 4, -2, 6, -4, 3, 5][i % 7] : 0, seen = o.seen === undefined ? 1 : smooth(o.seen * 6 - i * 0.2);
      const go = smooth((p - (i / D.sheets.length) * 0.14) / 0.5), gone = 1 - smooth((p - 0.48) / 0.16);
      (s.feeds.length ? s.feeds : [null]).forEach((t) => {
        const end = t ? at(t) : [x0, y0 + H * 0.12], fade = seen * (t ? gone : 1 - smooth(p / 0.25));
        if (fade < 0.01) return;
        const w = mix(tw, t ? nw : tw, go), h = mix(th, t ? nh : th, go);
        const g = el("g", { transform: `translate(${mix(x0, end[0], go)} ${mix(y0, end[1], go)}) rotate(${tilt * (1 - go)})`, opacity: fade }, svg);
        el("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: 2, fill: "#fff", stroke: "#9DB4C6", "stroke-width": 1.5 }, g);
        el("rect", { x: -w / 2, y: -h / 2, width: w, height: Math.max(3, h * 0.12), fill: "#E0A458" }, g);
        if (fs) el("text", { y: fs * 0.45, "text-anchor": "middle", "font-size": fs, "font-weight": 600, fill: "#1B2A41", opacity: 1 - smooth((p - 0.42) / 0.1) }, g).textContent = s.name;
      });
    });
  }

  // Original data. p: 0 has every sale on one blank month, 1 has each sale in its own month.
  function blank(svg, o) {
    const D = window.DATA, W = o.width, H = o.height, p = o.p, fs = o.font, left = fs * 3.2, top = fs * 1.6, base = H - fs * 2.9;
    const plotH = base - top, step = (W - left) / 25.6, bar = step * 0.72, max = mix(560000, 50000, p);
    const h = (v) => (v / max) * plotH, x = (k) => left + step * (k ? k + 0.6 : 0) + (step - bar) / 2;
    const ink = "#1B2A41", soft = "#475871";
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.replaceChildren();
    [[0, 1], [250000, 1 - p * 2], [500000, 1 - p * 2], [20000, p * 2 - 1], [40000, p * 2 - 1]].forEach(([v, seen]) => {
      if (seen <= 0 || h(v) > plotH) return;
      const g = el("g", { opacity: Math.min(1, seen) }, svg);
      el("line", { x1: left, x2: W, y1: base - h(v), y2: base - h(v), stroke: v ? "#CBD7E1" : "#7E95AB" }, g);
      el("text", { x: left - fs * 0.5, y: base - h(v) + fs * 0.35, "text-anchor": "end", "font-size": fs, fill: soft }, g).textContent = v ? v / 1000 + "k" : "0";
    });
    let stack = 0;
    YEARS.forEach((yr, i) => D.months.original[yr].forEach((c, m) => {
      const k = 1 + i * 12 + m, mid = x(k) + bar / 2;
      if (step >= fs * 0.95) el("text", { x: mid, y: base + fs * 1.25, "text-anchor": "middle", "font-size": fs * 0.9, fill: soft }, svg).textContent = MONTHS[m][0];
      if (!c.orders) return;
      el("rect", { x: mix(x(0), x(k), p), y: base - h(stack * (1 - p)) - h(c.sales), width: bar, height: Math.max(1, h(c.sales) - (1 - p)), fill: p < 0.5 ? "#D1495B" : "#1F7A8C" }, svg);
      stack += c.sales;
    }));
    YEARS.forEach((yr, i) => el("text", { x: (x(1 + i * 12) + x(12 + i * 12) + bar) / 2, y: base + fs * 2.6, "text-anchor": "middle", "font-size": fs, "font-weight": 600, fill: ink }, svg).textContent = yr);
    el("text", { x: x(0) + bar / 2, y: base + fs * 2.6, "text-anchor": "middle", "font-size": fs, "font-weight": 600, fill: p < 0.5 ? "#A92F41" : soft }, svg).textContent = "Blank";
    if (p < 0.4) el("text", { x: x(0) + bar + fs * 0.7, y: base - h(D.blank.total) + fs * 1, "font-size": fs * 1.25, "font-weight": 600, fill: "#A92F41", opacity: 1 - p * 2.5 }, svg).textContent = num(D.blank.total) + " with no month";
  }

  const pct = (v, sign) => (sign === false ? "" : v < 0 ? "\u2212" : "+") + (Math.abs(v) * 100).toFixed(1) + "%";
  const num = (v) => Math.round(v).toLocaleString("en-GB");
  window.Charts = { star: star, blank: blank, sales: sales, december: december, slot: slot, pct: pct, num: num, MONTHS: MONTHS, YEARS: YEARS };
})();
