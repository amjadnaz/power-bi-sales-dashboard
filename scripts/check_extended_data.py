"""Check data/extended/dataset.xlsx against the rules it was built to follow.

Prints PASS or FAIL for each rule and exits with code 1 if any rule fails.
It does not import the generator, so a mistake there is not repeated here.

    uv run --with pandas --with openpyxl python3 -I scripts/check_extended_data.py
"""
import sys
from pathlib import Path

import openpyxl
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
ORIGINAL = REPO / "data/original/dataset.xlsx"
EXTENDED = REPO / "data/extended/dataset.xlsx"
LOG = REPO / "data/extended/added_rows.csv"
NEW_MONTHS = ["2025-01", "2025-08", "2026-11", "2026-12"]
CUTOFF = "2026-12-31"
KEYS = {"ORDERS_2025": "OrderID", "ORDERS_2026": "OrderID", "dim_order": "OrderID",
        "order_line_items": "LineID", "shipments": "ShipmentID", "Sheet1": "ShipmentID",
        "INVOICES": "InvoiceID", "invoice_lines": "InvoiceLineID",
        "payments": "PaymentID", "sales_targets": "Period"}

failures = 0


def check(rule, ok, detail=""):
    global failures
    ok = bool(ok)
    failures += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {rule}" + (f"  [{detail}]" if detail != "" else ""))


def load(path):
    """Read raw cells, so types and blanks are compared exactly."""
    wb = openpyxl.load_workbook(path)
    return {ws.title: [tuple(r) for r in ws.iter_rows(values_only=True)] for ws in wb}


def frames(raw):
    return {k: pd.DataFrame(v[1:], columns=v[0]) for k, v in raw.items()}


def typed(row):
    return tuple((type(v).__name__, v) for v in row)


raw_old, raw_new = load(ORIGINAL), load(EXTENDED)
old, new = frames(raw_old), frames(raw_new)

print("--- Structure and original rows ---")
check("Same sheets in the same order", list(raw_old) == list(raw_new), len(raw_new))
check("Same column names in every sheet",
      all(raw_old[s][0] == raw_new[s][0] for s in raw_old))
added, lost = {}, []
for sheet in raw_old:
    # Walk both sheets together: each original row must appear, in order, unchanged.
    remaining = [typed(r) for r in raw_old[sheet][1:]]
    extra = []
    for row in raw_new[sheet][1:]:
        if remaining and typed(row) == remaining[0]:
            remaining.pop(0)
        else:
            extra.append(row)
    if remaining:
        lost.append(sheet)
    added[sheet] = pd.DataFrame(extra, columns=raw_new[sheet][0])
check("Every original row is still there, in order, same values and types", not lost, lost or "")
check("Only the expected sheets gained rows",
      {s for s, d in added.items() if len(d)} <= set(KEYS))


def kinds(rows, i):
    """Value types in column i. Whole amounts are stored as int, others as float."""
    return {"number" if type(r[i]) in (int, float) else type(r[i]).__name__ for r in rows}


# Raw cells, not data frames: pandas changes blanks and whole numbers as it loads.
check("Each column holds only the value types it held in the original",
      all(kinds(raw_new[s][1:], i) == kinds(raw_old[s][1:], i)
          for s in raw_old for i in range(len(raw_old[s][0]))))
log = pd.read_csv(LOG)
logged = sorted(zip(log.sheet, log.key))
actual = sorted((s, k) for s, c in KEYS.items() for k in added[s][c])
check("added_rows.csv lists exactly the added rows", logged == actual, len(actual))
check("Every logged row belongs to one of the four missing months",
      set(log.order_month) == set(NEW_MONTHS))


def all_orders(f):
    d = pd.concat([f["ORDERS_2025"].assign(sheet_year="2025"),
                   f["ORDERS_2026"].assign(sheet_year="2026")], ignore_index=True)
    return d.assign(month=d.OrderDate.str[:7])


o_old, o = all_orders(old), all_orders(new)
a = o[~o.OrderID.isin(o_old.OrderID)]           # the added orders only
lines, a_lines = new["order_line_items"], added["order_line_items"]
is_new = {s: new[s][c].isin(added[s][c]) for s, c in KEYS.items()}

print("--- Months and dates ---")
months = [f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)]
check("All 24 months have orders, and no other month does", sorted(set(o.month)) == months)
check("New orders fall only in the four missing months", set(a.month) == set(NEW_MONTHS))
check("Each order is in the sheet for its year", (o.month.str[:4] == o.sheet_year).all())
check("Orders per new month were seen in that year's original months",
      all(n in set(o_old[o_old.sheet_year == m[:4]].groupby("month").size())
          for m, n in a.groupby("month").size().items()),
      a.groupby("month").size().to_dict())
check("OrderDate is 'YYYY-MM-DD HH:MM:SS' text between 07:00 and 19:59",
      a.OrderDate.str.fullmatch(r"\d{4}-\d\d-\d\d (0[7-9]|1\d):[0-5]\d:[0-5]\d").all())
events = pd.concat([o.OrderDate.str[:10], new["shipments"].ShipDate,
                    new["shipments"].DeliveryDate, new["INVOICES"].InvoiceDate,
                    new["payments"].PayDate]).dropna()
check(f"No event before 2025-01-01 or after {CUTOFF}",
      events.min() >= "2025-01-01" and events.max() <= CUTOFF, events.max())

print("--- IDs ---")
for s, c in KEYS.items():
    if c == "Period" or s == "ORDERS_2026":
        continue
    keys = o.OrderID if s == "ORDERS_2025" else new[s][c]
    n = sorted(int("".join(ch for ch in k if ch.isdigit())) for k in keys)
    check(f"{'ORDERS' if s == 'ORDERS_2025' else s}.{c}: unique, five digits, no gaps",
          n == list(range(1, len(n) + 1)) and keys.str.fullmatch(r"[A-Z]+\d{5}").all())
check("dim_order lists exactly the orders", set(new["dim_order"].OrderID) == set(o.OrderID))
a25 = added["ORDERS_2025"]
check("LegacyRef and SourceFile follow the 2025 format",
      (a25.LegacyRef == "LR-" + a25.OrderID).all()
      and (a25.SourceFile == "orders_export_2025.csv").all())

print("--- Order contents ---")
prices = new["products"].dropna(subset=["UnitPrice"]).set_index("ProductName").UnitPrice
check("Quantity x UnitPrice = LineTotal (discount ignored, as in the original)",
      ((lines.Quantity * lines.UnitPrice - lines.LineTotal).abs() < 0.006).all())
check("Quantity is within the original range",
      a_lines.Quantity.between(*old["order_line_items"].Quantity.agg(["min", "max"])).all())
check("New lines use the list price", (a_lines.UnitPrice == a_lines.ProductName.map(prices)).all())
# Both cycles are checked against the original as well as the new rows.
pos = lines.LineID.str[1:].astype(int) - 1
cost = lines.UnitPrice * pos.mod(5).map(dict(enumerate([.55, .59, .63, .67, .71])))
check("UnitCost follows the 55/59/63/67/71% cycle", ((cost - lines.UnitCost).abs() < 0.011).all())
check("DiscountPct follows the 0/0/5/10/0/15% cycle",
      (lines.DiscountPct == pos.mod(6).map(dict(enumerate([0, 0, .05, .1, 0, .15])))).all())
size = a_lines.groupby("OrderID").size()
check("Every new order has 1 to 6 lines, no product repeated",
      set(size.index) == set(a.OrderID) and size.between(1, 6).all()
      and not a_lines.duplicated(["OrderID", "ProductName"]).any())
totals = lines.groupby("OrderID").LineTotal.sum()
check("OrderTotal = sum of its lines",
      ((o.OrderTotal - o.OrderID.map(totals)).abs() < 0.006).all())
check("OrderChannel follows the 10/20/30/40 cycle",
      (o.OrderChannel == (o.OrderID.str[3:].astype(int) - 1) % 4 * 10 + 10).all())
check("Notes and priority use existing values; gift message is empty",
      set(a.OrderNotes.dropna()) <= set(o_old.OrderNotes.dropna())
      and set(a.Priority) <= set(o_old.Priority) and a.GiftMessage.isna().all())

print("--- Customers and cities ---")
cust = (new["CUST_MASTER"].merge(new["Address"], on="AddressID", how="left")
        .merge(new["cities"], on="CityName", how="left").set_index("CustomerName"))
check("CustomerCity and RegionName match the customer's address",
      (o.CustomerCity == o.CustomerName.map(cust.CityName)).all()
      and (o.RegionName == o.CustomerName.map(cust.RegionName)).all())
real = set(cust.index[cust.CustomerID != 9999])
never = real - set(o.CustomerName)
check("At least 8 real customers never ordered", len(never) >= 8, len(never))

print("--- Shipments, invoices, payments, status ---")
ships, inv, pay = new["shipments"], new["INVOICES"], new["payments"]
check("Sheet1 is an exact copy of shipments", raw_new["Sheet1"] == raw_new["shipments"])
orders = o.set_index("OrderID")
parcels = ships.groupby("OrderID").agg(n=("ShipDate", "size"), arrived=("DeliveryDate", "count"))
p = orders.join(parcels).fillna({"n": 0, "arrived": 0})
expected = pd.Series("Shipped", index=p.index)
expected[p.n == 0] = "Processing"
expected[(p.n > 0) & (p.arrived == p.n)] = "Delivered"
check("Status agrees with shipment rows for every order", (expected == p.Status).all(),
      a.Status.value_counts().to_dict())
invoiced = orders.index.isin(inv.OrderID)
check("Only delivered orders are invoiced, once each",
      (orders.Status[invoiced] == "Delivered").all() and inv.OrderID.is_unique)
last_delivery = ships.groupby("OrderID").DeliveryDate.max()
waiting = orders[(orders.Status == "Delivered") & ~invoiced]
check("A delivered order without an invoice was delivered 4 days or less before the cut-off",
      all("2026-12-27" <= str(last_delivery.get(k)) <= CUTOFF for k in waiting.index), f"{len(waiting)} such orders")


def days(later, earlier):
    return (pd.to_datetime(later) - pd.to_datetime(earlier)).dt.days


sh = ships.assign(second=ships.duplicated("OrderID"))
sh = sh.assign(lag=days(sh.ShipDate, sh.OrderID.map(orders.OrderDate.str[:10])) - sh.second,
               travel=days(sh.DeliveryDate, sh.ShipDate))
check("Order to ship 1-5 days, ship to delivery 1-10 days",
      sh.lag.between(1, 5).all() and sh.travel.dropna().between(1, 10).all())
first_delivery = ships.groupby("OrderID").DeliveryDate.min()
check("Delivery to invoice 1-4 days",
      days(inv.InvoiceDate, inv.OrderID.map(first_delivery)).between(1, 4).all())
a_inv, a_pay = added["INVOICES"], added["payments"]
by_inv = inv.set_index("InvoiceID")
check("Invoice to payment 5-35 days (new rows)",
      days(a_pay.PayDate, a_pay.InvoiceID.map(by_inv.InvoiceDate)).between(5, 35).all())
check("Invoice amount and customer match the order",
      (inv.Amount == inv.OrderID.map(orders.OrderTotal)).all()
      and (inv.CustomerName == inv.OrderID.map(orders.CustomerName)).all())
billed = new["invoice_lines"].assign(OrderID=lambda d: d.InvoiceID.map(by_inv.OrderID))
due = lines[lines.OrderID.isin(inv.OrderID)]
check("invoice_lines repeats the order lines of every invoiced order",
      list(zip(billed.OrderID, billed.ProductName, billed.Amount))
      == list(zip(due.OrderID, due.ProductName, due.LineTotal)))
check("New invoices are paid at most once, in full, by the right customer (no overpayment)",
      a_pay.InvoiceID.is_unique and a_pay.InvoiceID.isin(a_inv.InvoiceID).all()
      and (a_pay.Amount == a_pay.InvoiceID.map(by_inv.Amount)).all()
      and (a_pay.CustomerName == a_pay.InvoiceID.map(by_inv.CustomerName)).all())

print("--- Targets ---")
monthly = o.groupby("month").OrderTotal.sum()
t = new["sales_targets"].set_index("Period").TargetRevenue
check("One target per month, in month order", list(t.index) == months)
check("Target = sales x 1.05 to the nearest 1,000 (all 24 months)",
      ((t - monthly * 1.05).abs() <= 500.01).all() and (t % 1000 == 0).all())

print("--- Model joins (the same joins as the Power Query) ---")


def model(f):
    """Rebuild fact_sales and return it with the unmatched values of each join."""
    orders = all_orders(f)
    products = f["products"]
    products = products[~products.ProductCode.isin(["ELE-901", "HOM-902", "ZZZ-000"])]
    customers = f["CUST_MASTER"][f["CUST_MASTER"].CustomerID != 9999]
    # IsPrimary is stored as text; Power Query turns it into true/false.
    contacts = f["customer_contacts"]
    contacts = contacts[contacts.IsPrimary.astype(str).str.lower() == "true"]
    customers = customers.merge(contacts, on="CustomerID", how="left")
    flags = orders[["OrderChannel", "Status", "Priority"]].drop_duplicates()
    flags = flags.assign(flag_key=range(1, len(flags) + 1))
    geo = f["cities"].drop_duplicates()
    sales = (f["order_line_items"]
             .merge(orders.drop(columns="RegionName"), on="OrderID", how="left")
             .merge(products[["ProductName", "ProductCode"]], on="ProductName", how="left")
             .merge(customers[["CustomerName", "CustomerID"]], on="CustomerName", how="left")
             .merge(flags, on=["OrderChannel", "Status", "Priority"], how="left")
             .merge(geo.add_prefix("ship_"), left_on="ShipToCity", right_on="ship_CityName", how="left")
             .merge(geo.add_prefix("bill_"), left_on="BillToCity", right_on="bill_CityName", how="left"))
    unmatched = {
        "order": set(sales.LineID[sales.OrderDate.isna()]),
        "product": set(sales.ProductName[sales.ProductCode.isna()]),
        "customer": set(sales.CustomerName[sales.CustomerID.isna()]),
        "flag": set(sales.OrderID[sales.flag_key.isna()]),
        "city": set(sales.OrderID[sales.ship_CityName.isna() | sales.bill_CityName.isna()])}
    process = (orders[["OrderID"]].merge(f["shipments"], on="OrderID", how="left")
               .merge(f["INVOICES"][["OrderID", "InvoiceID"]], on="OrderID", how="left")
               .merge(f["payments"][["InvoiceID", "PaymentID"]], on="InvoiceID", how="left"))
    return sales, unmatched, flags, process


_, gaps_old, flags_old, _ = model(old)
sales, gaps, flags, process = model(new)
check("fact_sales keeps one row per order line", len(sales) == len(lines), len(sales))
for name in gaps:
    check(f"No new unmatched {name}", gaps[name] == gaps_old[name],
          f"already in original: {sorted(gaps_old[name])}" if gaps_old[name] else "")
check("Sales in the model = sum of order totals",
      abs(sales.LineTotal.sum() - o.OrderTotal.sum()) < 0.01)

print("\nRows added:", {s: len(d) for s, d in added.items() if len(d)})
combos = set(flags.drop(columns="flag_key").itertuples(index=False, name=None))
print("New channel/status/priority combinations:",
      sorted(combos - set(flags_old.drop(columns="flag_key").itertuples(index=False, name=None))))
print("fact_order_process rows:", len(process), "for", len(o), "orders")
table = pd.DataFrame({y: monthly[monthly.index.str[:4] == y].rename(lambda m: m[5:])
                      for y in ("2025", "2026")})
print("\nSales by month\n" + table.to_string(float_format="{:,.2f}".format))
y25, y26 = table.sum()
print(f"\n2025 {y25:,.2f}   2026 {y26:,.2f}   growth {y26 / y25 - 1:+.1%}")
b25, b26 = o_old.groupby("sheet_year").OrderTotal.sum()
print(f"Original: 2025 {b25:,.2f}   2026 {b26:,.2f}   growth {b26 / b25 - 1:+.1%}")
print(f"\n{failures} rule(s) failed" if failures else "\nAll rules passed")
sys.exit(1 if failures else 0)
