"""Create the monthly report.

Example:
    python make_report.py --month 2011-11 --input data/raw/online_retail_II.xlsx
"""
import argparse
from pathlib import Path

from report.clean import clean
from report.dashboard import write_dashboard
from report.excel import write_report
from report.kpis import (monthly_kpis, shift_month, top_cancel_customers,
                         top_products)
from report.load import load_raw
from report.variance import price_volume_mix


def money(value):
    """£1,000 or -£1,000."""
    return f"{'-' if value < 0 else ''}£{abs(value):,.0f}"


def comments_for(month, months, variance, last_date):
    text = []
    if variance:
        change = variance["end"] - variance["start"]
        effects = {"price": variance["price"], "volume": variance["volume"],
                   "product mix": variance["mix"], "new products": variance["new"],
                   "lost products": variance["lost"]}
        biggest = max(effects, key=lambda k: abs(effects[k]))
        text.append(f"Gross sales changed by {money(change)} compared with the previous "
                    f"month. Largest effect: {biggest} ({money(effects[biggest])}).")
    else:
        text.append("No previous month in the data, so no variance analysis.")
    rate = months.loc[month, "cancel_rate"]
    action = ("Check the largest cancelled orders first." if rate > 0.05
              else "No special action needed.")
    text.append(f"Cancellation rate: {rate:.1%} of gross sales. {action}")
    if month == last_date.strftime("%Y-%m") and not last_date.is_month_end:
        text.append(f"Warning: the data ends on {last_date:%d.%m.%Y}, so this month "
                    "is incomplete and should not be compared with full months.")
    return text


def main():
    ap = argparse.ArgumentParser(description="Create the monthly sales report.")
    ap.add_argument("--month", required=True, help="for example 2011-11")
    ap.add_argument("--input", default="data/raw/online_retail_II.xlsx")
    ap.add_argument("--out", default="reports")
    args = ap.parse_args()

    if not Path(args.input).exists():
        raise SystemExit(f"File not found: {args.input}")

    raw = load_raw(args.input)
    sales, cancels, quality = clean(raw)
    months = monthly_kpis(sales, cancels)
    if args.month not in months.index:
        raise SystemExit(f"No sales for {args.month}. Available: "
                         f"{months.index[0]} to {months.index[-1]}")

    old_month = shift_month(args.month, -1)
    variance = (price_volume_mix(sales, old_month, args.month)
                if old_month in months.index else None)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"report_{args.month}.xlsx"
    comments = comments_for(args.month, months, variance, raw["InvoiceDate"].max())
    products = top_products(sales, args.month)
    write_report(
        path, args.month, months, variance, old_month,
        comments,
        products,
        top_products(cancels, args.month),
        top_cancel_customers(cancels, args.month),
        quality,
    )
    print(f"Report created: {path}")

    dashboard = out / f"dashboard_{args.month}.html"
    write_dashboard(dashboard, args.month, sales, months, variance, comments, products)
    print(f"Dashboard created: {dashboard}")


if __name__ == "__main__":
    main()
