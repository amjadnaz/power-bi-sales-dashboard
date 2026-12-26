"""Write site/data.js, the only place the web page gets its figures from.

Reads the two workbooks, docs/expected_values.json, docs/measures.md,
docs/model.md and docs/data-dictionary.md. Stops if they disagree.
Run it again after changing the data, the pictures or the clips:

    uv run --with pandas --with openpyxl python3 -I site/build_data.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

SITE = Path(__file__).resolve().parent
REPO = SITE.parent
DOCS = REPO / "docs"
EXPECTED = json.loads((DOCS / "expected_values.json").read_text())
MEASURES_SHOWN = ["total_cost", "lfl_sales_prev", "top5_share", "campaign_spend_by_day", "days_order_to_cash"]
PAGES = ["overview", "customers", "order-to-cash", "campaigns"]


def same(a, b, what):
    if abs(a - b) > 0.006:
        raise SystemExit(f"{what}: {a} from the workbook, {b} expected")


# ---------- orders ----------
def load(kind):
    book = pd.read_excel(REPO / f"data/{kind}/dataset.xlsx", sheet_name=["ORDERS_2025", "ORDERS_2026"])
    o = pd.concat(book.values(), ignore_index=True)
    o["day"] = pd.to_datetime(o.OrderDate).dt.normalize()
    return o.assign(year=o.day.dt.year, month=o.day.dt.month)


old, new = load("original"), load("extended")
added = new[~new.OrderID.isin(old.OrderID)]


def view(orders, first, last):
    """What each year sold between two months, and the growth that gives."""
    inside = orders[orders.month.between(first, last)]
    sales = inside.groupby("year").OrderTotal.sum()
    return {
        "from": first, "to": last,
        "sales": {str(y): round(float(sales[y]), 2) for y in (2025, 2026)},
        "months": {str(y): int(inside[inside.year == y].month.nunique()) for y in (2025, 2026)},
        "orders": len(inside),
        "growth": float(sales[2026] / sales[2025] - 1),
    }


def grid(orders):
    sums = orders.groupby(["year", "month"]).OrderTotal.agg(["sum", "size"])
    return {str(y): [{"sales": round(float(sums["sum"].get((y, m), 0)), 2),
                      "orders": int(sums["size"].get((y, m), 0))} for m in range(1, 13)]
            for y in (2025, 2026)}


views = {"original": view(old, 1, 12), "window": view(old, 2, 10), "complete": view(new, 1, 12)}
months = {"original": grid(old), "extended": grid(new)}
for row in EXPECTED["all"]["overview"]["by_month"]:
    y, m = row["month"].split("-")
    same(months["extended"][y][int(m) - 1]["sales"], row["sales"], row["month"])
same(views["complete"]["growth"] * 1000, EXPECTED["growth_2026_vs_2025"]["total_sales"] * 1000, "Growth")
same(len(new), EXPECTED["all"]["overview"]["orders"], "Orders")

# ---------- the bug: last year stopped on the date of the latest order ----------
latest = new.day.max()
cut = latest - pd.DateOffset(years=1)
missed = new[(new.year == cut.year) & (new.day > cut)].sort_values("day")
this_year = new[new.year == latest.year].OrderTotal.sum()
stopped = new[(new.year == cut.year) & (new.day <= cut)].OrderTotal.sum()
december = new[(new.year == cut.year) & (new.month == 12)]
bug = {
    "cut_day": int(cut.day),
    "missed_days": [int(d) for d in missed.day.dt.day],
    "missed_sales": round(float(missed.OrderTotal.sum()), 2),
    "december_days": sorted(int(d) for d in december.day.dt.day),
    "wrong_growth": float(this_year / stopped - 1),
    "right_growth": views["complete"]["growth"],
}

# ---------- rules the added rows must pass ----------
run = subprocess.run([sys.executable, "-I", str(REPO / "scripts/check_extended_data.py")],
                     capture_output=True, text=True)
rules = {"passed": len(re.findall(r"^PASS", run.stdout, re.M)), "failed": len(re.findall(r"^FAIL", run.stdout, re.M))}
if run.returncode:
    raise SystemExit(f"check_extended_data.py failed:\n{run.stdout}{run.stderr}")

# ---------- measures ----------
text = (DOCS / "measures.md").read_text()
found = {n: (" ".join(p.split()), d.strip()) for n, p, d in
         re.findall(r"^### `(\w+)`\n\n(.+?)\n\n```dax\n(.+?)```", text, re.M | re.S)}
if len(found) != int(re.search(r"has (\d+) measures", text)[1]):
    raise SystemExit("docs/measures.md: the stated number of measures does not match the list")
measures = [{"name": n, "about": found[n][0], "dax": found[n][1]} for n in MEASURES_SHOWN]

# ---------- model ----------
model = (DOCS / "model.md").read_text()
about = {n: b.strip() for n, b in re.findall(
    r"^## `(\w+)`\n\n(.+?)\n", (DOCS / "data-dictionary.md").read_text(), re.M)}
links = []
for section, active in (("## Active relationships", True), ("## Relationships that are not active", False)):
    body = model.split(section, 1)[1].split("\n## ", 1)[0]
    for line in body.splitlines():
        cells = [c.strip() for c in line.strip("| ").split(" | ")]
        ends = re.findall(r"^`(\w+)\.(\w+)`$", "\n".join(cells[:2]), re.M)
        if len(ends) != 2:
            continue
        link = {"many": ends[0][0], "column": ends[0][1], "one": ends[1][0], "key": ends[1][1], "active": active}
        if active:
            link |= {"both": cells[2].startswith("Both"), "why": cells[3].replace("`", "")}
        else:
            link |= {"both": False, "why": cells[2].replace("`", ""), "used": cells[3].replace("`", "")}
        links.append(link)
stated = int(re.search(r"The (\d+) relationships", model)[1])
if len(links) != stated:
    raise SystemExit(f"docs/model.md: read {len(links)} relationships, it says {stated}")
names = sorted({l[s] for l in links for s in ("many", "one")})
tables = [{"name": n, "about": about[n]} for n in names]

# ---------- pictures and clips ----------
screens = {}
for page in PAGES:
    file = SITE / f"assets/screens/{page}.png"
    # Placeholders carry this mark in their first bytes. A real picture will not.
    screens[page] = {"placeholder": not file.exists() or b"bragPlaceholder" in file.read_bytes()[:400]}
clips = [p.name for p in sorted((SITE / "assets/clips").glob("*.mp4"))]

top = EXPECTED["all"]["overview"]
data = {
    "months": months, "views": views, "bug": bug, "rules": rules,
    "added": {"orders": len(added),
              "months": [f"{y}-{m:02d}" for y, m in sorted(set(zip(added.year, added.month)))]},
    "totals": {"sales": top["total_sales"], "orders": top["orders"], "margin": top["margin"],
               "average_order": top["average_order_value"],
               "days_to_cash": EXPECTED["all"]["order_to_cash"]["stages"]["order_to_last_payment"]["average_days"]},
    "target_share": top["sales_over_target"],
    "measures": measures, "measure_count": len(found),
    "tables": tables, "links": links, "screens": screens, "clips": clips,
}
(SITE / "data.js").write_text(
    "// Made by site/build_data.py. Do not edit by hand.\nwindow.DATA = " + json.dumps(data, indent=1) + ";\n")
print({k: f"{v['growth']:+.1%}" for k, v in views.items()}, "bug", f"{bug['wrong_growth']:+.1%}", "missed", bug["missed_days"])
print(f"{len(links)} links, {len(tables)} tables, {len(found)} measures, {rules['passed']} rules passed")
print("Placeholder pictures:", [p for p in PAGES if screens[p]["placeholder"]] or "none", "| clips:", clips or "none")
