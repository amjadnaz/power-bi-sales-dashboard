# Sales performance dashboard in Power BI

I built this project to learn Power BI by answering questions a manager would ask. It has a data model, 48 measures and a four-page report.

The data is made up. It comes from a course, and a script added some of the rows.

![The Overview page: sales, target, growth, margin and profit by category](report/screenshots/overview.png)

## The problem

A company keeps its orders, shipments, invoices, payments, targets and campaigns in separate sheets. Nobody can easily see if sales are growing, which orders are stuck, or where the money is made.

## What it shows

| Page | Questions it answers |
|---|---|
| Overview | Are we growing? Are we close to target? Are we making money? |
| Customers and products | Who buys, from where, and which products earn money? |
| Order to cash | How long does it take to get paid, and which orders are stuck? |
| Campaigns | Did campaigns stay on budget and get clicks? |

## What I found

These cover January 2025 to December 2026, with the added rows.

- Total sales: **652,917.29** from 97 orders
- 2026 against 2025: **3.5% lower**, with 2.0% fewer orders and a 1.4% smaller average order
- Profit margin: **36.7%**
- Share of sales from the top five customers: **27.6%**
- Customers who never ordered: **11 of 60**
- Days from order to last payment: **31.8**. The slowest step is waiting for payment, at 20.8 days. Five invoices were overpaid with a second payment, and counting to the first payment gives 29.8 and 18.8 days
- Orders still open: **28**, with **73,193.06** invoiced and not yet paid
- Campaign budget used: **97.3%**

With only 97 orders, the change between the years is not a trend. One large order can move a whole month.

Two limits to keep in mind:

- The targets were made from the sales themselves, so the share of target reached says nothing about performance.
- The data does not link orders to campaigns, so it cannot show that a campaign caused a sale.

## What is in this repo

```
data/original/     the course data, not changed
data/extended/     the same data plus the rows I added
docs/              notes on the data, model, measures and decisions
model/             the data model as text files (TMDL)
report/source/     Python that builds the report file
report/screenshots/  pictures of the report
site/              a one-page site about the project
scripts/           adds the rows and runs the checks
```

Good places to start:

- [The model](docs/model.md): a diagram, and why each link is there
- [The measures](docs/measures.md): all the DAX, with a plain sentence for each
- [The decisions](docs/decisions.md): what I chose and what it cost
- [The data dictionary](docs/data-dictionary.md): every table and column

## Run the checks

You need Python 3 and [uv](https://docs.astral.sh/uv/). Run these from the main folder.

Check the added rows:

```bash
uv run --with pandas --with openpyxl python3 -I scripts/check_extended_data.py
```

Check for private details before you publish your own copy:

```bash
python3 -I scripts/check_no_private_details.py
```

The second check needs a file called `.private-patterns` in the main folder. Git ignores it, so you have to make your own. Put one pattern on each line, such as your company name. The check cannot read words inside pictures.

Compare the Power BI model with the source file:

```bash
python3 -I scripts/compare_with_model.py
```

`docs/expected_values.json` is worked out from the workbook by a script that never reads the model. `docs/model_results.json` holds what the model returned after the refresh on 26 December 2026. The check compares 433 values: headline numbers, both years, filters on region, category, channel and customer, and every breakdown on the report. **Result: 0 different.**

Two things it does on purpose:

- It uses the region where the customer is based, like the report. The model also has a billing city, and sales by billing region are different.
- It skips the top five share when one customer is picked. That measure ignores a filter on the customer name.

## Use the model and the report

**Model:** set the `SourceFile` parameter to the full path of `data/extended/dataset.xlsx`. The steps are in [docs/model.md](docs/model.md#point-it-at-the-data). Microsoft's TMDL library reads these files, but nobody has opened them in Power BI Desktop yet.

**Report:** the script writes a `.pbix` file that connects to a model in the Power BI service. It holds no data. Publish the model first, then copy its id from the web address, after `/datasets/`.

```bash
POWERBI_MODEL_ID=<your model id> python3 report/source/build.py
```

The file lands in `report/build`, which git ignores because the file holds your model id. Some text on the pages is typed in and describes the extended data, so it does not change when the data does. See [the decisions](docs/decisions.md#report).

## Credits

- **Course, dataset and model design:** [Data with Baraa](https://www.youtube.com/watch?v=0A2k62YEbfI). I found no licence for the dataset. See [docs/data-licence.md](docs/data-licence.md).
- **This project:** I designed and built most of this project myself, with some help from AI along the way.
