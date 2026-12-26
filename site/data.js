// Made by site/build_data.py. Do not edit by hand.
window.DATA = {
 "months": {
  "original": {
   "2025": [
    {
     "sales": 0.0,
     "orders": 0
    },
    {
     "sales": 30035.25,
     "orders": 5
    },
    {
     "sales": 38840.06,
     "orders": 4
    },
    {
     "sales": 47073.49,
     "orders": 5
    },
    {
     "sales": 18705.31,
     "orders": 5
    },
    {
     "sales": 12716.23,
     "orders": 2
    },
    {
     "sales": 22915.12,
     "orders": 4
    },
    {
     "sales": 0.0,
     "orders": 0
    },
    {
     "sales": 7556.28,
     "orders": 2
    },
    {
     "sales": 16036.8,
     "orders": 4
    },
    {
     "sales": 29060.04,
     "orders": 2
    },
    {
     "sales": 43332.68,
     "orders": 7
    }
   ],
   "2026": [
    {
     "sales": 17664.33,
     "orders": 3
    },
    {
     "sales": 36087.94,
     "orders": 5
    },
    {
     "sales": 6742.06,
     "orders": 1
    },
    {
     "sales": 28074.88,
     "orders": 5
    },
    {
     "sales": 32734.04,
     "orders": 3
    },
    {
     "sales": 6132.94,
     "orders": 2
    },
    {
     "sales": 44633.82,
     "orders": 5
    },
    {
     "sales": 21200.92,
     "orders": 5
    },
    {
     "sales": 28645.27,
     "orders": 7
    },
    {
     "sales": 38456.45,
     "orders": 4
    },
    {
     "sales": 0.0,
     "orders": 0
    },
    {
     "sales": 0.0,
     "orders": 0
    }
   ]
  },
  "extended": {
   "2025": [
    {
     "sales": 20493.96,
     "orders": 4
    },
    {
     "sales": 30035.25,
     "orders": 5
    },
    {
     "sales": 38840.06,
     "orders": 4
    },
    {
     "sales": 47073.49,
     "orders": 5
    },
    {
     "sales": 18705.31,
     "orders": 5
    },
    {
     "sales": 12716.23,
     "orders": 2
    },
    {
     "sales": 22915.12,
     "orders": 4
    },
    {
     "sales": 45437.85,
     "orders": 5
    },
    {
     "sales": 7556.28,
     "orders": 2
    },
    {
     "sales": 16036.8,
     "orders": 4
    },
    {
     "sales": 29060.04,
     "orders": 2
    },
    {
     "sales": 43332.68,
     "orders": 7
    }
   ],
   "2026": [
    {
     "sales": 17664.33,
     "orders": 3
    },
    {
     "sales": 36087.94,
     "orders": 5
    },
    {
     "sales": 6742.06,
     "orders": 1
    },
    {
     "sales": 28074.88,
     "orders": 5
    },
    {
     "sales": 32734.04,
     "orders": 3
    },
    {
     "sales": 6132.94,
     "orders": 2
    },
    {
     "sales": 44633.82,
     "orders": 5
    },
    {
     "sales": 21200.92,
     "orders": 5
    },
    {
     "sales": 28645.27,
     "orders": 7
    },
    {
     "sales": 38456.45,
     "orders": 4
    },
    {
     "sales": 19190.09,
     "orders": 3
    },
    {
     "sales": 41151.48,
     "orders": 5
    }
   ]
  }
 },
 "views": {
  "original": {
   "from": 1,
   "to": 12,
   "sales": {
    "2025": 266271.26,
    "2026": 260372.65
   },
   "months": {
    "2025": 10,
    "2026": 10
   },
   "orders": 80,
   "growth": -0.022152634873174093
  },
  "window": {
   "from": 2,
   "to": 10,
   "sales": {
    "2025": 193878.54,
    "2026": 242708.32
   },
   "months": {
    "2025": 8,
    "2026": 9
   },
   "orders": 68,
   "growth": 0.2518575805243839
  },
  "complete": {
   "from": 1,
   "to": 12,
   "sales": {
    "2025": 332203.07,
    "2026": 320714.22
   },
   "months": {
    "2025": 12,
    "2026": 12
   },
   "orders": 97,
   "growth": -0.034583816459010985
  }
 },
 "bug": {
  "cut_day": 26,
  "missed_days": [
   28,
   29
  ],
  "missed_sales": 16887.65,
  "december_days": [
   2,
   6,
   12,
   13,
   14,
   28,
   29
  ],
  "wrong_growth": 0.017121902886956697,
  "right_growth": -0.034583816459010985
 },
 "rules": {
  "passed": 53,
  "failed": 0
 },
 "added": {
  "orders": 17,
  "months": [
   "2025-01",
   "2025-08",
   "2026-11",
   "2026-12"
  ]
 },
 "totals": {
  "sales": 652917.29,
  "orders": 97,
  "margin": 0.367017,
  "average_order": 6731.106082,
  "days_to_cash": 31.84058
 },
 "target_share": 0.953164,
 "measures": [
  {
   "name": "total_cost",
   "about": "Quantity times unit cost, worked out line by line and then added up.",
   "dax": "total_cost =\nSUMX(fact_sales, fact_sales[quantity] * fact_sales[unit_cost])"
  },
  {
   "name": "lfl_sales_prev",
   "about": "Sales over the same dates, one year earlier.",
   "dax": "lfl_sales_prev =\nVAR first_order = CALCULATE( MIN( fact_sales[order_date] ), REMOVEFILTERS() )\nVAR last_order = CALCULATE( MAX( fact_sales[order_date] ), REMOVEFILTERS() )\nVAR period_start = EOMONTH( first_order, -1 ) + 1\nRETURN\n    CALCULATE( [total_sales], DATESBETWEEN( dim_date[date], period_start, EOMONTH( last_order, -12 ) ) )"
  },
  {
   "name": "top5_share",
   "about": "Share of sales from the five biggest customers, within whatever region or year is in view.",
   "dax": "top5_share =\nVAR top5 =\n    TOPN( 5, ALL( dim_customer[customer_name] ), [total_sales] )\nRETURN\n    DIVIDE( CALCULATE( [total_sales], top5 ), CALCULATE( [total_sales], ALL( dim_customer[customer_name] ) ) )"
  },
  {
   "name": "campaign_spend_by_day",
   "about": "Spend on the day it happened, not on the campaign end date.",
   "dax": "campaign_spend_by_day =\nCALCULATE(\n    [campaign_spend],\n    USERELATIONSHIP( fact_campaign[date], dim_date[date] ),\n    CROSSFILTER( dim_campaign[end_date], dim_date[date], NONE )\n)"
  },
  {
   "name": "days_order_to_cash",
   "about": "Order to last payment. Counts each order once.",
   "dax": "days_order_to_cash =\nAVERAGEX(\n    VALUES( fact_order_process[order_id] ),\n    VAR step_start = CALCULATE( MIN( fact_order_process[order_date] ) )\n    VAR step_end = CALCULATE( MAX( fact_order_process[pay_date] ) )\n    RETURN\n        IF( NOT ISBLANK( step_start ) && NOT ISBLANK( step_end ), INT( step_end - step_start ) )\n)"
  }
 ],
 "measure_count": 48,
 "tables": [
  {
   "name": "dim_campaign",
   "about": "One row per campaign."
  },
  {
   "name": "dim_customer",
   "about": "One row per customer."
  },
  {
   "name": "dim_date",
   "about": "One row per day."
  },
  {
   "name": "dim_geo",
   "about": "One row per city."
  },
  {
   "name": "dim_order_flags",
   "about": "One row for each mix of channel, status and priority that appears in the orders."
  },
  {
   "name": "dim_products",
   "about": "One row per product."
  },
  {
   "name": "fact_campaign",
   "about": "One row per campaign and day."
  },
  {
   "name": "fact_inventory",
   "about": "One row per product and month."
  },
  {
   "name": "fact_order_process",
   "about": "One row per order, shipment and payment. An order repeats when shipments or payments are split."
  },
  {
   "name": "fact_promo_coverage",
   "about": "One row per campaign and promoted product. It has no numbers."
  },
  {
   "name": "fact_sales",
   "about": "One row per order line."
  },
  {
   "name": "fact_sales_target",
   "about": "One row per month."
  }
 ],
 "links": [
  {
   "many": "fact_sales",
   "column": "customer_id",
   "one": "dim_customer",
   "key": "customer_id",
   "active": true,
   "both": false,
   "why": "Sales by customer, segment and region"
  },
  {
   "many": "fact_sales",
   "column": "product_key",
   "one": "dim_products",
   "key": "product_key",
   "active": true,
   "both": false,
   "why": "Sales by product and category"
  },
  {
   "many": "fact_sales",
   "column": "flag_key",
   "one": "dim_order_flags",
   "key": "flag_key",
   "active": true,
   "both": false,
   "why": "Sales by channel, status and priority"
  },
  {
   "many": "fact_sales",
   "column": "bill_to_city_key",
   "one": "dim_geo",
   "key": "geo_key",
   "active": true,
   "both": false,
   "why": "Sales by billing city"
  },
  {
   "many": "fact_sales",
   "column": "order_date",
   "one": "dim_date",
   "key": "date",
   "active": true,
   "both": false,
   "why": "Sales by order date"
  },
  {
   "many": "fact_order_process",
   "column": "customer_id",
   "one": "dim_customer",
   "key": "customer_id",
   "active": true,
   "both": false,
   "why": "Shows whose order is stuck"
  },
  {
   "many": "fact_order_process",
   "column": "order_date",
   "one": "dim_date",
   "key": "date",
   "active": true,
   "both": false,
   "why": "Groups waiting times by the month of the order"
  },
  {
   "many": "fact_sales_target",
   "column": "date",
   "one": "dim_date",
   "key": "date",
   "active": true,
   "both": true,
   "why": "One target per month. One-to-one links in Power BI always filter both ways"
  },
  {
   "many": "dim_campaign",
   "column": "end_date",
   "one": "dim_date",
   "key": "date",
   "active": true,
   "both": true,
   "why": "Places a campaign on the day it ended. Also one-to-one"
  },
  {
   "many": "fact_campaign",
   "column": "campaign_key",
   "one": "dim_campaign",
   "key": "campaign_key",
   "active": true,
   "both": false,
   "why": "Spend and clicks by campaign"
  },
  {
   "many": "fact_promo_coverage",
   "column": "campaign_key",
   "one": "dim_campaign",
   "key": "campaign_key",
   "active": true,
   "both": false,
   "why": "Which products a campaign promoted"
  },
  {
   "many": "fact_promo_coverage",
   "column": "product_key",
   "one": "dim_products",
   "key": "product_key",
   "active": true,
   "both": false,
   "why": "Which campaigns promoted a product"
  },
  {
   "many": "fact_inventory",
   "column": "product_key",
   "one": "dim_products",
   "key": "product_key",
   "active": true,
   "both": false,
   "why": "Stock by product"
  },
  {
   "many": "fact_inventory",
   "column": "month",
   "one": "dim_date",
   "key": "date",
   "active": true,
   "both": false,
   "why": "Stock by month"
  },
  {
   "many": "fact_sales",
   "column": "ship_to_city_key",
   "one": "dim_geo",
   "key": "geo_key",
   "active": false,
   "both": false,
   "why": "bill_to_city_key already links these tables",
   "used": "Nothing yet"
  },
  {
   "many": "fact_order_process",
   "column": "ship_date",
   "one": "dim_date",
   "key": "date",
   "active": false,
   "both": false,
   "why": "order_date already links these tables",
   "used": "Nothing yet"
  },
  {
   "many": "fact_order_process",
   "column": "delivery_date",
   "one": "dim_date",
   "key": "date",
   "active": false,
   "both": false,
   "why": "Same reason",
   "used": "Nothing yet"
  },
  {
   "many": "fact_order_process",
   "column": "invoice_date",
   "one": "dim_date",
   "key": "date",
   "active": false,
   "both": false,
   "why": "Same reason",
   "used": "Nothing yet"
  },
  {
   "many": "fact_order_process",
   "column": "pay_date",
   "one": "dim_date",
   "key": "date",
   "active": false,
   "both": false,
   "why": "Same reason",
   "used": "Nothing yet"
  },
  {
   "many": "fact_campaign",
   "column": "date",
   "one": "dim_date",
   "key": "date",
   "active": false,
   "both": false,
   "why": "A date can already reach this table through dim_campaign",
   "used": "campaign_spend_by_day"
  }
 ],
 "screens": {
  "overview": {
   "placeholder": false
  },
  "customers": {
   "placeholder": false
  },
  "order-to-cash": {
   "placeholder": false
  },
  "campaigns": {
   "placeholder": false
  }
 },
 "clips": [
  "click-to-filter.mp4",
  "page-tour.mp4",
  "year-filter.mp4"
 ]
};
