(function () {
  "use strict";
  // Fill these in when the addresses exist. Until then the page shows a marked placeholder.
  const LINKS = [
    { label: "Code and docs for this project", placeholder: "Repo link goes here", url: "https://github.com/amjadnaz/power-bi-sales-dashboard" },
    { label: "The story behind it, on Medium", placeholder: "Medium link goes here", url: "" },
  ];
  const PAGES = [
    { id: "overview", title: "Overview", asks: ["Are we growing?", "Are we close to target?", "Are we making money?"] },
    { id: "customers", title: "Customers and products", asks: ["Who buys, and from where?", "Which products earn money?"] },
    { id: "order-to-cash", title: "Order to cash", asks: ["How long does it take to get paid?", "Which orders are stuck?"] },
    { id: "campaigns", title: "Campaigns", asks: ["Did campaigns stay on budget?", "Did they get clicks?"] },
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
  const figures = {
    measure_count: D.measure_count, rules: D.rules.passed, orders: D.totals.orders,
    sales: C.num(D.totals.sales), margin: C.pct(D.totals.margin, false), days: D.totals.days_to_cash.toFixed(1),
  };
  document.querySelectorAll("[data-n]").forEach((n) => (n.textContent = figures[n.dataset.n]));
  document.querySelectorAll("[data-growth]").forEach((n) => (n.textContent = C.pct(D.views[n.dataset.growth].growth)));

  /* ---------- the three answers ---------- */
  const gaps = (yr, from, to) => C.MONTHS.filter((_, m) => m + 1 >= from && m + 1 <= to && !D.months.original[yr][m].orders);
  const reasons = {
    original: `Each year has ${D.views.original.months["2025"]} months with orders, but not the same ones. 2025 has no orders in ${list(gaps("2025", 1, 12))}. 2026 has none in ${list(gaps("2026", 1, 12))}.`,
    window: `This looks like a fair match, but it is not fully fair either. ${list(gaps("2025", D.views.window.from, D.views.window.to))} 2025 had no orders. So this sets ${D.views.window.months["2026"]} months of sales against ${D.views.window.months["2025"]}.`,
    complete: `A script added ${D.added.orders} orders to fill the ${["no", "one", "two", "three", "four"][D.added.months.length]} empty months. Now both years have ${D.views.complete.months["2025"]}. This is still not a trend. There are only ${D.views.complete.orders} orders, and the added months were drawn at random.`,
  };
  let view = "none", from = "none", p = 1, frame = 0, active = null, geo = null;
  const radios = [...document.querySelectorAll("[role=radio]")];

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
    $("readout").textContent = "Point at a month to read its sales.";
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

  /* ---------- pictures ---------- */
  const altFor = (g) => D.screens[g.id].placeholder
    ? `Placeholder. The picture of the ${g.title} page is not ready yet.`
    : `The ${g.title} page of the Power BI report. It answers: ${g.asks.join(" ")}`;
  PAGES.forEach((g, i) => {
    const btn = make("button", { type: "button" }, make("img", { src: `assets/screens/${g.id}.png`, alt: altFor(g), width: 3012, height: 1694, loading: i ? "lazy" : "eager" }));
    btn.setAttribute("aria-label", `See the ${g.title} page larger`);
    btn.addEventListener("click", () => { show(i); $("box").showModal(); });
    const cap = make("figcaption", {}, make("h3", { textContent: g.title }), make("ul", {}, ...g.asks.map((q) => make("li", { textContent: q }))));
    if (D.screens[g.id].placeholder) cap.append(make("p", { className: "todo", textContent: "Placeholder picture" }));
    $("gallery").append(make("figure", {}, btn, cap));
  });
  let shown = 0;
  function near(on) {
    $("view").classList.toggle("near", on);
    $("zoom").setAttribute("aria-pressed", on);
    $("zoom").textContent = on ? "Zoom out" : "Zoom in";
  }
  function show(i) {
    shown = (i + PAGES.length) % PAGES.length;
    $("big").src = `assets/screens/${PAGES[shown].id}.png`;
    $("big").alt = altFor(PAGES[shown]);
    $("boxtitle").textContent = PAGES[shown].title;
    near(false);
  }
  $("zoom").addEventListener("click", () => near(!$("view").classList.contains("near")));
  $("close").addEventListener("click", () => $("box").close());
  $("prev").addEventListener("click", () => show(shown - 1));
  $("next").addEventListener("click", () => show(shown + 1));
  $("box").addEventListener("click", (e) => { if (e.target === $("box")) $("box").close(); });
  $("box").addEventListener("close", () => $("gallery").querySelectorAll("button")[shown].focus());
  $("box").addEventListener("keydown", (e) => {
    if ($("view").classList.contains("near")) return; // arrows scroll the zoomed picture
    if (e.key === "ArrowRight") show(shown + 1);
    if (e.key === "ArrowLeft") show(shown - 1);
  });

  /* ---------- clips: listed by build_data.py, and hidden if one is missing ---------- */
  D.clips.forEach((name) => {
    const words = name.replace(".mp4", "").replace(/[-_]/g, " ");
    const title = words[0].toUpperCase() + words.slice(1);
    const v = make("video", { src: "assets/clips/" + name, controls: true, muted: true, playsInline: true, preload: "metadata" });
    v.setAttribute("aria-label", title);
    const fig = make("figure", {}, v, make("figcaption", { textContent: title }));
    v.addEventListener("error", () => { fig.remove(); $("clips").hidden = !document.querySelector(".clips figure"); });
    document.querySelector(".clips").append(fig);
    $("clips").hidden = false;
  });

  /* ---------- the model ---------- */
  const cols = {
    left: ["fact_sales", "fact_order_process", "fact_sales_target"],
    mid: ["dim_order_flags", "dim_geo", "dim_customer", "dim_date", "dim_products", "dim_campaign"],
    right: ["fact_inventory", "fact_promo_coverage", "fact_campaign"],
  };
  const nodes = {}, about = Object.fromEntries(D.tables.map((t) => [t.name, t.about]));
  let picked = "fact_sales";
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
    const on = mine.filter((l) => l.active), off = mine.filter((l) => !l.active);
    const item = (l) => {
      const other = l.many === n ? l.one : l.many;
      const li = make("li", {}, make("code", { textContent: `${other} on ${l.column}` }));
      if (l.active) li.append(l.why + ".");
      else li.append("Not active. " + (l.used === "Nothing yet" ? "No measure uses it yet." : `Used by ${l.used}.`));
      return li;
    };
    $("panel").replaceChildren(make("h3", { textContent: n }), make("p", { textContent: about[n] }), make("ul", {}, ...on.concat(off).map(item)));
    wires();
  }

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
  function tab(i) {
    tabs.forEach((t, k) => { t.setAttribute("aria-selected", k === i); t.tabIndex = k === i ? 0 : -1; });
    const x = D.measures[i], btn = make("button", { type: "button", textContent: "Copy DAX" });
    btn.addEventListener("click", async () => {
      btn.textContent = (await copy(x.dax)) ? "Copied" : "Copy failed";
      btn.focus();
      setTimeout(() => (btn.textContent = "Copy DAX"), 2000);
    });
    $("code").setAttribute("aria-labelledby", "tab" + i);
    $("code").replaceChildren(make("div", { className: "about" }, make("p", { textContent: x.about }), btn), make("pre", { tabIndex: 0 }, make("code", {}, colour(x.dax))));
  }

  /* ---------- checks and credits ---------- */
  const B = D.bug, two = { 1: "one", 2: "two", 3: "three" }[B.missed_days.length] || B.missed_days.length;
  $("bugtext").textContent = `The growth measure stopped last year on the date of the latest order, ${B.cut_day} December. With the full data it would have missed ${two} late-December orders from 2025, worth ${C.num(B.missed_sales)}. It now compares whole months.`;
  $("wrong").textContent = C.pct(B.wrong_growth);
  $("right").textContent = C.pct(B.right_growth);
  $("deccap").textContent = "December 2025. Each dot is an order. The red days were left out.";
  $("december").setAttribute("aria-label", `Days in December 2025 with orders: ${list(B.december_days)}. The days after ${B.cut_day} December were left out, so the orders on ${list(B.missed_days)} December were missed.`);
  $("limit-trend").textContent = `${D.totals.orders} orders are too few to call anything a trend.`;
  $("limit-target").textContent = `Targets were made from the sales themselves. So reaching ${Math.round(D.target_share * 100)}% of target says nothing about performance.`;
  $("madeup").textContent = `The data is made up. ${D.added.orders} of the ${D.totals.orders} orders were added by a script.`;
  LINKS.forEach((l) => $("links").append(make("li", {}, l.url ? make("a", { href: l.url, textContent: l.label }) : make("span", { className: "ph", textContent: l.placeholder }))));

  function dec() {
    const w = $("december").clientWidth, small = w < 620;
    C.december($("december"), { width: w, cols: small ? 7 : 16, font: 14 });
  }
  const layout = () => { draw(); wires(); dec(); };
  tab(0);
  choose("original", true);
  pick(picked);
  dec();
  let wide = innerWidth;
  addEventListener("resize", () => { if (innerWidth !== wide) { wide = innerWidth; layout(); } });
  if (document.fonts) document.fonts.ready.then(layout);
})();
