(function () {
  "use strict";
  // To add the article, give it a url. A link without one is not shown.
  const LINKS = [
    { label: "Code, model and docs on GitHub", url: "https://github.com/amjadnaz/power-bi-sales-dashboard" },
    { label: "The article on Medium", url: "" },
    { label: "Data with Baraa course on YouTube", url: "https://www.youtube.com/watch?v=0A2k62YEbfI" },
  ];
  const D = window.DATA, C = window.Charts, $ = (id) => document.getElementById(id);
  const still = matchMedia("(prefers-reduced-motion: reduce)");

  // Build an element. Text is always set as text, never as HTML.
  function make(tag, props, ...kids) {
    const node = document.createElement(tag);
    for (const k in props || {}) k in node && k !== "role" ? (node[k] = props[k]) : node.setAttribute(k, props[k]);
    node.append(...kids);
    return node;
  }
  // "January and August"
  const list = (a) => (a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1]);
  // Arrow keys inside a group of buttons. Returns the button to move to.
  function step(e, items) {
    const at = items.indexOf(document.activeElement), last = items.length - 1;
    const to = { ArrowRight: at + 1, ArrowDown: at + 1, ArrowLeft: at - 1, ArrowUp: at - 1, Home: 0, End: last }[e.key];
    if (to === undefined || at < 0) return null;
    e.preventDefault();
    return items[(to + items.length) % items.length];
  }

  /* ---------- plain figures ---------- */
  const A = D.answers, K = D.cash, used = D.sheets.filter((s) => s.feeds.length).length;
  const exact = (v) => v.toLocaleString("en-GB", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const figures = {
    measure_count: D.measure_count, rules: D.rules.passed, orders: D.totals.orders, compared: D.compared,
    used: used, unused: D.sheets.length - used, process_rows: K.rows, target: C.pct(D.target_share, false),
    summer: C.num(A.summer.total), june: C.num(A.summer.june), discounts: C.num(A.discounts),
    madeup: `The data is made up, and ${D.added.orders} of the ${D.totals.orders} orders were added by a script.`,
  };
  document.querySelectorAll("[data-n]").forEach((n) => (n.textContent = figures[n.dataset.n]));
  document.querySelectorAll("[data-growth]").forEach((n) => (n.textContent = C.pct(D.views[n.dataset.growth].growth)));
  document.querySelectorAll("[data-growth-bug]").forEach((n) => (n.textContent = C.pct(D.bug[n.dataset.growthBug + "_growth"])));

  // Run draw(p) from 0 to 1. With reduced motion it goes straight to the end.
  function play(ms, draw) {
    let id = 0;
    if (still.matches) { draw(1); return () => {}; }
    const start = performance.now();
    (function tick(now) {
      const t = Math.min(1, Math.max(0, (now - start) / ms));
      draw(t);
      if (t < 1) id = requestAnimationFrame(tick);
    })(start);
    return () => cancelAnimationFrame(id);
  }
  play(2200, (t) => C.star($("ministar"), { width: 360, height: 190, p: t }));

  /* ---------- the three answers ---------- */
  const gaps = (yr, from, to) => C.MONTHS.filter((_, m) => m + 1 >= from && m + 1 <= to && !D.months.original[yr][m].orders);
  const reasons = {
    original: `Each year has ${D.views.original.months["2025"]} months with orders, but not the same ones. 2025 has no orders in ${list(gaps("2025", 1, 12))}. 2026 has none in ${list(gaps("2026", 1, 12))}.`,
    window: `This looks like a fair match, but it is not fully fair either. ${list(gaps("2025", D.views.window.from, D.views.window.to))} 2025 had no orders. So this sets ${D.views.window.months["2026"]} months of sales against ${D.views.window.months["2025"]}.`,
    complete: `A script added ${D.added.orders} orders to fill the ${["no", "one", "two", "three", "four"][D.added.months.length]} empty months. Now both years have ${D.views.complete.months["2025"]}. This is still not a trend. There are only ${D.views.complete.orders} orders, and the added months were drawn at random.`,
  };
  let view = "none", from = "none", p = 1, frame = 0, active = null, geo = null;
  const radios = [...document.querySelectorAll("[data-view]")];

  function draw() {
    const w = $("plot").clientWidth, small = w < 560;
    geo = C.sales($("chart"), { id: "c", width: w, height: small ? 270 : 370, font: small ? 13 : 15, left: small ? 32 : 44, from: from, to: view, p: p, active: active, stagger: from === "none" });
    geo.width = w;
  }
  function choose(next, animate) {
    if (next === view) return;
    cancelAnimationFrame(frame);
    from = view; view = next; active = null;
    radios.forEach((r) => {
      const on = r.dataset.view === view;
      r.setAttribute("aria-checked", on);
      r.tabIndex = on ? 0 : -1;
    });
    const v = D.views[view];
    $("reason").textContent = reasons[view];
    $("counted").replaceChildren(...C.YEARS.map((y) => make("div", {},
      make("dt", { textContent: y + " counted" }),
      make("dd", {}, C.num(v.sales[y]), make("small", { textContent: v.months[y] + " months with orders" })))));
    const states = new Set(C.YEARS.flatMap((y) => C.MONTHS.map((_, m) => C.slot(view, y, m).state)));
    document.querySelectorAll("[data-key]").forEach((k) => (k.hidden = !states.has(k.dataset.key)));
    $("readout").textContent = "Tap or point at a month to read its sales.";
    fillTable();
    if (!animate || still.matches) { p = 1; from = view; return draw(); }
    const start = performance.now(), long = from === "none" ? 1100 : 600;
    (function tick(now) {
      const t = Math.min(1, Math.max(0, (now - start) / long));
      p = 1 - Math.pow(1 - t, 3);
      draw();
      if (t < 1) frame = requestAnimationFrame(tick); else { from = view; p = 1; draw(); }
    })(start);
  }
  function say(yr, m) {
    const s = C.slot(view, yr, m);
    if (s.state === "empty") return `${yr} no orders`;
    const n = `${yr} ${C.num(s.sales)} from ${s.orders} ${s.orders === 1 ? "order" : "orders"}`;
    return n + (s.state === "out" ? " (not counted)" : s.state === "added" ? " (added by script)" : "");
  }
  function read(m) {
    if (m === active) return;
    active = m;
    $("readout").textContent = `${C.MONTHS[m]}: ${say("2025", m)}, ${say("2026", m)}.`;
    draw();
  }
  function fillTable() {
    const row = (cells, tag) => make("tr", {}, ...cells.map((c, i) => make(i && tag !== "th" ? "td" : "th", { textContent: c, scope: tag === "th" ? "col" : "row" })));
    const show = (y, m) => { const s = C.slot(view, y, m); return s.state === "empty" ? "no orders" : C.num(s.sales) + (s.state === "out" ? ", not counted" : s.state === "added" ? ", added" : ""); };
    const body = make("tbody");
    C.MONTHS.forEach((name, m) => {
      const r = row([name, show("2025", m), show("2026", m)]);
      r.querySelectorAll("td").forEach((c) => c.removeAttribute("scope"));
      body.append(r);
    });
    $("table").replaceChildren(make("thead", {}, row(["Month", "2025", "2026"], "th")), body);
  }
  radios.forEach((r) => {
    r.addEventListener("click", () => choose(r.dataset.view, true));
    r.addEventListener("keydown", (e) => { const to = step(e, radios); if (to) { to.focus(); choose(to.dataset.view, true); } });
  });
  const at = (e) => {
    const x = e.clientX - $("plot").getBoundingClientRect().left;
    if (x >= geo.left) read(Math.min(11, Math.floor((x - geo.left) / geo.step)));
  };
  $("plot").addEventListener("pointermove", at);
  $("plot").addEventListener("pointerdown", at);
  $("plot").addEventListener("keydown", (e) => {
    const cur = active === null ? -1 : active;
    const to = { ArrowRight: cur + 1, ArrowLeft: cur < 0 ? 11 : cur - 1, Home: 0, End: 11 }[e.key];
    if (to === undefined) return;
    e.preventDefault();
    read((to + 12) % 12);
  });

  /* ---------- the pages, and the large picture ---------- */
  const PAGES = [
    { id: "overview", title: "Overview", qa: [
      ["Are we growing?", `2026 is ${C.pct(Math.abs(D.views.complete.growth), false)} below 2025. With ${D.totals.orders} orders, that is not a trend.`],
      ["Are we making money?", `Profit is ${C.num(A.profit)}, a margin of ${C.pct(D.totals.margin, false)}.`],
      ["Are we close to target?", `${C.pct(D.target_share, false)}, but the targets were made from the sales.`]] },
    { id: "customers", title: "Customers and products", qa: [
      ["Do we depend on a few customers?", `The top five make ${C.pct(A.top5, false)} of sales.`],
      ["Who has never ordered?", `${A.never} of the ${A.customer_list} customers.`],
      ["Does any big seller earn too little?", `No. The lowest margin among the ten biggest products is ${C.pct(A.lowest_margin, false)}.`]] },
    { id: "order-to-cash", title: "Order to cash", qa: [
      ["How long until we are paid?", `${K.days.toFixed(1)} days on average, from order to last payment.`],
      ["Which orders are stuck?", `${K.open} of ${D.totals.orders} are open. A table lists them, longest wait first.`],
      ["How much is unpaid?", `${C.num(K.unpaid)} from ${K.not_paid} delivered orders.`]] },
    { id: "campaigns", title: "Campaigns", qa: [
      ["Did campaigns stay on budget?", `Together they used ${C.pct(A.budget_used, false)}. Three of the six went over their own.`],
      ["Did they get clicks?", `${C.pct(A.click_rate, false)} of the times an ad was shown, at ${A.cost_per_click.toFixed(2)} a click.`],
      ["When was the money spent?", `The biggest month was November 2025, with ${C.num(A.top_month)}.`]] },
  ].map((g) => ({ ...g, src: `assets/screens/${g.id}.png`, alt: `The ${g.title} page of the Power BI report.` }));
  const PROOF = {
    star: ["The model in Power BI", "Power BI model view: six dimension tables and six fact tables joined by relationships."],
    lfl_sales_prev: ["The growth measure in Power BI", "DAX query view. Growth is -3.5% with the fixed measure and 1.7% with the first version."],
    days_order_to_delivery: ["Average per order in Power BI", "DAX query view. 117 rows, 97 orders, 8.29 days per row and 8.48 days per order."],
    order_stage: ["The stuck orders in Power BI", "DAX query view. A list of open orders with their stage and days waiting."],
    top5_share: ["The top-five share in Power BI", "DAX query view. The top five share is 27.6%."],
    campaign_spend_by_day: ["Campaign spend by month in Power BI", "DAX query view. Spend by campaign end date next to spend on the real day."],
  };
  const proof = (id) => open([{ src: `assets/proof/${id}.png`, title: PROOF[id][0], alt: PROOF[id][1] }], 0);
  document.querySelectorAll("[data-proof]").forEach((b) => b.addEventListener("click", () => proof(b.dataset.proof)));

  PAGES.forEach((g, i) => {
    const btn = make("button", { type: "button" }, make("img", { src: g.src.replace(".png", ".webp"), alt: g.alt, width: 1300, height: 731, loading: "lazy" }));
    btn.setAttribute("aria-label", `See the ${g.title} page larger`);
    btn.addEventListener("click", () => open(PAGES, i));
    const dl = make("dl", {}, ...g.qa.map(([q, r]) => make("div", {}, make("dt", { textContent: q }), make("dd", { textContent: r }))));
    $("gallery").append(make("article", {}, btn, make("h3", { textContent: g.title }), dl));
  });
  let set = PAGES, shown = 0;
  function near(on) {
    $("view").classList.toggle("near", on);
    $("zoom").setAttribute("aria-pressed", on);
    $("zoom").textContent = on ? "Zoom out" : "Zoom in";
  }
  function show(i) {
    shown = (i + set.length) % set.length;
    $("big").src = set[shown].src;
    $("big").alt = set[shown].alt;
    $("boxtitle").textContent = set[shown].title;
    near(false);
  }
  function open(items, i) {
    set = items;
    $("boxnav").hidden = items.length < 2;
    show(i);
    $("box").showModal();
  }
  $("zoom").addEventListener("click", () => near(!$("view").classList.contains("near")));
  $("close").addEventListener("click", () => $("box").close());
  $("prev").addEventListener("click", () => show(shown - 1));
  $("next").addEventListener("click", () => show(shown + 1));
  $("box").addEventListener("click", (e) => { if (e.target === $("box")) $("box").close(); });
  $("box").addEventListener("keydown", (e) => {
    if (set.length < 2 || $("view").classList.contains("near")) return; // arrows scroll the zoomed picture
    if (e.key === "ArrowRight") show(shown + 1);
    if (e.key === "ArrowLeft") show(shown - 1);
  });
  // One video at a time
  const videos = [...document.querySelectorAll("video")];
  videos.forEach((v) => v.addEventListener("play", () => videos.forEach((o) => o !== v && o.pause())));

  /* ---------- the filter tests ---------- */
  const cells = (tag, items, scope) => items.map((t) => { const c = make(tag, { textContent: t }); if (scope) c.setAttribute("scope", scope); return c; });
  $("filters").append(
    make("thead", {}, make("tr", {}, ...cells("th", ["Filter", "Sales, Python", "Sales, Power BI", "Margin, Python", "Margin, Power BI"], "col"))),
    make("tbody", {}, ...D.filters.map((f) => make("tr", {}, ...cells("th", [f.label], "row"),
      ...cells("td", [exact(f.script.sales), exact(f.model.sales), C.pct(f.script.margin, false), C.pct(f.model.margin, false)])))));

  /* ---------- the model ---------- */
  const cols = {
    left: ["fact_sales", "fact_order_process", "fact_sales_target"],
    mid: ["dim_order_flags", "dim_geo", "dim_customer", "dim_date", "dim_products", "dim_campaign"],
    right: ["fact_inventory", "fact_promo_coverage", "fact_campaign"],
  };
  const nodes = {}, about = Object.fromEntries(D.tables.map((t) => [t.name, t.about]));
  let picked = "fact_sales";
  const chips = D.sheets.map((s) => {
    const li = make("li", { textContent: s.name });
    if (!s.feeds.length) { li.className = "unused"; li.append(make("span", { textContent: " not used" })); }
    $("sheets").append(li);
    return li;
  });
  for (const c in cols) cols[c].forEach((n) => {
    nodes[n] = make("button", { type: "button", className: "node " + (n.startsWith("dim") ? "dim" : "fact"), textContent: n });
    nodes[n].addEventListener("click", () => pick(n));
    document.querySelector(`[data-col=${c}]`).append(nodes[n]);
  });
  function wires() {
    const box = $("map").getBoundingClientRect(), pairs = {};
    D.links.forEach((l) => (pairs[l.many + l.one] = pairs[l.many + l.one] || []).push(l));
    $("wires").replaceChildren();
    D.links.forEach((l) => {
      const a = nodes[l.one].getBoundingClientRect(), b = nodes[l.many].getBoundingClientRect();
      const set = pairs[l.many + l.one], off = (set.indexOf(l) - (set.length - 1) / 2) * 6;
      const y1 = a.top + a.height / 2 - box.top + off, y2 = b.top + b.height / 2 - box.top + off;
      let d;
      if (Math.abs(a.left + a.width / 2 - b.left - b.width / 2) < 40) { // same column: go round the side
        const x1 = a.right - box.left, x2 = b.right - box.left, x = Math.max(x1, x2) + 26;
        d = `M${x1} ${y1}C${x} ${y1} ${x} ${y2} ${x2} ${y2}`;
      } else {
        const right = b.left > a.left, x1 = (right ? a.right : a.left) - box.left, x2 = (right ? b.left : b.right) - box.left, m = (x1 + x2) / 2;
        d = `M${x1} ${y1}C${m} ${y1} ${m} ${y2} ${x2} ${y2}`;
      }
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("d", d);
      path.setAttribute("class", (l.active ? "" : "off ") + (l.many === picked || l.one === picked ? "on" : "fade"));
      $("wires").append(path);
    });
  }
  function pick(n) {
    picked = n;
    const mine = D.links.filter((l) => l.many === n || l.one === n);
    const close = new Set(mine.flatMap((l) => [l.many, l.one]));
    for (const k in nodes) { nodes[k].setAttribute("aria-pressed", k === n); nodes[k].classList.toggle("far", !close.has(k)); }
    const from = D.sheets.filter((s, i) => { const yes = s.feeds.includes(n); chips[i].classList.toggle("on", yes); return yes; }).map((s) => s.name);
    const on = mine.filter((l) => l.active), off = mine.filter((l) => !l.active);
    const item = (l) => {
      const other = l.many === n ? l.one : l.many;
      const li = make("li", {}, make("code", { textContent: `${other} on ${l.column}` }));
      if (l.active) li.append(l.why + ".");
      else li.append("Not active. " + (l.used === "Nothing yet" ? "No measure uses it yet." : `Used by ${l.used}.`));
      return li;
    };
    $("panel").replaceChildren(make("h3", { textContent: n }), make("p", { textContent: about[n] }),
      make("p", { className: "from", textContent: from.length ? `Built from ${list(from)}.` : "Made in DAX, not from a sheet." }), make("ul", {}, ...on.concat(off).map(item)));
    wires();
  }

  /* ---------- the blank month ---------- */
  const fixes = [...document.querySelectorAll("[data-fix]")];
  let fixed = -1, blankP = 0, stop = () => {};
  const drawBlank = () => { const w = $("blank").clientWidth; C.blank($("blank"), { width: w, height: w < 520 ? 270 : 330, font: w < 520 ? 12 : 14, p: blankP }); };
  function fix(to, animate) {
    if (to === fixed) return;
    fixed = to;
    fixes.forEach((b) => { const on = +b.dataset.fix === to; b.setAttribute("aria-checked", on); b.tabIndex = on ? 0 : -1; });
    const B = D.blank;
    $("blanktext").textContent = to
      ? `One Power Query step keeps the date and drops the time. Now ${B.months} months have sales, and the total is still ${exact(B.total)}. I checked the total to make sure no sales were lost.`
      : `All ${exact(B.total)} sat on a row with no month. The orders carried a time, such as ${B.stamp.slice(11)}, and the date table holds midnight. None of the ${B.lines} order lines matched, and there was no error message.`;
    $("blank").setAttribute("aria-label", to ? `Sales are spread over ${B.months} months. The blank month is gone.` : `One bar of ${exact(B.total)} on a blank month. Every real month is empty.`);
    stop();
    const start = blankP;
    if (!animate) { blankP = to; return drawBlank(); }
    stop = play(1000, (t) => { blankP = start + (to - start) * t * t * (3 - 2 * t); drawBlank(); });
  }
  fixes.forEach((b) => {
    b.addEventListener("click", () => fix(+b.dataset.fix, true));
    b.addEventListener("keydown", (e) => { const to = step(e, fixes); if (to) { to.focus(); fix(+to.dataset.fix, true); } });
  });

  /* ---------- DAX ---------- */
  function colour(code) {
    const out = document.createDocumentFragment();
    const rule = /(\[[^\]]+\])|\b(VAR|RETURN)\b|\b([A-Z][A-Z0-9]+)(?=\()/g;
    let last = 0, m;
    while ((m = rule.exec(code))) {
      out.append(code.slice(last, m.index), make("span", { className: m[1] ? "ref" : m[2] ? "kw" : "fn", textContent: m[0] }));
      last = rule.lastIndex;
    }
    out.append(code.slice(last));
    return out;
  }
  async function copy(text) {
    try { await navigator.clipboard.writeText(text); return true; } catch (e) { /* try the older way */ }
    const t = make("textarea", { value: text });
    t.style.cssText = "position:fixed;opacity:0";
    document.body.append(t);
    t.select();
    const ok = document.execCommand("copy");
    t.remove();
    return ok;
  }
  const tabs = D.measures.map((x, i) => {
    const t = make("button", { type: "button", role: "tab", id: "tab" + i, textContent: x.name });
    t.setAttribute("aria-controls", "code");
    t.addEventListener("click", () => tab(i));
    $("tabs").append(t);
    return t;
  });
  $("tabs").addEventListener("keydown", (e) => { const to = step(e, tabs); if (to) { to.focus(); tab(tabs.indexOf(to)); } });
  const RESULT = {
    lfl_sales_prev: `Used in the growth measure, which returns ${C.pct(D.bug.right_growth)}.`,
    days_order_to_delivery: `Returns ${K.per_order.toFixed(2)} days. A plain average of the rows gives ${K.per_row.toFixed(2)}, because some orders count twice.`,
    order_stage: `Finds ${K.open} open orders: ${K.not_shipped} not shipped, ${K.not_delivered} not delivered and ${K.not_paid} not paid.`,
    top5_share: `Returns ${C.pct(A.top5, false)} for all the data.`,
    campaign_spend_by_day: `Puts ${C.num(A.summer.june)} of Summer Sale in June and ${C.num(A.summer.july)} in July, not all ${C.num(A.summer.total)} in July.`,
  };
  function tab(i) {
    tabs.forEach((t, k) => { t.setAttribute("aria-selected", k === i); t.tabIndex = k === i ? 0 : -1; });
    const x = D.measures[i], btn = make("button", { type: "button", textContent: "Copy DAX" });
    const see = make("button", { type: "button", className: "text", textContent: "See it run in Power BI" });
    see.addEventListener("click", () => proof(x.name));
    btn.addEventListener("click", async () => {
      btn.textContent = (await copy(x.dax)) ? "Copied" : "Copy failed";
      btn.focus();
      setTimeout(() => (btn.textContent = "Copy DAX"), 2000);
    });
    $("code").setAttribute("aria-labelledby", "tab" + i);
    $("code").replaceChildren(make("div", { className: "about" }, make("p", { textContent: x.about }), btn), make("pre", { tabIndex: 0 }, make("code", {}, colour(x.dax))),
      make("p", { className: "result", textContent: RESULT[x.name] + " " }), see);
  }

  /* ---------- checks and credits ---------- */
  const B = D.bug, two = { 1: "one", 2: "two", 3: "three" }[B.missed_days.length] || B.missed_days.length;
  $("bugtext").textContent = `The first version ended last year on the date of the latest order, ${B.cut_day} December. With the full data, that leaves out ${two} orders from late December 2025, worth ${C.num(B.missed_sales)}, and turns a fall into a rise. The fixed measure compares whole months.`;
  $("wrong").textContent = C.pct(B.wrong_growth);
  $("right").textContent = C.pct(B.right_growth);
  $("deccap").textContent = "December 2025. Each dot is an order. The red days were left out.";
  $("december").setAttribute("aria-label", `Days in December 2025 with orders: ${list(B.december_days)}. The days after ${B.cut_day} December were left out, so the orders on ${list(B.missed_days)} December were missed.`);
  LINKS.filter((l) => l.url).forEach((l) => $("links").append(make("li", {}, make("a", { href: l.url, textContent: l.label }))));

  $("cashtext").textContent = `It takes ${K.days.toFixed(1)} days on average from the order to the last payment. Most of that is waiting for the customer to pay. Each order counts once, even when it ships in two parcels. A step only counts the orders that reached it, so the steps don’t add up exactly to the total.`;
  K.steps.forEach((s) => {
    const li = make("li", {}, make("b", { textContent: s.days.toFixed(1) }), make("span", { textContent: s.name }));
    li.style.setProperty("--days", s.days);
    $("steps").append(li);
  });
  $("opentext").textContent = `${K.open} of ${D.totals.orders} orders are still open: ${K.not_shipped} not shipped, ${K.not_delivered} not delivered and ${K.not_paid} not paid. The unpaid ones are worth ${C.num(K.unpaid)}. ${K.overpaid === 5 ? "Five" : K.overpaid} invoices were paid in full and then paid again for half the amount. I would ask finance about those.`;

  // Mark the section in view on the rail
  const rail = [...document.querySelectorAll(".rail a")];
  const parts = rail.map((r) => document.querySelector(r.hash));
  function mark() {
    const end = innerHeight + scrollY >= document.documentElement.scrollHeight - 2;
    const at = end ? parts.length - 1 : parts.findLastIndex((s) => s.getBoundingClientRect().top <= innerHeight * 0.45);
    rail.forEach((r, i) => (i === at ? r.setAttribute("aria-current", "true") : r.removeAttribute("aria-current")));
  }
  addEventListener("scroll", mark, { passive: true });
  mark();

  function dec() {
    const w = $("december").clientWidth, small = w < 620;
    C.december($("december"), { width: w, cols: small ? 7 : 16, font: 14 });
  }
  const layout = () => { if ($("plot").clientWidth < 100) return; draw(); wires(); dec(); drawBlank(); };
  tab(0);
  fix(0, false);
  choose("original", true);
  pick(picked);
  dec();
  let wide = document.body.clientWidth;
  addEventListener("resize", () => { const w = document.body.clientWidth; if (w !== wide) { wide = w; layout(); } });
  if (document.fonts) document.fonts.ready.then(layout);
})();
