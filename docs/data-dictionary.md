# Data dictionary

The data is made up. It comes from a course, and a script added some rows. See [data-licence.md](data-licence.md).

The model reads 21 sheets from one Excel workbook. It turns them into 6 dimension tables, 6 fact tables and one table that holds the measures. The two order sheets, `ORDERS_2025` and `ORDERS_2026`, are joined end to end first. Below I call the result "the combined orders".

## `dim_customer`

One row per customer.

**Source:** `CUST_MASTER`, joined to `user_details`, `Address`, `cities` and `customer_contacts`. The test account 9999 is left out.

| Column | Type | Meaning |
|---|---|---|
| `customer_id` | Whole number | Customer number. Key. |
| `customer_name` | Text | Customer name. |
| `segment` | Text | Customer size group. |
| `account_manager` | Text | Person who looks after the customer. |
| `contact_name` | Text | Main contact. |
| `contact_email` | Text | Email of the main contact. Made up. |
| `phone` | Text | Phone number. Made up. |
| `payment_terms` | Text | Agreed time to pay, such as Net 30. |
| `credit_limit` | Whole number | Most the customer may owe. |
| `street` | Text | Street address. |
| `city` | Text | City of the customer. |
| `region` | Text | Region of the customer. This is where the customer is based, not where the order went. |

## `dim_products`

One row per product.

**Source:** `products`, joined to `subcategories`. Codes ELE-901, HOM-902 and ZZZ-000 are left out: two are repeated names with no details, and one is a test product.

| Column | Type | Meaning |
|---|---|---|
| `product_key` | Whole number | Row number made in Power Query. Key. |
| `product_code` | Text | Product code from the source. |
| `product_name` | Text | Product name. The source order lines use the name, not the code. |
| `brand` | Text | Brand. |
| `subcategory` | Text | Product group. |
| `category` | Text | Wider product group. |
| `unit_price` | Decimal number | List price. |
| `primary_supplier` | Text | Main supplier. |

## `dim_order_flags`

One row for each mix of channel, status and priority that appears in the orders.

**Source:** The combined orders, plus a small list of channel names typed into the model.

| Column | Type | Meaning |
|---|---|---|
| `flag_key` | Whole number | Row number made in Power Query. Key. |
| `channel_code` | Whole number | Channel number from the source. |
| `channel_name` | Text | Online Store, Retail Partner, Wholesale or Field Sales. |
| `status` | Text | Order status, such as Delivered. |
| `priority` | Text | Express or Standard. |

## `dim_geo`

One row per city.

**Source:** `cities`.

| Column | Type | Meaning |
|---|---|---|
| `geo_key` | Whole number | Row number made in Power Query. Key. |
| `city` | Text | City. |
| `region` | Text | Region of the city. |

## `dim_campaign`

One row per campaign.

**Source:** `CAMPAIGN_LOG`, with repeats removed.

| Column | Type | Meaning |
|---|---|---|
| `campaign_key` | Whole number | Row number made in Power Query. Key. |
| `campaign_name` | Text | Campaign name. |
| `channel` | Text | Where the campaign ran. |
| `start_date` | Date | First day. |
| `end_date` | Date | Last day. Joined to the date table. |
| `budget` | Whole number | Planned spend for the whole campaign. |

## `dim_date`

One row per day.

**Source:** Made in DAX with `CALENDARAUTO()`, which covers whole years around the dates in the model.

| Column | Type | Meaning |
|---|---|---|
| `date` | Date | The day. Key. |
| `year` | Whole number | Year. |
| `month` | Whole number | Month number. |
| `month_label` | Text | Month and year, such as "Feb 25". Sorted by `month_sort`. |
| `month_sort` | Whole number | Year and month as a number. Hidden. It keeps the labels in order. |
| `month_name` | Text | Short month name, such as "Feb". Sorted by `month`. |

## `fact_sales`

One row per order line.

**Source:** `order_line_items`, joined to the combined orders for dates and keys.

| Column | Type | Meaning |
|---|---|---|
| `line_id` | Text | Order line number. |
| `order_id` | Text | Order number. |
| `product_key` | Whole number | Link to `dim_products`. Blank when the product is no longer on the list. |
| `customer_id` | Whole number | Link to `dim_customer`. |
| `flag_key` | Whole number | Link to `dim_order_flags`. |
| `ship_to_city_key` | Whole number | City the order was sent to. Link to `dim_geo`, not active. |
| `bill_to_city_key` | Whole number | City the bill went to. Link to `dim_geo`. |
| `order_date` | Date | Day of the order. The time of day is removed. |
| `quantity` | Whole number | Units ordered. |
| `unit_price` | Decimal number | Price per unit. |
| `unit_cost` | Decimal number | Cost per unit. |
| `discount_percentage` | Decimal number | Recorded discount, as a fraction. 0.1 means 10%. |
| `line_total` | Decimal number | Quantity times unit price. The discount is not taken off. |

## `fact_order_process`

One row per order, shipment and payment. An order repeats when it has several shipments, or an extra payment on an invoice that was already paid.

**Source:** The combined orders, joined to `shipments`, `INVOICES` and `payments`.

| Column | Type | Meaning |
|---|---|---|
| `order_id` | Text | Order number. |
| `customer_id` | Whole number | Link to `dim_customer`. |
| `invoice_id` | Text | Invoice number. Blank when there is no invoice. |
| `shipment_id` | Text | Shipment number. Blank when nothing was shipped. |
| `payment_id` | Text | Payment number. Blank when nothing was paid. |
| `order_date` | Date | Day of the order. |
| `invoice_date` | Date | Day of the invoice. |
| `ship_date` | Date | Day of the shipment. |
| `pay_date` | Date | Day of the payment. |
| `delivery_date` | Date | Day of the delivery. |
| `order_to_pay_diff` | Whole number | Days from order to delivery. The name is wrong: it does not use the payment date. |

## `fact_sales_target`

One row per month.

**Source:** `sales_targets`.

| Column | Type | Meaning |
|---|---|---|
| `date` | Date | First day of the month. |
| `target_revenue` | Whole number | Sales target for the month. There is no target by region or product. |

## `fact_campaign`

One row per campaign and day.

**Source:** `CAMPAIGN_LOG`.

| Column | Type | Meaning |
|---|---|---|
| `campaign_key` | Whole number | Link to `dim_campaign`. |
| `date` | Date | Day of the activity. |
| `impressions` | Whole number | Times the ads were shown. |
| `clicks` | Whole number | Clicks. |
| `spend` | Decimal number | Money spent that day. |

## `fact_promo_coverage`

One row per campaign and promoted product. It has no numbers.

**Source:** `campaign_skus`, with the list of codes split into rows.

| Column | Type | Meaning |
|---|---|---|
| `campaign_key` | Whole number | Link to `dim_campaign`. |
| `product_key` | Whole number | Link to `dim_products`. |

## `fact_inventory`

One row per product and month.

**Source:** `inventory`, with the month columns turned into rows. The query names the twelve months of 2025, so it does not pick up new months by itself.

| Column | Type | Meaning |
|---|---|---|
| `product_key` | Whole number | Link to `dim_products`. |
| `month` | Date | First day of the month. |
| `units` | Whole number | Units in stock. |

## `_measures`

Holds the measures. It has no data.

**Source:** Made in DAX.

| Column | Type | Meaning |
|---|---|---|
| `Column` | Blank | Empty column. A table needs at least one. |

## Loaded but not used

These sheets have a query, but no table uses them.

| Sheet | What it holds |
|---|---|
| `exchange_rates` | Rates by currency and date. No amount in the model is converted. |
| `invoice_lines` | Invoice amounts by product. |
| `regions` | List of region names. |
| `security` | Which made-up user may see which region. I have not built row-level security yet. |

The workbook also has `dim_order` and `Sheet1`. The model does not read them.
