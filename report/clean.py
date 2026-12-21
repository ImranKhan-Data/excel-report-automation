"""Clean the data and write down every rule in a data quality log."""
import pandas as pd


def clean(df):
    """Return (sales, cancellations, quality_log)."""
    log = []

    def note(check, rows, action):
        log.append({"Check": check, "Rows": int(rows), "Action": action})

    note("Rows in raw file", len(df), "Start")

    dup = df.duplicated()
    note("Exact duplicate rows", dup.sum(), "Removed")
    df = df[~dup].copy()

    df["Invoice"] = df["Invoice"].astype(str).str.strip()
    df["StockCode"] = df["StockCode"].astype(str).str.strip().str.upper()

    # Real products start with 5 digits. Postage, fees and manual
    # bookings (POST, DOT, M, ...) are not product sales.
    product = df["StockCode"].str.match(r"^\d{5}")
    note("Non-product codes (postage, fees, manual)", (~product).sum(), "Removed")
    df = df[product]

    bad_price = ~(df["Price"] > 0)
    note("Price zero, negative or empty", bad_price.sum(), "Removed")
    df = df[~bad_price]

    cancelled = df["Invoice"].str.startswith("C")
    other_negative = ~cancelled & (df["Quantity"] <= 0)
    note("Negative quantity without cancellation invoice", other_negative.sum(), "Removed")
    note("Cancellation lines", cancelled.sum(), "Reported separately")
    note("Missing customer ID", df["Customer ID"].isna().sum(), "Kept in revenue")

    df = df.assign(Value=df["Quantity"] * df["Price"],
                   Month=df["InvoiceDate"].dt.strftime("%Y-%m"))
    sales = df[~cancelled & (df["Quantity"] > 0)].copy()
    cancels = df[cancelled & (df["Quantity"] < 0)].copy()
    cancels["Value"] = -cancels["Value"]
    note("Clean sales lines", len(sales), "Used for KPIs")
    return sales, cancels, pd.DataFrame(log)
