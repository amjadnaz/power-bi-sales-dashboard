"""Fill the four months that have no orders, so 2025 and 2026 are both full years.

WHY: the original data has no orders in Jan 2025, Aug 2025, Nov 2026 or Dec 2026.
Comparing a 10-month year with a different 10-month year is not a fair comparison.

HOW: every random choice below is a draw from values seen in the original file
("resampling"). Nothing here aims for a growth figure: whatever results, results.

Run from the repo root:
    uv run --with pandas --with openpyxl python3 -I scripts/extend_data.py

Reads   data/original/dataset.xlsx   (never changed)
Writes  data/extended/dataset.xlsx   (original rows + new rows)
        data/extended/added_rows.csv (a list of every new row)
"""
import argparse
import calendar
import csv
import random
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

import openpyxl

REPO = Path(__file__).resolve().parents[1]

# A fixed seed makes the "random" draws identical on every run.
SEED = 42

# Nothing may happen after this day. The model's date table (CALENDARAUTO) grows
# to cover every date it finds, so one 2027 date would add a whole extra year.
CUTOFF = date(2026, 12, 31)

MISSING_MONTHS = [(2025, 1), (2025, 8), (2026, 11), (2026, 12)]

# At least this many real customers must still have no orders at the end, so
# "customers who never bought" stays a question the data can answer.
MIN_NEVER_ORDERED = 8

# In the original, these three columns simply repeat a short cycle, row by row.
# We carry on from where each cycle stopped.
CHANNEL_CYCLE = [10, 20, 30, 40]                    # by order number
COST_CYCLE = [0.55, 0.59, 0.63, 0.67, 0.71]         # by line number: cost / price
DISCOUNT_CYCLE = [0, 0, 0.05, 0.1, 0, 0.15]         # by line number

# The original targets are always sales x 1.05, rounded to the nearest 1,000.
TARGET_UPLIFT = 1.05


# ---------------------------------------------------------------- small helpers
def rows_of(ws):
    """Return a sheet as a list of dictionaries: {column name: value}."""
    header, *body = ws.iter_rows(values_only=True)
    return [dict(zip(header, row)) for row in body]


def day(text):
    """Dates are stored as text such as '2025-04-12' or '2025-04-12 18:41:21'."""
    return date.fromisoformat(text[:10])


def number(key):
    """'ORD00080' -> 80"""
    return int(key.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))


def id_maker(prefix, existing):
    """Return a function that hands out the next ID in a sequence."""
    last = max(number(k) for k in existing)

    def next_id():
        nonlocal last
        last += 1
        return f"{prefix}{last:05d}"
    return next_id


# ---------------------------------------------------------------- the generator
def build_new_rows(sheets, seed=SEED):
    """Return {sheet name: [(order month, row dictionary), ...]}."""
    rng = random.Random(seed)
    new = defaultdict(list)

    orders = {y: sheets[f"ORDERS_{y}"] for y in (2025, 2026)}
    all_orders = orders[2025] + orders[2026]
    lines = sheets["order_line_items"]

    # ---- Patterns measured from the original ----
    # Orders in each month that had any, e.g. 2025 -> [5, 4, 5, 5, 2, 4, 2, 4, 2, 7]
    orders_per_month = {
        y: [n for _, n in sorted(Counter(o["OrderDate"][:7] for o in rows).items())]
        for y, rows in orders.items()}
    lines_per_order = list(Counter(l["OrderID"] for l in lines).values())
    quantities = [l["Quantity"] for l in lines]
    statuses = [o["Status"] for o in all_orders]
    notes = {y: [o["OrderNotes"] for o in rows] for y, rows in orders.items()}

    # Priority goes with channel and status in the original (for example, orders
    # still "Processing" are always Express), so we look it up by that pair.
    priorities = defaultdict(list)
    for o in all_orders:
        priorities[o["OrderChannel"], o["Status"]].append(o["Priority"])

    # Products: drawing from the original lines keeps popular products popular.
    # Three old lines name products missing from the products sheet; skip them so
    # we do not create more unmatched rows.
    list_price = {p["ProductName"]: p["UnitPrice"] for p in sheets["products"]
                  if p["UnitPrice"]}
    products_sold = [l["ProductName"] for l in lines if l["ProductName"] in list_price]

    # Customers: city comes from their address, region from their city.
    # The 9999 TEST ACCOUNT row has no address and is not a real customer.
    city_of_address = {a["AddressID"]: a["CityName"] for a in sheets["Address"]}
    region_of_city = {c["CityName"]: c["RegionName"] for c in sheets["cities"]}
    customers = [c for c in sheets["CUST_MASTER"] if c["CustomerID"] != 9999]
    cities = list(region_of_city)
    same_city_rate = (sum(o["ShipToCity"] == o["BillToCity"] for o in all_orders)
                      / len(all_orders))
    never_ordered = ({c["CustomerName"] for c in customers}
                     - {o["CustomerName"] for o in all_orders})

    # Process lags, in days, from original orders that were delivered.
    order_day = {o["OrderID"]: day(o["OrderDate"]) for o in all_orders}
    shipments_by_order = defaultdict(list)
    for s in sheets["shipments"]:
        shipments_by_order[s["OrderID"]].append(s)
    delivered = {k: v for k, v in shipments_by_order.items() if v[0]["DeliveryDate"]}
    # (mode, order->ship, ship->delivery) kept together, as one real journey.
    journeys = [(v[0]["ShipMode"],
                 (day(v[0]["ShipDate"]) - order_day[k]).days,
                 (day(v[0]["DeliveryDate"]) - day(v[0]["ShipDate"])).days)
                for k, v in delivered.items()]
    split_flags = [len(v) > 1 for v in delivered.values()]

    invoices = sheets["INVOICES"]
    invoice_lags = [(day(i["InvoiceDate"])
                     - day(delivered[i["OrderID"]][0]["DeliveryDate"])).days
                    for i in invoices]
    # Keep only each invoice's FIRST payment. Five invoices in the original also
    # have a second payment of 50% on top of a full one (overpaid): not copied.
    first_payment = {}
    for p in sheets["payments"]:
        first_payment.setdefault(p["InvoiceID"], p)
    # None = never paid, at the rate seen in the original.
    payment_lags = [(day(first_payment[i["InvoiceID"]]["PayDate"])
                     - day(i["InvoiceDate"])).days
                    if i["InvoiceID"] in first_payment else None
                    for i in invoices]

    next_order = id_maker("ORD", [o["OrderID"] for o in all_orders])
    next_line = id_maker("L", [l["LineID"] for l in lines])
    next_shipment = id_maker("SHP", [s["ShipmentID"] for s in sheets["shipments"]])
    next_invoice = id_maker("INV", [i["InvoiceID"] for i in invoices])
    next_invoice_line = id_maker(
        "IL", [i["InvoiceLineID"] for i in sheets["invoice_lines"]])
    next_payment = id_maker("PAY", [p["PaymentID"] for p in sheets["payments"]])

    # ---- 1. How many orders, and when? ----
    # Volume is drawn first, and only from months of the same year.
    volumes = [rng.choice(orders_per_month[y]) for y, _ in MISSING_MONTHS]
    moments = []
    for (y, m), count in zip(MISSING_MONTHS, volumes):
        days_in_month = calendar.monthrange(y, m)[1]
        moments += sorted(
            datetime(y, m, rng.randint(1, days_in_month),
                     rng.randint(7, 19), rng.randint(0, 59), rng.randint(0, 59))
            for _ in range(count))      # original orders fall between 07:00 and 19:59

    # ---- 2. What is in each order? ----
    drafts = []
    for moment in moments:
        basket = []
        for _ in range(rng.choice(lines_per_order)):
            product = rng.choice(products_sold)
            while product in basket:    # one line per product within an order
                product = rng.choice(products_sold)
            basket.append(product)
        drafts.append({"id": next_order(), "moment": moment, "basket": basket,
                       "month": f"{moment:%Y-%m}", "total": 0})

    # The original lists the first line of every order, then all the extra lines
    # in shuffled order. LineIDs follow that listing, so we do the same.
    firsts = [(d, d["basket"][0]) for d in drafts]
    extras = [(d, p) for d in drafts for p in d["basket"][1:]]
    rng.shuffle(extras)
    for draft, product in firsts + extras:
        line_id = next_line()
        position = number(line_id) - 1
        quantity, price = rng.choice(quantities), list_price[product]
        # Kept from the original: LineTotal ignores DiscountPct.
        line_total = round(quantity * price, 2)
        draft["total"] = round(draft["total"] + line_total, 2)
        new["order_line_items"].append((draft["month"], {
            "LineID": line_id, "OrderID": draft["id"], "ProductName": product,
            "Quantity": quantity, "UnitPrice": price,
            "UnitCost": round(price * COST_CYCLE[position % 5], 2),
            "DiscountPct": DISCOUNT_CYCLE[position % 6],
            "LineTotal": line_total}))

    # ---- 3. Who ordered, and how far did the order get? ----
    second_parcels = []     # listed after all first parcels, as in the original
    for draft in drafts:
        order_id, month, moment = draft["id"], draft["month"], draft["moment"]
        year = moment.year

        customer = rng.choice(customers)
        while (customer["CustomerName"] in never_ordered
               and len(never_ordered) <= MIN_NEVER_ORDERED):
            customer = rng.choice(customers)
        name = customer["CustomerName"]
        never_ordered.discard(name)
        home = city_of_address[customer["AddressID"]]
        ship_to = rng.choice(cities)
        bill_to = (ship_to if rng.random() < same_city_rate
                   else rng.choice([c for c in cities if c != ship_to]))

        # Draw how far the order gets, then let the cut-off date stop it earlier.
        status = rng.choice(statuses)
        mode, ship_lag, delivery_lag = rng.choice(journeys)
        is_split = rng.choice(split_flags)
        invoice_lag, payment_lag = rng.choice(invoice_lags), rng.choice(payment_lags)

        parcels = []
        if status != "Processing":
            ship_day = moment.date() + timedelta(ship_lag)
            # Only delivered orders are split in the original; the second parcel
            # follows one day behind the first.
            for extra in range(2 if is_split and status == "Delivered" else 1):
                shipped = ship_day + timedelta(extra)
                arrives = shipped + timedelta(delivery_lag)
                if shipped <= CUTOFF:
                    arrived = status == "Delivered" and arrives <= CUTOFF
                    parcels.append((shipped, arrives if arrived else None))
        # The final status is whatever the shipment rows say.
        if not parcels:
            status = "Processing"
        elif any(arrived is None for _, arrived in parcels):
            status = "Shipped"

        for n, (shipped, arrived) in enumerate(parcels):
            row = (month, {"ShipmentID": None, "OrderID": order_id, "ShipMode": mode,
                           "ShipDate": shipped.isoformat(),
                           "DeliveryDate": arrived and arrived.isoformat()})
            (second_parcels if n else new["shipments"]).append(row)

        # Invoice only once delivered; payment only once invoiced.
        if status == "Delivered":
            invoiced = parcels[0][1] + timedelta(invoice_lag)
            if invoiced <= CUTOFF:
                invoice_id = next_invoice()
                draft["invoice"] = invoice_id
                new["INVOICES"].append((month, {
                    "InvoiceID": invoice_id, "OrderID": order_id,
                    "CustomerName": name, "InvoiceDate": invoiced.isoformat(),
                    "Amount": draft["total"]}))
                if payment_lag is not None:
                    paid = invoiced + timedelta(payment_lag)
                    if paid <= CUTOFF:
                        new["payments"].append((month, {
                            "PaymentID": next_payment(), "InvoiceID": invoice_id,
                            "CustomerName": name, "PayDate": paid.isoformat(),
                            "Amount": draft["total"]}))

        channel = CHANNEL_CYCLE[(number(order_id) - 1) % 4]
        # If a channel never had this status before, use the year's overall mix.
        priority = rng.choice(priorities.get((channel, status))
                              or [o["Priority"] for o in orders[year]])
        order = {"OrderID": order_id, "CustomerName": name, "CustomerCity": home,
                 "RegionName": region_of_city[home], "ShipToCity": ship_to,
                 "BillToCity": bill_to, "OrderDate": f"{moment:%Y-%m-%d %H:%M:%S}",
                 "OrderChannel": channel, "Status": status, "Priority": priority,
                 "OrderTotal": draft["total"], "OrderNotes": rng.choice(notes[year]),
                 "GiftMessage": None}               # always empty in the original
        if year == 2025:                            # only this sheet has these two
            order["LegacyRef"] = f"LR-{order_id}"
            order["SourceFile"] = "orders_export_2025.csv"
        new[f"ORDERS_{year}"].append((month, order))
        new["dim_order"].append((month, {"OrderID": order_id}))

    # ---- 4. Rows that depend on the rows above ----
    new["shipments"] += second_parcels
    for _, shipment in new["shipments"]:
        shipment["ShipmentID"] = next_shipment()
    new["Sheet1"] = list(new["shipments"])          # exact copy of shipments

    # invoice_lines repeats the order lines of every invoiced order, in line order.
    invoice_of = {d["id"]: d["invoice"] for d in drafts if "invoice" in d}
    for month, line in new["order_line_items"]:
        if line["OrderID"] in invoice_of:
            new["invoice_lines"].append((month, {
                "InvoiceLineID": next_invoice_line(),
                "InvoiceID": invoice_of[line["OrderID"]],
                "ProductName": line["ProductName"], "Amount": line["LineTotal"]}))

    for y, m in MISSING_MONTHS:
        month = f"{y}-{m:02d}"
        sales = sum(d["total"] for d in drafts if d["month"] == month)
        new["sales_targets"].append((month, {
            "Period": month,
            "TargetRevenue": round(sales * TARGET_UPLIFT / 1000) * 1000}))
    return new


# ---------------------------------------------------------------- read and write
def main():
    parser = argparse.ArgumentParser(description="Extend the sales dataset.")
    parser.add_argument("--source", default="data/original/dataset.xlsx")
    parser.add_argument("--out", default="data/extended/dataset.xlsx")
    parser.add_argument("--log", default="data/extended/added_rows.csv")
    args = parser.parse_args()
    source, out, log = REPO / args.source, REPO / args.out, REPO / args.log
    if source == out:
        raise SystemExit("Refusing to overwrite the original file.")
    out.parent.mkdir(parents=True, exist_ok=True)

    # Editing a loaded copy keeps every sheet, column and original cell as it was.
    workbook = openpyxl.load_workbook(source)
    new = build_new_rows({ws.title: rows_of(ws) for ws in workbook})

    added = []
    for ws in workbook:
        header = [cell.value for cell in ws[1]]
        for month, row in new.get(ws.title, []):
            unknown = set(row) - set(header)
            if unknown:
                raise SystemExit(f"{ws.title}: unexpected columns {unknown}")
            values = [row.get(column) for column in header]
            position = ws.max_row + 1
            if ws.title == "sales_targets":
                # Targets are listed in month order, so slot new months into place.
                position = 2 + sum(r[0] < month for r in
                                   ws.iter_rows(min_row=2, values_only=True))
                ws.insert_rows(position)
            for column, value in enumerate(values, start=1):
                if value is not None:
                    ws.cell(position, column, value)
            added.append((ws.title, values[0], month))
    workbook.save(out)

    with open(log, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["sheet", "key", "order_month"])
        writer.writerows(added)

    for sheet, count in Counter(sheet for sheet, _, _ in added).items():
        print(f"{sheet:<18}+{count} rows")
    print(f"Wrote {out.relative_to(REPO)} and {log.relative_to(REPO)}")


if __name__ == "__main__":
    main()
