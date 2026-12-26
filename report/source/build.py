"""Build the four report pages and write them to a .pbix file.

Usage: POWERBI_MODEL_ID=<your model id> python3 report/source/build.py [output file]

WARNING: the text on the pages holds typed-in figures and dates (search for
"insight(", "card(", "Target 685K"). They describe data/extended.
They do not update, so check each one when the data changes.
"""

import json
import sys
from pathlib import Path

from visuals import *
from pack import pack

DEFAULT_OUT = Path(__file__).resolve().parents[1] / "build" / "Sales Performance Dashboard.pbix"

M = "_measures."


def nav():
    """The page buttons at the top right."""
    st = lambda bg, fc, i: {
        "properties": {"fillColor": col(bg), "show": L(True), "transparency": L(0.0)},
        "selector": {"id": i},
    }
    tx = lambda fc, i, b=False: {
        "properties": {
            "show": L(True),
            "fontColor": col(fc),
            "fontSize": L(10.0),
            "fontFamily": L(FB if b else F),
        },
        "selector": {"id": i},
    }
    return visual(
        652,
        14,
        612,
        36,
        "pageNavigator",
        {},
        {
            "fill": [st(INK, 0, "default"), st("#2C405E", 0, "hover"), st(TEAL, 0, "selected")],
            "text": [tx("#C9D3E0", "default"), tx("#FFFFFF", "hover"), tx("#FFFFFF", "selected", True)],
            "outline": [{"properties": {"show": L(False)}}],
            "shape": [
                {
                    "properties": {"tileShape": L("rectangleRounded"), "roundEdge": L(8)},
                    "selector": {"id": "default"},
                }
            ],
            "layout": P(orientation=L(0), cellPadding=L(6)),
        },
        vc(bg=False),
    )


def page(i, name, title, sub, vs):
    """One page with a dark header, a title and the page buttons."""
    head = [
        text(0, 0, 1280, 64, [[("", 10, INK, False)]], color=INK),
        text(16, 4, 630, 58, [[(title, 17, "#FFFFFF", True)], [(sub, 9, "#B9C6D6", False)]]),
        nav(),
    ]
    cfg = {
        "objects": {
            "background": P(color=col(BG), transparency=L(0.0)),
            "outspace": P(color=col(BG), transparency=L(0.0)),
        }
    }
    return {
        "id": i,
        "name": f"page{i:02d}",
        "displayName": name,
        "filters": "[]",
        "ordinal": i,
        "visualContainers": head + vs,
        "config": json.dumps(cfg),
        "displayOption": 1,
        "width": 1280,
        "height": 720,
    }


def row(n, y=76, h=96, x0=16, w=1248, g=12):
    """Positions for n equal boxes in a row."""
    cw = (w - g * (n - 1)) / n
    return [(round(x0 + i * (cw + g), 1), y, round(cw, 1), h) for i in range(n)]


def insight(x, y, w, h, head, lines, foot=None, gap=4):
    """A box of written notes. The words are typed in and do not follow the data."""
    ps = [[(head, 11, INK, True)]]
    for a, b in lines:
        ps += ([[(" ", gap, INK, False)]] if gap else []) + [[(a + " ", 10, INK, True), (b, 10, MUTE, False)]]
    if foot:
        ps.append([(foot, 8, MUTE, False)])
    return text(x, y, w, h, ps, bg=True)


TS, TT = M + "total_sales", M + "total_target"


def p1():
    """Overview."""
    r = row(6)
    s = slicer(*r[0], "dim_date.year", "Year")
    k = [
        card(*r[1], TS, "Total sales", "Target 685K for all months", units=1000, prec=1),
        card(*r[2], M + "target_pct", "Share of target reached", "Sales divided by target", prec=1),
        card(
            *r[3], M + "lfl_growth_pct", "Sales growth", "2026 against 2025", INK, prec=1
        ),
        card(*r[4], M + "margin_pct", "Profit margin", "Profit divided by sales", prec=1),
        card(*r[5], M + "avg_order_value", "Average order", "Sales divided by orders", units=1000, prec=1),
    ]
    a = visual(
        16,
        184,
        790,
        262,
        "lineClusteredColumnComboChart",
        {"Category": ["dim_date.month_label"], "Y": [(TS, "Sales")], "Y2": [(TT, "Target")]},
        {
            **axes(grid=True),
            "legend": P(show=L(True), position=L("Top"), labelColor=col(MUTE), fontSize=L(9.0)),
            "dataPoint": fill((None, TEAL), (TS, TEAL), (TT, AMB)),
            "lineStyles": P(strokeWidth=L(2), showMarker=L(True), markerSize=L(5)),
            "valueAxis": P(
                show=L(True),
                showAxisTitle=L(False),
                gridlineColor=col("#E6EBF1"),
                start=L(0.0),
                end=L(55000.0),
                secShow=L(False),
                secStart=L(0.0),
                secEnd=L(55000.0),
                **AX,
            ),
        },
        vc(
            "Sales against target by month",
            "Bars are sales. The line is the target.",
        ),
        sort=("dim_date.month_label", 1),
        filters=[notblank(TT)],
    )
    b = visual(
        818,
        184,
        446,
        262,
        "lineChart",
        {
            "Category": ["dim_date.month_name"],
            "Y": [(M + "sales_ytd_to_date", "Year to date")],
            "Series": ["dim_date.year"],
        },
        {
            **axes(grid=True),
            "valueAxis": P(
                show=L(True),
                showAxisTitle=L(False),
                gridlineColor=col("#E6EBF1"),
                labelDisplayUnits=L(1000.0),
                labelPrecision=L(0),
                **AX,
            ),
            "legend": P(
                show=L(True), position=L("Top"), showTitle=L(False), labelColor=col(MUTE), fontSize=L(9.0)
            ),
            "lineStyles": P(strokeWidth=L(3)),
            "dataPoint": [
                {
                    "properties": {"fill": col(c)},
                    "selector": {
                        "data": [
                            {
                                "scopeId": {
                                    "Comparison": {
                                        "ComparisonKind": 0,
                                        "Left": ent("dim_date.year"),
                                        "Right": {"Literal": {"Value": f"{y}L"}},
                                    }
                                }
                            }
                        ]
                    },
                }
                for y, c in ((2025, SOFT), (2026, TEAL))
            ],
        },
        vc("Running total, year against year", "2026 caught up in October, then finished 3.5% behind"),
        sort=("dim_date.month_name", 1),
    )
    c = visual(
        16,
        458,
        389,
        246,
        "clusteredBarChart",
        {
            "Category": ["dim_products.category"],
            "Y": [(M + "total_profit", "Profit")],
            "Tooltips": [(TS, "Sales"), (M + "margin_pct", "Margin")],
        },
        {**axes(val=False), "labels": lab(units=1000, prec=1, outside=True), "dataPoint": fill((None, TEAL))},
        vc("Profit by category", "Leaves out three lines for products no longer on the list"),
        sort=(M + "total_profit", 2),
        filters=[notblank("dim_products.category")],
    )
    d = visual(
        417,
        458,
        389,
        246,
        "clusteredColumnChart",
        {
            "Y": [
                (M + "lfl_growth_pct", "Sales"),
                (M + "lfl_orders_growth", "Number of orders"),
                (M + "lfl_order_value_growth", "Average order"),
            ]
        },
        {
            **axes(cat=False, val=False),
            "legend": P(show=L(True), position=L("Bottom"), labelColor=col(MUTE), fontSize=L(9.0)),
            "labels": lab(prec=1),
            "dataPoint": fill(
                (M + "lfl_growth_pct", INK),
                (M + "lfl_orders_growth", TEAL),
                (M + "lfl_order_value_growth", SOFT),
            ),
        },
        vc("What changed between the years?", "2026 against 2025"),
    )
    e = insight(
        818,
        458,
        446,
        246,
        "What the full data says",
        [
            (
                "The two years are close.",
                "2026 is 3.5% below 2025: one order fewer, and a slightly smaller average order.",
            ),
            ("Do not call it a trend.", "There are only 97 orders, so one large order can move a whole month."),
            (
                "The target is a weak test.",
                "Each target sits about 5% above that month's sales, so 95.3% is built into the data.",
            ),
        ],
        "These notes describe all the data and do not change with filters.",
    )
    return page(
        0,
        "Overview",
        "Sales performance",
        "Jan 2025 to Dec 2026  |  Made-up data, extended by script",
        [s] + k + [a, b, c, d, e],
    )


def p2():
    """Customers and products."""
    r = row(5)
    s = slicer(*r[0], "dim_date.year", "Year")
    k = [
        card(*r[1], M + "active_customers", "Customers who bought", "60 customers on the list"),
        card(*r[2], M + "inactive_customers", "Customers with no orders", "In the period shown", RED),
        card(*r[3], M + "top5_share", "Sales from the top five", "Share of sales in view", prec=1),
        card(
            *r[4],
            M + "discount_amount",
            "Discounts not taken off",
            "Recorded, but sales ignore them",
            RED,
            units=1000,
            prec=1,
        ),
    ]
    a = visual(
        16,
        184,
        410,
        372,
        "clusteredBarChart",
        {
            "Category": ["dim_customer.customer_name"],
            "Y": [(TS, "Sales")],
            "Tooltips": [
                (M + "sales_share", "Share of sales"),
                (M + "customer_rank", "Rank"),
                (M + "total_orders", "Orders"),
            ],
        },
        {
            **axes(val=False, maxMarginFactor=L(45)),
            "labels": lab(units=1000, prec=1, outside=True),
            "dataPoint": fill((None, TEAL)),
        },
        vc("Ten biggest customers", "Sales, highest first"),
        sort=(TS, 2),
        filters=[le(M + "customer_rank", 10), notblank(M + "customer_rank")],
    )
    b = visual(
        438,
        184,
        404,
        196,
        "clusteredBarChart",
        {
            "Category": ["dim_customer.region"],
            "Y": [(TS, "Sales")],
            "Tooltips": [(M + "sales_share", "Share of sales"), (M + "active_customers", "Customers")],
        },
        {
            **axes(val=False, preferredCategoryWidth=L(20.0)),
            "labels": lab(units=1000, prec=1, outside=True),
            "dataPoint": fill((None, INK)),
        },
        vc("Sales by customer region"),
        sort=(TS, 2),
    )
    c = visual(
        438,
        392,
        404,
        164,
        "clusteredBarChart",
        {
            "Category": ["dim_order_flags.channel_name"],
            "Y": [(TS, "Sales")],
            "Tooltips": [(M + "total_orders", "Orders")],
        },
        {**axes(val=False), "labels": lab(units=1000, prec=1, outside=True), "dataPoint": fill((None, SOFT))},
        vc("Sales by channel"),
        sort=(TS, 2),
    )
    pal = dict(
        zip(
            ["Apparel", "Beauty", "Electronics", "Home", "Industrial", "Sports"],
            ["#D1495B", "#E0A458", "#1F7A8C", "#6C5B7B", "#8A94A6", "#4C9F70"],
        )
    )
    d = visual(
        854,
        184,
        410,
        372,
        "scatterChart",
        {
            "Category": ["dim_products.product_name"],
            "X": [(TS, "Sales")],
            "Y": [(M + "margin_pct", "Margin")],
            "Series": ["dim_products.category"],
        },
        {
            "categoryAxis": P(
                show=L(True),
                showAxisTitle=L(True),
                titleText=L("Sales"),
                titleColor=col(MUTE),
                titleFontSize=L(9.0),
                labelDisplayUnits=L(1000.0),
                gridlineShow=L(False),
                **AX,
            ),
            "valueAxis": P(
                show=L(True),
                showAxisTitle=L(True),
                titleText=L("Margin"),
                titleColor=col(MUTE),
                titleFontSize=L(9.0),
                gridlineColor=col("#E6EBF1"),
                **AX,
            ),
            "legend": P(
                show=L(True), position=L("Top"), labelColor=col(MUTE), fontSize=L(8.0), showTitle=L(False)
            ),
            "bubbles": P(bubbleSize=L(-10)),
            "dataPoint": [
                {
                    "properties": {"fill": col(c)},
                    "selector": {
                        "data": [
                            {
                                "scopeId": {
                                    "Comparison": {
                                        "ComparisonKind": 0,
                                        "Left": ent("dim_products.category"),
                                        "Right": {"Literal": {"Value": f"'{n}'"}},
                                    }
                                }
                            }
                        ]
                    },
                }
                for n, c in pal.items()
            ],
        },
        vc("Does any big seller earn too little?", "One dot per product"),
        filters=[notblank("dim_products.product_name")],
    )
    e = insight(
        16,
        568,
        1248,
        136,
        "What the full data says",
        [
            (
                "No single customer dominates.",
                "The top five make 27.6% of sales. The largest, Cascade Commerce, makes 6.8%.",
            ),
            ("11 of 60 customers have never ordered.", "That is a list the sales team could call."),
            (
                "No big seller has a poor margin.",
                "Among the ten biggest products, the lowest margin is 34.1%.",
            ),
            (
                "One question for the business.",
                "121 of 243 order lines have a discount that the sales value ignores. Taking it off would lower sales by 33.1K.",
            ),
        ],
        "These notes describe all the data and do not change with filters. Region means where the customer is based.",
        gap=0,
    )
    return page(
        1,
        "Customers",
        "Customers and products",
        "Who buys, where, and what earns money",
        [s] + k + [a, b, c, d, e],
    )


def p3():
    """Order to cash."""
    r = row(6)
    s = slicer(*r[0], "dim_date.year", "Order year")
    k = [
        card(*r[1], M + "days_order_to_cash", "Days from order to cash", "Order to last payment", prec=1),
        card(*r[2], M + "orders_not_shipped", "Not shipped", "Orders with no shipment", RED),
        card(*r[3], M + "orders_not_delivered", "Not delivered", "Shipped, with no delivery date", RED),
        card(*r[4], M + "orders_not_paid", "Not paid", "Invoiced, with no payment", RED),
        card(
            *r[5], M + "unpaid_value", "Money not yet paid", "Value of unpaid orders", RED, units=1000, prec=1
        ),
    ]
    st = [
        (M + "days_to_ship", "Order to shipping"),
        (M + "days_to_deliver", "Shipping to delivery"),
        (M + "days_to_invoice", "Delivery to invoice"),
        (M + "days_to_pay", "Invoice to payment"),
    ]
    a = visual(
        16,
        184,
        610,
        176,
        "barChart",
        {"Y": st},
        {
            **axes(cat=False, val=False),
            "legend": P(show=L(True), position=L("Top"), labelColor=col(MUTE), fontSize=L(9.0)),
            "labels": lab(prec=1, c="#FFFFFF"),
            "dataPoint": fill(
                (st[0][0], "#4C6A92"), (st[1][0], TEAL), (st[2][0], "#8A94A6"), (st[3][0], RED)
            ),
        },
        vc("Where does the time go?", "Average days for each step. Each order counts once."),
    )
    b = visual(
        16,
        372,
        610,
        194,
        "lineChart",
        {"Category": ["dim_date.month_label"], "Y": [(M + "days_order_to_cash", "Days to cash")]},
        {
            **axes(grid=True),
            "lineStyles": P(strokeWidth=L(3), showMarker=L(True), markerSize=L(5)),
            "dataPoint": fill((None, TEAL), (M + "days_order_to_cash", TEAL)),
            "valueAxis": P(
                show=L(True), showAxisTitle=L(False), start=L(0.0), gridlineColor=col("#E6EBF1"), **AX
            ),
        },
        vc("Days from order to cash, by order month", "Paid orders only"),
        sort=("dim_date.month_label", 1),
    )
    T = [
        ("fact_order_process.order_id", "Order"),
        ("dim_customer.customer_name", "Customer"),
        (M + "order_stage", "Stuck at"),
        (M + "days_waiting", "Days since order"),
        (M + "order_value", "Value"),
    ]
    c = visual(
        638,
        184,
        626,
        520,
        "tableEx",
        {"Values": T},
        {
            "grid": P(
                gridHorizontal=L(True),
                gridHorizontalColor=col("#E6EBF1"),
                rowPadding=L(1),
                outlineColor=col("#DDE4EC"),
            ),
            "columnWidth": [
                {"properties": {"value": L(float(w))}, "selector": {"metadata": f}}
                for f, w in zip([t[0] for t in T], (95, 165, 110, 130, 85))
            ],
            "columnHeaders": P(
                autoSizeColumnWidth=L(False),
                fontColor=col(INK),
                backColor=col("#EAF0F5"),
                fontSize=L(10.0),
                fontFamily=L(FB),
            ),
            "values": P(
                fontColorPrimary=col(INK),
                fontColorSecondary=col(INK),
                backColorPrimary=col("#FFFFFF"),
                backColorSecondary=col("#FFFFFF"),
                fontSize=L(9.0),
            ),
            "total": P(totals=L(False)),
            "columnFormatting": [
                {
                    "properties": {
                        "dataBars": {
                            "positiveColor": col("#F1C4CA"),
                            "negativeColor": col(RED),
                            "axisColor": col(MUTE),
                            "reverseDirection": L(False),
                            "hideText": L(False),
                        }
                    },
                    "selector": {"metadata": M + "days_waiting"},
                }
            ],
        },
        vc("Orders that need someone to act", "Longest wait first"),
        sort=(M + "days_waiting", 2),
        filters=[notblank(M + "order_stage")],
    )
    e = insight(
        16,
        578,
        610,
        126,
        "What the full data says",
        [
            ("Payment is the slow part.", "It takes about 21 of the 32 days from order to cash."),
            (
                "28 of 97 orders are still open.",
                "7 not shipped, 11 not delivered and 10 not paid. The unpaid ones are worth 73.2K.",
            ),
        ],
        "Days are counted to 31 Dec 2026, the last date in the data. Some December orders are only days old.",
        gap=0,
    )
    return page(
        2,
        "Order to cash",
        "Order to cash",
        "How long it takes, and which orders are stuck",
        [s] + k + [a, b, c, e],
    )


def p4():
    """Campaigns."""
    r = row(4)
    k = [
        card(*r[0], M + "campaign_spend", "Campaign spend", "Budget 81K", units=1000, prec=1),
        card(*r[1], M + "budget_used_pct", "Budget used", "Spend divided by budget", prec=1),
        card(*r[2], M + "cost_per_click", "Cost per click", "Spend divided by clicks", prec=2),
        card(*r[3], M + "click_rate", "Click rate", "Clicks divided by times shown", prec=1),
    ]
    CN = "dim_campaign.campaign_name"
    a = visual(
        16,
        184,
        618,
        262,
        "clusteredBarChart",
        {"Category": [CN], "Y": [(M + "campaign_budget", "Budget"), (M + "campaign_spend", "Spend")]},
        {
            **axes(val=False),
            "legend": P(show=L(True), position=L("Top"), labelColor=col(MUTE), fontSize=L(9.0)),
            "labels": lab(units=1000, prec=1, outside=True),
            "dataPoint": fill((M + "campaign_budget", SOFT), (M + "campaign_spend", TEAL)),
        },
        vc("Budget against spend"),
        sort=(M + "campaign_budget", 2),
    )
    b = visual(
        646,
        184,
        618,
        262,
        "clusteredBarChart",
        {"Category": [CN], "Y": [(M + "cost_per_click", "Cost per click")]},
        {**axes(val=False), "labels": lab(prec=2, outside=True), "dataPoint": fill((None, INK))},
        vc("Cost per click", "Lower is better"),
        sort=(M + "cost_per_click", 2),
    )
    c = visual(
        16,
        458,
        618,
        246,
        "clusteredColumnChart",
        {"Category": ["dim_date.month_label"], "Y": [(M + "campaign_spend_by_day", "Spend")]},
        {**axes(grid=True), "labels": lab(units=1000, prec=1), "dataPoint": fill((None, TEAL))},
        vc("When the money was spent", "By the day of the spend, not the campaign end date"),
        sort=("dim_date.month_label", 1),
    )
    e = insight(
        646,
        458,
        618,
        246,
        "What the full data says",
        [
            (
                "Spend stayed inside the total budget.",
                "97.3% was used, but three of the six went over their own: Back to School, New Year Clearance and Spring Launch 2026.",
            ),
            ("Black Friday clicks cost the most.", "1.84 each, against 0.17 for Spring Launch."),
            (
                "What this page cannot tell you.",
                "The data does not link orders to campaigns, so it cannot show that a campaign caused a sale.",
            ),
        ],
    )
    return page(3, "Campaigns", "Campaigns", "Budget, spend and clicks for six campaigns", k + [a, b, c, e])


THEME = (
    "SalesTheme.json",
    {
        "name": "Sales Theme",
        "dataColors": [TEAL, AMB, INK, SOFT, RED, "#6C5B7B", "#4C9F70", "#8A94A6"],
        "background": "#FFFFFF",
        "foreground": INK,
        "tableAccent": TEAL,
    },
)
RP = {
    "id": 0,
    "resourcePackages": [
        {
            "resourcePackage": {
                "name": "RegisteredResources",
                "type": 1,
                "items": [{"type": 202, "path": "SalesTheme.json", "name": "SalesTheme.json"}],
                "disabled": False,
            }
        },
        {
            "resourcePackage": {
                "name": "SharedResources",
                "type": 2,
                "items": [{"type": 202, "path": "BaseThemes/CY26SU05.json", "name": "CY26SU05"}],
                "disabled": False,
            }
        },
    ],
    "config": json.dumps(
        {
            "version": "5.73",
            "themeCollection": {
                "baseTheme": {
                    "name": "CY26SU05",
                    "type": 2,
                    "version": {"visual": "2.9.0", "report": "3.3.0", "page": "2.3.1"},
                },
                "customTheme": {
                    "name": "SalesTheme.json",
                    "type": 1,
                    "version": {"visual": "2.9.0", "report": "3.3.0", "page": "2.3.1"},
                },
            },
            "activeSectionIndex": 0,
            "defaultDrillFilterOtherVisuals": True,
            "settings": {
                "useNewFilterPaneExperience": True,
                "allowChangeFilterTypes": True,
                "useStylableVisualContainerHeader": True,
                "queryLimitOption": 6,
                "useEnhancedTooltips": True,
                "exportDataMode": 1,
                "useDefaultAggregateDisplayName": True,
            },
            "objects": {
                "section": P(verticalAlignment=L("Top")),
                "outspacePane": P(visible=L(False), expanded=L(False)),
            },
        }
    ),
    "layoutOptimization": 0,
}


def build(out):
    """Put the pages together and write the file."""
    pack({**RP, "sections": [p1(), p2(), p3(), p4()]}, out, THEME)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    build(out)
    print(f"Wrote {out}")
