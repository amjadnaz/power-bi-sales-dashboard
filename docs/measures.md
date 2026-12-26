# Measures

The model has 48 measures. All of them sit in the `_measures` table.

The dashboard's extra measures sit in four display folders. See [decisions.md](decisions.md) for the reasons behind the harder ones.

This page shows the DAX from [`_measures.tmdl`](../model/SalesPerformance.SemanticModel/definition/tables/_measures.tmdl). If the two ever differ, the model file is right.

## Core measures

### `total_sales`

Sales value of all order lines in view.

```dax
total_sales =
SUM(fact_sales[line_total])
```

### `total_orders`

How many different orders are in view.

```dax
total_orders =
DISTINCTCOUNT(fact_sales[order_id])
```

### `base_total_customers`

How many customers are on the list, whether they ordered or not.

```dax
base_total_customers =
DISTINCTCOUNT(dim_customer[customer_id])
```

### `avg_days_to_deliver`

Average days from order to delivery, counted per row. An order with split shipments counts more than once. `days_order_to_delivery` fixes that.

```dax
avg_days_to_deliver =
AVERAGE(fact_order_process[order_to_pay_diff])
```

### `total_cost`

Quantity times unit cost, worked out line by line and then added up.

```dax
total_cost =
SUMX(fact_sales, fact_sales[quantity] * fact_sales[unit_cost])
```

### `total_profit`

Sales minus cost.

```dax
total_profit =
[total_sales] - [total_cost]
```

### `margin_pct`

Profit as a share of sales.

```dax
margin_pct =
DIVIDE( [total_profit], [total_sales])
```

### `avg_order_value`

Sales divided by the number of orders.

```dax
avg_order_value =
DIVIDE([total_sales], [total_orders])
```

### `discount_amount`

What the recorded discounts are worth. Sales do not take them off.

```dax
discount_amount =
SUMX(fact_sales, fact_sales[discount_percentage] * (fact_sales[quantity] * fact_sales[unit_price]))
```

### `total_target`

Sales target for the months in view.

```dax
total_target =
SUM(fact_sales_target[target_revenue])
```

### `target_gap`

Sales minus target. Negative means short of the target.

```dax
target_gap =
[total_sales] - [total_target]
```

### `target_pct`

Sales as a share of target.

```dax
target_pct =
DIVIDE([total_sales] , [total_target])
```

### `sales_ytd`

Running total of sales from 1 January.

```dax
sales_ytd =
TOTALYTD([total_sales],dim_date[date])
```

### `sales_last_year`

Sales in the same dates one year earlier.

```dax
sales_last_year =
CALCULATE([total_sales], SAMEPERIODLASTYEAR(dim_date[date]))
```

### `growth_pct`

Growth against the same dates one year earlier. Read it with care when a year has missing months.

```dax
growth_pct =
DIVIDE(([total_sales] - [sales_last_year]), [sales_last_year] )
```

## Customers

### `sales_share`

This row as a share of all customers' sales.

```dax
sales_share =
DIVIDE( [total_sales], CALCULATE( [total_sales], ALL( dim_customer ) ) )
```

### `active_customers`

Customers with at least one order in the period shown.

```dax
active_customers =
DISTINCTCOUNT( fact_sales[customer_id] )
```

### `inactive_customers`

Customers on the list with no orders in the period shown.

```dax
inactive_customers =
[base_total_customers] - [active_customers]
```

### `customer_rank`

Place by sales, where 1 is the biggest. Blank when the customer has no sales.

```dax
customer_rank =
IF( NOT ISBLANK( [total_sales] ), RANKX( ALL( dim_customer[customer_name] ), [total_sales] ) )
```

### `top5_share`

Share of sales from the five biggest customers, within whatever region or year is in view.

```dax
top5_share =
VAR top5 =
    TOPN( 5, ALL( dim_customer[customer_name] ), [total_sales] )
RETURN
    DIVIDE( CALCULATE( [total_sales], top5 ), CALCULATE( [total_sales], ALL( dim_customer[customer_name] ) ) )
```

## Like for like

These compare the same stretch of two years. They expect data that covers more than one year and no more than two. With more than two years, the two periods would overlap and the result would be wrong.

### `lfl_sales`

Sales in the later year, from the first month that can be compared up to the last order.

```dax
lfl_sales =
VAR first_order = CALCULATE( MIN( fact_sales[order_date] ), REMOVEFILTERS() )
VAR last_order = CALCULATE( MAX( fact_sales[order_date] ), REMOVEFILTERS() )
VAR period_start = EDATE( EOMONTH( first_order, -1 ) + 1, 12 )
RETURN
    CALCULATE( [total_sales], DATESBETWEEN( dim_date[date], period_start, EOMONTH( last_order, 0 ) ) )
```

### `lfl_sales_prev`

Sales over the same dates, one year earlier.

```dax
lfl_sales_prev =
VAR first_order = CALCULATE( MIN( fact_sales[order_date] ), REMOVEFILTERS() )
VAR last_order = CALCULATE( MAX( fact_sales[order_date] ), REMOVEFILTERS() )
VAR period_start = EOMONTH( first_order, -1 ) + 1
RETURN
    CALCULATE( [total_sales], DATESBETWEEN( dim_date[date], period_start, EOMONTH( last_order, -12 ) ) )
```

### `lfl_growth_pct`

Sales growth over the same dates of both years.

```dax
lfl_growth_pct =
DIVIDE( [lfl_sales] - [lfl_sales_prev], [lfl_sales_prev] )
```

### `lfl_orders_growth`

Growth in the number of orders over the same dates.

```dax
lfl_orders_growth =
VAR first_order = CALCULATE( MIN( fact_sales[order_date] ), REMOVEFILTERS() )
VAR last_order = CALCULATE( MAX( fact_sales[order_date] ), REMOVEFILTERS() )
VAR period_start = EOMONTH( first_order, -1 ) + 1
VAR this_year =
    CALCULATE( [total_orders], DATESBETWEEN( dim_date[date], EDATE( period_start, 12 ), EOMONTH( last_order, 0 ) ) )
VAR last_year =
    CALCULATE( [total_orders], DATESBETWEEN( dim_date[date], period_start, EOMONTH( last_order, -12 ) ) )
RETURN
    DIVIDE( this_year - last_year, last_year )
```

### `lfl_order_value_growth`

Growth in the average order value over the same dates.

```dax
lfl_order_value_growth =
DIVIDE( 1 + [lfl_growth_pct], 1 + [lfl_orders_growth] ) - 1
```

### `sales_ytd_to_date`

Running total that stops at the last order, so the line does not run on into empty months.

```dax
sales_ytd_to_date =
VAR last_order = CALCULATE( MAX( fact_sales[order_date] ), REMOVEFILTERS() )
VAR first_order = CALCULATE( MIN( fact_sales[order_date] ), REMOVEFILTERS() )
RETURN
    IF(
        MIN( dim_date[date] ) <= last_order && MAX( dim_date[date] ) >= first_order,
        [sales_ytd]
    )
```

## Order to cash

An order can have several rows in `fact_order_process`, because an order can have several shipments or an extra payment. These measures count each order once.

### `data_as_of`

The latest payment or delivery date in the order data. Waiting times count to this date, not to today.

```dax
data_as_of =
CALCULATE(
    MAX( MAX( fact_order_process[pay_date] ), MAX( fact_order_process[delivery_date] ) ),
    REMOVEFILTERS()
)
```

### `days_to_ship`

Order to first shipment. Counts each order once.

```dax
days_to_ship =
AVERAGEX(
    VALUES( fact_order_process[order_id] ),
    VAR step_start = CALCULATE( MIN( fact_order_process[order_date] ) )
    VAR step_end = CALCULATE( MIN( fact_order_process[ship_date] ) )
    RETURN
        IF( NOT ISBLANK( step_start ) && NOT ISBLANK( step_end ), INT( step_end - step_start ) )
)
```

### `days_to_deliver`

First shipment to last delivery. Counts each order once.

```dax
days_to_deliver =
AVERAGEX(
    VALUES( fact_order_process[order_id] ),
    VAR step_start = CALCULATE( MIN( fact_order_process[ship_date] ) )
    VAR step_end = CALCULATE( MAX( fact_order_process[delivery_date] ) )
    RETURN
        IF( NOT ISBLANK( step_start ) && NOT ISBLANK( step_end ), INT( step_end - step_start ) )
)
```

### `days_to_invoice`

Last delivery to invoice. Counts each order once.

```dax
days_to_invoice =
AVERAGEX(
    VALUES( fact_order_process[order_id] ),
    VAR step_start = CALCULATE( MAX( fact_order_process[delivery_date] ) )
    VAR step_end = CALCULATE( MIN( fact_order_process[invoice_date] ) )
    RETURN
        IF( NOT ISBLANK( step_start ) && NOT ISBLANK( step_end ), INT( step_end - step_start ) )
)
```

### `days_to_pay`

Invoice to last payment. Counts each order once.

```dax
days_to_pay =
AVERAGEX(
    VALUES( fact_order_process[order_id] ),
    VAR step_start = CALCULATE( MIN( fact_order_process[invoice_date] ) )
    VAR step_end = CALCULATE( MAX( fact_order_process[pay_date] ) )
    RETURN
        IF( NOT ISBLANK( step_start ) && NOT ISBLANK( step_end ), INT( step_end - step_start ) )
)
```

### `days_order_to_cash`

Order to last payment. Counts each order once.

```dax
days_order_to_cash =
AVERAGEX(
    VALUES( fact_order_process[order_id] ),
    VAR step_start = CALCULATE( MIN( fact_order_process[order_date] ) )
    VAR step_end = CALCULATE( MAX( fact_order_process[pay_date] ) )
    RETURN
        IF( NOT ISBLANK( step_start ) && NOT ISBLANK( step_end ), INT( step_end - step_start ) )
)
```

### `days_order_to_delivery`

Order to last delivery. Counts each order once.

```dax
days_order_to_delivery =
AVERAGEX(
    VALUES( fact_order_process[order_id] ),
    VAR step_start = CALCULATE( MIN( fact_order_process[order_date] ) )
    VAR step_end = CALCULATE( MAX( fact_order_process[delivery_date] ) )
    RETURN
        IF( NOT ISBLANK( step_start ) && NOT ISBLANK( step_end ), INT( step_end - step_start ) )
)
```

### `order_stage`

Where this order is stuck. Blank when it is paid, or when more than one order is in view.

```dax
order_stage =
IF(
    HASONEVALUE( fact_order_process[order_id] ),
    SWITCH(
        TRUE(),
        ISBLANK( MAX( fact_order_process[ship_date] ) ), "Not shipped",
        ISBLANK( MAX( fact_order_process[delivery_date] ) ), "Not delivered",
        ISBLANK( MAX( fact_order_process[pay_date] ) ), "Not paid"
    )
)
```

### `orders_not_shipped`

Orders with no shipment.

```dax
orders_not_shipped =
COUNTROWS( FILTER( VALUES( fact_order_process[order_id] ), [order_stage] = "Not shipped" ) ) + 0
```

### `orders_not_delivered`

Orders shipped with no delivery date.

```dax
orders_not_delivered =
COUNTROWS( FILTER( VALUES( fact_order_process[order_id] ), [order_stage] = "Not delivered" ) ) + 0
```

### `orders_not_paid`

Orders that were delivered and have no payment.

```dax
orders_not_paid =
COUNTROWS( FILTER( VALUES( fact_order_process[order_id] ), [order_stage] = "Not paid" ) ) + 0
```

### `order_value`

Sales value of the orders in view on the order process table.

```dax
order_value =
CALCULATE( [total_sales], TREATAS( VALUES( fact_order_process[order_id] ), fact_sales[order_id] ) )
```

### `unpaid_value`

Sales value of the orders that were delivered and have no payment.

```dax
unpaid_value =
SUMX( FILTER( VALUES( fact_order_process[order_id] ), [order_stage] = "Not paid" ), [order_value] )
```

### `days_waiting`

Days from the order to the latest date in the data, for stuck orders only.

```dax
days_waiting =
IF(
    NOT ISBLANK( [order_stage] ),
    INT( [data_as_of] - MIN( fact_order_process[order_date] ) )
)
```

## Campaigns

### `campaign_budget`

Planned spend. The budget is stored once per campaign.

```dax
campaign_budget =
SUM( dim_campaign[budget] )
```

### `campaign_spend`

Money spent on campaigns.

```dax
campaign_spend =
SUM( fact_campaign[spend] )
```

### `campaign_spend_by_day`

Spend on the day it happened, not on the campaign end date.

```dax
campaign_spend_by_day =
CALCULATE(
    [campaign_spend],
    USERELATIONSHIP( fact_campaign[date], dim_date[date] ),
    CROSSFILTER( dim_campaign[end_date], dim_date[date], NONE )
)
```

### `budget_used_pct`

Spend as a share of budget.

```dax
budget_used_pct =
DIVIDE( [campaign_spend], [campaign_budget] )
```

### `budget_left`

Budget minus spend. Negative means overspent.

```dax
budget_left =
[campaign_budget] - [campaign_spend]
```

### `campaign_clicks`

How many clicks the campaigns got.

```dax
campaign_clicks =
SUM( fact_campaign[clicks] )
```

### `cost_per_click`

Spend divided by clicks.

```dax
cost_per_click =
DIVIDE( [campaign_spend], [campaign_clicks] )
```

### `click_rate`

Clicks divided by the number of times the ads were shown.

```dax
click_rate =
DIVIDE( [campaign_clicks], SUM( fact_campaign[impressions] ) )
```
