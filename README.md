# Automated Sales Variance Reporting

One command turns a raw sales export into a formatted monthly Excel report that
shows what changed and why.

## Problem
Monthly sales reports are often built by hand. This takes time, and a total such
as "sales fell" does not say why.

## What the report contains
- Summary: KPIs, change from last month, target vs actual, short comments
- Trend: monthly figures with Excel formulas and a chart
- Variance: price, volume, mix, new and lost products (waterfall chart)
- Top products, cancelled products, customers with cancellations
- Data quality: what each cleaning rule found

## Example result (November 2011)
- Gross sales £1,452,113, up 31.6 % on October
- Change of £348,802: volume £227,265, price £81,710, mix £35,780, new minus lost products about £4,000
- Cancellation rate 1.7 % (October: 3.8 %)
- Net sales £37,056 below the assumed target

The same command also creates an HTML dashboard (one small file, no libraries, works offline):

![Dashboard](docs/screenshots/0_dashboard.png)

Excel screenshots (rendered with LibreOffice):

![Summary](docs/screenshots/1_summary.png)
![Trend](docs/screenshots/2_trend.png)
![Variance](docs/screenshots/3_variance.png)
![Data quality](docs/screenshots/4_data_quality.png)

## Limits
- Old UK data, so the results say nothing about today's market
- Exact duplicate rows are removed, although a few could be real repeated lines
- The variance figures are calculated in Python, not with Excel formulas

## Data
[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii),
UCI Machine Learning Repository, CC BY 4.0. A UK online shop, 2009 to 2011,
amounts in GBP. The raw file is not included in this repository.

## Run
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python make_report.py --month 2011-11
```
Put `online_retail_II.xlsx` into `data/raw/` first.

## Definitions and assumptions
- Gross sales: product lines with positive quantity, without cancellation invoices
- Net sales: gross sales minus cancellations booked in the same month
- Variance analysis compares gross sales with the previous month
- Target: same month last year + 5 % (my own assumption, not company data)
- Data ends on 9 December 2011, so that month is incomplete

## Automation
GitHub Actions runs the tests on every push and once a month, and builds a report
from a small made-up sample file.

## Built with
Python, pandas, openpyxl, pytest, GitHub Actions. Built with AI assistance.
