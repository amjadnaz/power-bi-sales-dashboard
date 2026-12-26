# The model

It is a star schema. Tables of events (facts) are linked to tables that describe them (dimensions). In the diagram, dimensions have square corners and facts have round ones. The design follows the course by Data with Baraa.

```mermaid
flowchart LR
    dim_customer[dim_customer]
    dim_products[dim_products]
    dim_order_flags[dim_order_flags]
    dim_geo[dim_geo]
    dim_campaign[dim_campaign]
    dim_date[dim_date]

    fact_sales([fact_sales])
    fact_order_process([fact_order_process])
    fact_sales_target([fact_sales_target])
    fact_campaign([fact_campaign])
    fact_promo_coverage([fact_promo_coverage])
    fact_inventory([fact_inventory])

    dim_customer -->|customer_id| fact_sales
    dim_products -->|product_key| fact_sales
    dim_order_flags -->|flag_key| fact_sales
    dim_geo -->|bill_to_city_key| fact_sales
    dim_geo -.->|ship_to_city_key| fact_sales
    dim_date -->|order_date| fact_sales

    dim_customer -->|customer_id| fact_order_process
    dim_date -->|order_date| fact_order_process
    dim_date -.->|ship, delivery, invoice, pay dates| fact_order_process

    dim_date <-->|date, one to one| fact_sales_target
    dim_date <-->|end_date, one to one| dim_campaign
    dim_campaign -->|campaign_key| fact_campaign
    dim_date <-.->|date, one to one| fact_campaign

    dim_campaign -->|campaign_key| fact_promo_coverage
    dim_products -->|product_key| fact_promo_coverage
    dim_products -->|product_key| fact_inventory
    dim_date -->|month| fact_inventory
```

A solid line is active. A dotted line is not active. The arrow shows the way a filter travels.

## Active relationships

| From | To | Filter direction | Why |
|---|---|---|---|
| `fact_sales.customer_id` | `dim_customer.customer_id` | One way | Sales by customer, segment and region |
| `fact_sales.product_key` | `dim_products.product_key` | One way | Sales by product and category |
| `fact_sales.flag_key` | `dim_order_flags.flag_key` | One way | Sales by channel, status and priority |
| `fact_sales.bill_to_city_key` | `dim_geo.geo_key` | One way | Sales by billing city |
| `fact_sales.order_date` | `dim_date.date` | One way | Sales by order date |
| `fact_order_process.customer_id` | `dim_customer.customer_id` | One way | Shows whose order is stuck |
| `fact_order_process.order_date` | `dim_date.date` | One way | Groups waiting times by the month of the order |
| `fact_sales_target.date` | `dim_date.date` | Both ways | One target per month. One-to-one links in Power BI always filter both ways |
| `dim_campaign.end_date` | `dim_date.date` | Both ways | Places a campaign on the day it ended. Also one-to-one |
| `fact_campaign.campaign_key` | `dim_campaign.campaign_key` | One way | Spend and clicks by campaign |
| `fact_promo_coverage.campaign_key` | `dim_campaign.campaign_key` | One way | Which products a campaign promoted |
| `fact_promo_coverage.product_key` | `dim_products.product_key` | One way | Which campaigns promoted a product |
| `fact_inventory.product_key` | `dim_products.product_key` | One way | Stock by product |
| `fact_inventory.month` | `dim_date.date` | One way | Stock by month |

## Relationships that are not active

Power BI allows one active path between two tables. The others wait until a measure asks for them with `USERELATIONSHIP`.

| From | To | Why it is not active | Used by |
|---|---|---|---|
| `fact_sales.ship_to_city_key` | `dim_geo.geo_key` | `bill_to_city_key` already links these tables | Nothing yet |
| `fact_order_process.ship_date` | `dim_date.date` | `order_date` already links these tables | Nothing yet |
| `fact_order_process.delivery_date` | `dim_date.date` | Same reason | Nothing yet |
| `fact_order_process.invoice_date` | `dim_date.date` | Same reason | Nothing yet |
| `fact_order_process.pay_date` | `dim_date.date` | Same reason | Nothing yet |
| `fact_campaign.date` | `dim_date.date` | A date can already reach this table through `dim_campaign` | `campaign_spend_by_day` |

## Things to know

- **Three one-to-one links need unique dates.** They are `fact_sales_target.date`, `dim_campaign.end_date` and `fact_campaign.date`. If two campaigns end on the same day, or run on the same day, the refresh should fail. The safer design is many-to-one. I have not changed it yet.
- **Targets have no region, customer or product.** Splitting a target by any of those repeats the full target on every row.
- **Orders are not linked to campaigns.** The data cannot show that a campaign caused a sale.
- **`dim_date` is not marked as a date table.** The date measures work because the links use a real date column.

## The files

The model is in [`model/SalesPerformance.SemanticModel`](../model/SalesPerformance.SemanticModel). It is plain text in a format called TMDL.

| File | What it holds |
|---|---|
| `definition/tables/*.tmdl` | One file per table, with its columns, measures and Power Query steps |
| `definition/relationships.tmdl` | The 20 relationships |
| `definition/expressions.tmdl` | The `SourceFile` parameter and the queries that read the workbook |
| `definition/model.tmdl` | Model settings and the list of tables |
| `definition/database.tmdl` | Compatibility level |
| `definition.pbism` | Marks the folder as a semantic model |

## Point it at the data

Every query that opens the workbook reads one parameter, `SourceFile`. It has to be the full path to the workbook on your computer. A relative path will not work.

1. Open `definition/expressions.tmdl`.
2. On the `expression SourceFile` line, replace the example path with your own. For example: `C:\Users\you\power-bi-sales-dashboard\data\extended\dataset.xlsx`
3. Save the file, load the model and refresh.

If the model is already open in Power BI Desktop, use **Transform data > Edit parameters** instead. In the Power BI service, a file on your computer needs a data gateway.

## What has been tested

- Microsoft's TMDL library reads the folder without errors. I also used it to compare this copy with my working model. The differences were the ones listed below.
- **Nobody has opened this folder in Power BI Desktop, or refreshed it from the `SourceFile` parameter.** It follows the layout of a Power BI project (PBIP), but I cannot promise that it opens.
- There is no `.pbip` file, because that needs a report folder as well.
- The compatibility level, 1600, is my choice. The export I started from did not state one.

What I changed from my working model:

- The file location became the `SourceFile` parameter.
- I removed the hidden date tables that Power BI makes by itself, and turned that setting off. No measure or chart uses them.
- I removed internal ids and gave the relationships readable names. Power BI makes new ids when it needs them.
- I reworded a few measure descriptions. The DAX is the same.
