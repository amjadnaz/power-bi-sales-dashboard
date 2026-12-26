"""Expected dashboard values, calculated from the source workbook only.

Independent of the Power BI model: no DAX or model file is read.
Run from the repo root:
  uv run --with pandas --with openpyxl python3 -I scripts/expected_values.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
S = pd.read_excel(ROOT / "data/extended/dataset.xlsx", sheet_name=None)
OUT = ROOT / "docs/expected_values.json"
STAGES = {
    "order_to_first_shipment": ("OrderDay", "FirstShip"),
    "first_shipment_to_last_delivery": ("FirstShip", "LastDelivery"),
    "last_delivery_to_invoice": ("LastDelivery", "InvoiceDay"),
    "invoice_to_last_payment": ("InvoiceDay", "LastPayment"),
    "order_to_last_payment": ("OrderDay", "LastPayment"),
}


def div(a, b):
    return float(a) / float(b) if b else None


def day(s):
    return pd.to_datetime(s).dt.normalize()


def clean(x):
    """JSON-safe, rounded only to remove floating-point noise."""
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if x is None or pd.isna(x):
        return None
    if isinstance(x, pd.Timestamp):
        return x.strftime("%Y-%m-%d")
    if hasattr(x, "item"):
        x = x.item()
    return round(x, 6) if isinstance(x, float) else x


# ---------- tables ----------
orders = pd.concat([S["ORDERS_2025"], S["ORDERS_2026"]], ignore_index=True)
orders["OrderDay"] = day(orders.OrderDate)
orders["Year"] = orders.OrderDay.dt.year
orders["Month"] = orders.OrderDay.dt.strftime("%Y-%m")

ship = S["shipments"].assign(ShipDate=lambda d: day(d.ShipDate), DeliveryDate=lambda d: day(d.DeliveryDate))
inv = S["INVOICES"].assign(InvoiceDay=lambda d: day(d.InvoiceDate))
pay = S["payments"].assign(PayDay=lambda d: day(d.PayDate))
orders = (
    orders.merge(ship.groupby("OrderID").agg(FirstShip=("ShipDate", "min"), LastDelivery=("DeliveryDate", "max"),
                                             Shipments=("ShipmentID", "count"), Deliveries=("DeliveryDate", "count")),
                 on="OrderID", how="left")
    .merge(inv[["OrderID", "InvoiceID", "InvoiceDay", "Amount"]].rename(columns={"Amount": "Invoiced"}),
           on="OrderID", how="left", validate="1:1")
    .merge(pay.groupby("InvoiceID").agg(LastPayment=("PayDay", "max"), Paid=("Amount", "sum")),
           on="InvoiceID", how="left")
)

cat = S["subcategories"].CategorySubcategory.str.split("|", expand=True)
cat = dict(zip(cat[1].str.lower(), cat[0].str.title()))
# Two product names have a second, almost empty row: same subcategory, so one row per name is safe.
prod = S["products"].drop_duplicates("ProductName")
assert S["products"].groupby("ProductName").SubcategoryName.nunique().max() == 1
to_cat = {n: cat.get(str(s).lower()) for n, s in zip(prod.ProductName, prod.SubcategoryName)}

lines = S["order_line_items"].merge(
    orders[["OrderID", "Year", "Month", "CustomerName", "RegionName", "OrderChannel"]],
    on="OrderID", how="left", validate="m:1")
lines["Category"] = lines.ProductName.map(to_cat).fillna("(Blank)")
lines["Profit"] = lines.LineTotal - lines.Quantity * lines.UnitCost
lines["Discount"] = lines.Quantity * lines.UnitPrice * lines.DiscountPct
master = S["CUST_MASTER"].drop_duplicates("CustomerName")
targets = S["sales_targets"].set_index("Period").TargetRevenue
LAST_EVENT = max(ship.DeliveryDate.max(), pay.PayDay.max())
LAST_ORDER = orders.OrderDay.max()


def top_share(l, n=5):
    by = l.groupby("CustomerName").LineTotal.sum().sort_values(ascending=False)
    return div(by.head(n).sum(), by.sum())


def by_group(l, col):
    g = l.groupby(col).agg(sales=("LineTotal", "sum"), profit=("Profit", "sum")).sort_values("sales", ascending=False)
    return [{"name": k, "sales": r.sales, "profit": r.profit, "margin": div(r.profit, r.sales),
             "share_of_sales": div(r.sales, g.sales.sum())} for k, r in g.iterrows()]


def overview(l, o, years):
    s = l.groupby("Month").LineTotal.sum()
    months, run, run_t = [], {}, {}
    for m, t in targets.items():
        if int(m[:4]) not in years:
            continue
        v = float(s.get(m, 0))
        run[m[:4]] = run.get(m[:4], 0) + v
        run_t[m[:4]] = run_t.get(m[:4], 0) + t
        months.append({"month": m, "sales": v, "target": t, "sales_over_target": div(v, t), "variance": v - t,
                       "over_target": v > t, "running_sales_in_year": run[m[:4]],
                       "running_target_in_year": run_t[m[:4]]})
    sales, target = l.LineTotal.sum(), sum(m["target"] for m in months)
    over = [m["month"] for m in months if m["over_target"]]
    return {"total_sales": sales, "target": target, "sales_over_target": div(sales, target),
            "variance_to_target": sales - target,
            "profit": l.Profit.sum(), "margin": div(l.Profit.sum(), sales),
            "margin_if_discount_were_deducted": div(l.Profit.sum() - l.Discount.sum(), sales - l.Discount.sum()),
            "orders": len(o), "average_order_value": div(sales, len(o)),
            "months_over_target_count": len(over), "months_over_target": over,
            "by_month": months, "by_category": by_group(l, "Category")}


def customers(l, o):
    bought = set(o.CustomerName)
    listed = set(master.CustomerName)
    never = sorted(listed - set(orders.CustomerName))
    absent = sorted(listed - bought)
    by_cust = by_group(l, "CustomerName")
    products = by_group(l, "ProductName")
    for p in products:
        p["category"] = to_cat.get(p["name"])
    low = min(products[:10], key=lambda p: p["margin"])
    d = l[l.DiscountPct > 0]
    return {"customers_who_bought": len(bought), "customers_on_master_including_test": len(listed),
            "no_orders_in_period_including_test": len(absent),
            "no_orders_in_period_excluding_test": len([c for c in absent if c != "TEST ACCOUNT"]),
            "no_orders_ever_including_test": len(never),
            "no_orders_ever_excluding_test": len([c for c in never if c != "TEST ACCOUNT"]),
            "no_orders_in_period_names": absent,
            "top5_share": top_share(l), "top5_sales": sum(c["sales"] for c in by_cust[:5]),
            "top10_customers": by_cust[:10],
            "by_region": by_group(l, "RegionName"), "by_channel": by_group(l, "OrderChannel"),
            "by_product": products,
            "lowest_margin_among_top10_products": low,
            "discount_value": d.Discount.sum(), "lines_with_discount": len(d), "lines": len(l),
            "sales_on_discounted_lines": d.LineTotal.sum()}


def state(r):
    if pd.isna(r.FirstShip):
        return "not shipped"
    if pd.isna(r.LastDelivery):
        return "shipped, no delivery date"
    if pd.isna(r.InvoiceDay):
        return "delivered, no invoice"
    if pd.isna(r.LastPayment):
        return "invoiced, no payment"
    return "complete"


orders["State"] = orders.apply(state, axis=1)


def durations(o):
    out = {}
    for name, (a, b) in STAGES.items():
        x = (o[b] - o[a]).dt.days.dropna()
        out[name] = {"average_days": x.mean() if len(x) else None, "orders": len(x)}
    return out


def order_to_cash(o):
    paid = o[o.LastPayment.notna()]
    unpaid = o[o.State == "invoiced, no payment"]
    n = o.State.value_counts()
    stuck = o[o.State != "complete"].sort_values(["OrderDay", "OrderID"])
    over = o[(o.Paid - o.Invoiced) > 0.005]
    months = [{"order_month": m, **durations(g)["order_to_last_payment"], "orders_placed": len(g)}
              for m, g in o.groupby("Month")]
    return {"stages": durations(o), "stages_fully_paid_orders_only": durations(paid),
            "order_to_last_payment_by_order_month": months,
            "orders_not_shipped": int(n.get("not shipped", 0)),
            "orders_shipped_no_delivery_date": int(n.get("shipped, no delivery date", 0)),
            "orders_delivered_no_invoice": int(n.get("delivered, no invoice", 0)),
            "orders_invoiced_no_payment": int(n.get("invoiced, no payment", 0)),
            "orders_complete": int(n.get("complete", 0)),
            "orders_partly_delivered": int(((o.Deliveries > 0) & (o.Deliveries < o.Shipments)).sum()),
            "orders_part_paid": int(((o.Invoiced - o.Paid) > 0.005).sum()),
            "unpaid_invoiced_value": unpaid.Invoiced.sum(),
            "sales_of_all_stuck_orders": stuck.OrderTotal.sum(),
            "orders_overpaid": int(len(over)), "overpaid_value": (over.Paid - over.Invoiced).sum(),
            "stuck_orders_count": len(stuck),
            "stuck_orders": [{"order": r.OrderID, "customer": r.CustomerName, "status": r.Status, "state": r.State,
                              "order_date": r.OrderDay, "value": r.OrderTotal,
                              "days_to_latest_delivery_or_payment": (LAST_EVENT - r.OrderDay).days,
                              "days_to_latest_order": (LAST_ORDER - r.OrderDay).days}
                             for r in stuck.itertuples()]}


def campaigns(years):
    c = S["CAMPAIGN_LOG"].assign(Date=lambda d: pd.to_datetime(d.Date))
    c = c[c.Date.dt.year.isin(years)]

    def stats(g, budget):
        sp, cl, im = g.Spend.sum(), g.Clicks.sum(), g.Impressions.sum()
        return {"spend": sp, "budget": budget, "budget_used": div(sp, budget), "clicks": cl, "impressions": im,
                "cost_per_click": div(sp, cl), "click_rate": div(cl, im), "over_budget": bool(sp > budget)}

    budgets = c.groupby("CampaignName").Budget.first()
    per = [{"campaign": k, "channel": g.Channel.iloc[0], "start": g.StartDate.iloc[0], **stats(g, budgets[k])}
           for k, g in c.groupby("CampaignName", sort=False)]
    return {"overall": stats(c, budgets.sum()), "per_campaign": per,
            "spend_by_month": c.groupby(c.Date.dt.strftime("%Y-%m")).Spend.sum().to_dict(),
            "campaigns_over_own_budget": [p["campaign"] for p in per if p["over_budget"]]}


def filter_test(mask_all, mask_year=None):
    l = lines[mask_all if mask_year is None else mask_all & mask_year]
    everyone = set(lines.groupby("CustomerName").LineTotal.sum().nlargest(5).index)
    return {"sales": l.LineTotal.sum(), "orders": l.OrderID.nunique(), "active_customers": l.CustomerName.nunique(),
            "top5_share": top_share(l),
            "share_of_the_overall_all_data_top5": div(l[l.CustomerName.isin(everyone)].LineTotal.sum(), l.LineTotal.sum()),
            "profit": l.Profit.sum(), "margin": div(l.Profit.sum(), l.LineTotal.sum()),
            "average_order_value": div(l.LineTotal.sum(), l.OrderID.nunique())}


def source_checks():
    cities = S["cities"].set_index("CityName").RegionName
    addr = S["Address"].set_index("AddressID").CityName
    m = orders.merge(master[["CustomerName", "AddressID"]], on="CustomerName", how="left")
    li = lines
    sums = li.groupby("OrderID").LineTotal.sum()
    return {
        "orders_where_region_differs_from_customer_address": int((m.AddressID.map(addr).map(cities) != m.RegionName).sum()),
        "orders_where_city_differs_from_customer_address": int((m.AddressID.map(addr) != m.CustomerCity).sum()),
        "orders_where_region_differs_from_ship_to_city": int((orders.ShipToCity.map(cities) != orders.RegionName).sum()),
        "lines_where_line_total_is_not_quantity_x_price": int(((li.Quantity * li.UnitPrice - li.LineTotal).abs() > 0.011).sum()),
        "orders_where_order_total_differs_from_lines": int(((orders.set_index("OrderID").OrderTotal - sums).abs() > 0.011).sum()),
        "invoices_where_amount_differs_from_order": int(((orders.Invoiced - orders.OrderTotal).abs() > 0.011).sum()),
        "duplicate_order_ids": int(orders.OrderID.duplicated().sum()),
        "duplicate_customer_names_on_master": int(S["CUST_MASTER"].CustomerName.duplicated().sum()),
        "latest_order_date": LAST_ORDER, "latest_delivery_date": ship.DeliveryDate.max(),
        "latest_payment_date": pay.PayDay.max(), "days_stuck_measured_to": LAST_EVENT,
        "products_not_in_product_list": sorted(li[li.Category == "(Blank)"].ProductName.unique()),
        "listed_products_never_sold": sorted(set(prod.ProductName) - set(li.ProductName)),
    }


result = {"source_checks": source_checks()}
for key, years in {"all": [2025, 2026], "2025": [2025], "2026": [2026]}.items():
    l, o = lines[lines.Year.isin(years)], orders[orders.Year.isin(years)]
    result[key] = {"overview": overview(l, o, years), "customers": customers(l, o),
                   "order_to_cash": order_to_cash(o), "campaigns": campaigns(years)}

a, b = result["2025"]["overview"], result["2026"]["overview"]
result["growth_2026_vs_2025"] = {k: div(b[k], a[k]) - 1 for k in
                                 ("total_sales", "orders", "average_order_value", "profit", "target")}
y25, y26 = lines.Year == 2025, lines.Year == 2026
summit = lines.CustomerName == "Summit Commerce"
result["filter_tests"] = {
    "region_europe_2026": filter_test(lines.RegionName == "Europe", y26),
    "category_electronics_2025": filter_test(lines.Category == "Electronics", y25),
    "channel_10_2026": filter_test(lines.OrderChannel == 10, y26),
    "customer_summit_commerce_all": filter_test(summit),
    "customer_summit_commerce_2025": filter_test(summit, y25),
    "customer_summit_commerce_2026": filter_test(summit, y26),
}

# ---------- tie-outs: every breakdown must add back to its total ----------
for key in ("all", "2025", "2026"):
    r = result[key]
    total = r["overview"]["total_sales"]
    parts = [r["overview"]["by_month"], r["overview"]["by_category"], r["customers"]["by_region"],
             r["customers"]["by_channel"], r["customers"]["by_product"]]
    assert all(abs(sum(x["sales"] for x in p) - total) < 0.01 for p in parts), key
    c = r["order_to_cash"]
    assert c["stuck_orders_count"] + c["orders_complete"] == r["overview"]["orders"]
assert abs(result["2025"]["overview"]["total_sales"] + result["2026"]["overview"]["total_sales"]
           - S["order_line_items"].LineTotal.sum()) < 0.01

OUT.write_text(json.dumps(clean(result), indent=2) + "\n")
print(f"wrote {OUT}")
