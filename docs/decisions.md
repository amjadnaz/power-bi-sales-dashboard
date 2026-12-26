# Decisions

The main choices, and what each one costs.

## Data

**I added rows with a script.** The original data has four months with no orders, so its two years cannot be compared fairly. [`scripts/extend_data.py`](../scripts/extend_data.py) fills those months. The cost is that part of the data comes from my script and not from the course. The original file stays in `data/original`, and every added row is listed in `data/extended/added_rows.csv`.

**The targets are not a real test.** In the original data, every monthly target is that month's sales plus 5%, rounded to the nearest thousand. So the share of target reached is close to 95% by design. The chart shows how I would build it. It says nothing about how a business did.

**I left discounts out of sales.** `line_total` is quantity times unit price, even when a line has a discount. I kept sales as the source records them and show the discounts in their own measure, `discount_amount`. In a real job I would ask which number the business uses.

**I removed test records.** One test customer and one test product are left out. So are two product rows that repeat a name and have no details. Without this, joining on the product name would double some order lines.

**I kept sales of old products.** A few order lines name products that are no longer on the list. They count in total sales but have no category. The category chart hides them, so its bars do not add up to the total.

## Model

**A star schema.** Short, clear paths from each dimension to each fact. The cost is more steps in Power Query.

**One order process table.** `fact_order_process` holds the order, shipment, invoice and payment dates side by side. That makes waiting times easy to work out. The cost is that split shipments and extra payments repeat an order, so a plain average counts some orders twice.

**Dates without a time.** Order dates carried a time of day, so they did not match the date table and sales landed on a blank month. I changed the column to a date in Power Query.

**One date table.** I turned off the hidden date tables in this copy. Every chart uses `dim_date`.

**One file parameter.** Every query that opens the workbook reads `SourceFile`. The cost is that you must type a full path before the first refresh.

## Measures

**Same dates in both years.** `growth_pct` compares whatever dates are in view, which misleads when a year has missing months. The `lfl_` measures compare the same dates in both years, up to the last order. They ignore the year filter on purpose. They only work with more than one year of data and no more than two.

**Each order counts once.** The waiting time measures take one value per order and then average. The first version, `avg_days_to_deliver`, averages rows. I kept it to show the difference.

**Payment time runs to the last payment.** Five invoices were paid in full and then paid again for half the amount. Counting to the first payment would take two days off the average, from 31.8 to 29.8.

**Waiting time stops where the data stops.** `days_waiting` counts to the latest payment or delivery date in the data, not to today. Otherwise the numbers would grow every day while nothing changed.

**Campaign spend on the day it happened.** The active link puts all of a campaign's spend on its end date. `campaign_spend_by_day` switches to the real day and turns the other link off.

**The top five follow the filters.** `top5_share` finds the five biggest customers in the region or year in view, and divides by sales in that same view.

**One name is wrong.** `order_to_pay_diff` measures order to delivery, not payment. I left the name alone so that this copy matches my working model.

## Report

**Python builds the report file.** The scripts in `report/source` write the page layout, so I can review and repeat every change. The cost is that they use a file format Microsoft does not support for hand editing. An update to Power BI could break them.

**The notes on each page are typed in.** The boxes called "What the full data says", some card subtitles and one chart axis hold fixed text and numbers. They do not follow the filters or the data. They describe the extended data, and each page says so. If the data changes, update them in `report/source/build.py`.

**No target by region.** Targets have no region, so no page shows one.
