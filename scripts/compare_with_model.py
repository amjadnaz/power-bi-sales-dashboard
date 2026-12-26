"""Compare the results read from the Power BI model with the expected values.

docs/expected_values.json  worked out from the workbook, without reading the model
docs/model_results.json    copied from DAX query view after the last refresh

Run from the repo root: python3 -I scripts/compare_with_model.py
"""
import json
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
want = json.loads((DOCS / "expected_values.json").read_text())
got = json.loads((DOCS / "model_results.json").read_text())
checks, bad = 0, []


def check(name, expected, actual):
    global checks
    checks += 1
    if isinstance(expected, str):
        ok = expected == actual
    else:
        # A blank in Power BI means nothing to add up.
        actual = float(actual or 0)
        ok = abs((expected or 0) - actual) < (0.006 if abs(actual) > 100 else 0.000006)
    if not ok:
        bad.append(f"{name}: expected {expected}, model has {actual}")


def rows(name):
    return {r.split("|")[0]: r.split("|")[1:] for r in got[name].split(" ## ")}


def month(key):
    return key.replace("-", "")


# Headline measures for all data and each year.
for scope in ("all", "2025", "2026"):
    w, g = want[scope], got["scopes"][scope]
    o, c, p, a = w["overview"], w["customers"], w["order_to_cash"], w["campaigns"]["overall"]
    st = {k: v["average_days"] for k, v in p["stages"].items()}
    pairs = {
        "total_sales": o["total_sales"], "total_target": o["target"], "target_pct": o["sales_over_target"],
        "target_gap": o["variance_to_target"], "total_profit": o["profit"], "margin_pct": o["margin"],
        "total_orders": o["orders"], "avg_order_value": o["average_order_value"],
        "active_customers": c["customers_who_bought"], "inactive_customers": c["no_orders_in_period_excluding_test"],
        "top5_share": c["top5_share"], "discount_amount": c["discount_value"],
        "orders_not_shipped": p["orders_not_shipped"], "orders_not_delivered": p["orders_shipped_no_delivery_date"],
        "orders_not_paid": p["orders_invoiced_no_payment"], "unpaid_value": p["unpaid_invoiced_value"],
        "days_to_ship": st["order_to_first_shipment"], "days_to_deliver": st["first_shipment_to_last_delivery"],
        "days_to_invoice": st["last_delivery_to_invoice"], "days_to_pay": st["invoice_to_last_payment"],
        "days_order_to_cash": st["order_to_last_payment"],
        "campaign_spend": a["spend"], "campaign_budget": a["budget"],
        "cost_per_click": a["cost_per_click"], "click_rate": a["click_rate"],
        "lfl_growth_pct": want["growth_2026_vs_2025"]["total_sales"],
        "lfl_orders_growth": want["growth_2026_vs_2025"]["orders"],
        "lfl_order_value_growth": want["growth_2026_vs_2025"]["average_order_value"],
    }
    for k, v in pairs.items():
        check(f"{scope} {k}", v, g[k])

# The same measures with filters on.
for scope, w in want["filter_tests"].items():
    g = got["scopes"][scope]
    pairs = {"total_sales": "sales", "total_orders": "orders", "active_customers": "active_customers",
             "total_profit": "profit", "margin_pct": "margin", "avg_order_value": "average_order_value",
             "top5_share": "top5_share"}
    if scope.startswith("customer_"):
        # top5_share ignores a filter on one customer by design, so 100% is not the right answer here.
        del pairs["top5_share"]
    for k, v in pairs.items():
        check(f"{scope} {k}", w[v], g[k])

# Breakdowns.
g = rows("by_month")
for y in ("2025", "2026"):
    for m in want[y]["overview"]["by_month"]:
        for v, x in zip((m["sales"], m["target"], m["running_sales_in_year"]), g[month(m["month"])]):
            check(f"month {m['month']}", v, x)
cust, camp = want["all"]["customers"], want["all"]["campaigns"]
for name, items in (("by_category", want["all"]["overview"]["by_category"]), ("by_region", cust["by_region"]),
                    ("by_channel", cust["by_channel"]), ("top_products", cust["by_product"][:10])):
    g = rows(name)
    for i in items:
        key = str(i["name"])
        if key == "(Blank)":
            continue
        if key not in g:
            bad.append(f"{name}: {key} is missing")
            continue
        for v, x in zip((i["sales"], i["profit"], i["margin"]), g[key]):
            check(f"{name} {key}", v, x)
g = rows("top_customers")
for n, i in enumerate(cust["top10_customers"], 1):
    for v, x in zip((i["sales"], i["profit"], n), g[i["name"]]):
        check(f"customer {i['name']}", v, x)
g = rows("by_campaign")
for i in camp["per_campaign"]:
    for v, x in zip((i["spend"], i["budget"], i["cost_per_click"], i["click_rate"]), g[i["campaign"]]):
        check(f"campaign {i['campaign']}", v, x)
g = rows("spend_by_month")
for m in g:
    check(f"spend {m}", camp["overall"] and camp["spend_by_month"].get(f"{m[:4]}-{m[4:]}", 0), g[m][0])
g = rows("stuck_orders")
stage = {"not shipped": "Not shipped", "shipped, no delivery date": "Not delivered", "invoiced, no payment": "Not paid"}
stuck = want["all"]["order_to_cash"]["stuck_orders"]
check("number of stuck orders", len(stuck), len(g))
for i in stuck:
    for v, x in zip((stage[i["state"]], i["value"], i["days_to_latest_delivery_or_payment"]), g[i["order"]]):
        check(f"stuck {i['order']}", v, x)

print(f"{checks} values compared, {len(bad)} different")
print("\n".join(bad))
sys.exit(bool(bad))
