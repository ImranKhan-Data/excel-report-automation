"""Read the raw sales export (Excel or CSV) into one table."""
from pathlib import Path

import pandas as pd

# The dataset page and the file use slightly different column names.
RENAME = {
    "InvoiceNo": "Invoice",
    "UnitPrice": "Price",
    "CustomerID": "Customer ID",
}
NEEDED = ["Invoice", "StockCode", "Description", "Quantity",
          "InvoiceDate", "Price", "Customer ID", "Country"]
TEXT = {"Invoice": str, "InvoiceNo": str, "StockCode": str}


def load_raw(path, cache_dir="data/processed"):
    """Load the file. Large Excel files are cached as CSV for faster reruns."""
    path = Path(path)
    cache = Path(cache_dir) / (path.stem + ".csv.gz")
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path, dtype=TEXT)
    elif cache.exists() and cache.stat().st_mtime > path.stat().st_mtime:
        df = pd.read_csv(cache, dtype=TEXT)
    else:
        print("Reading Excel (the first time can take a few minutes)...")
        sheets = pd.read_excel(path, sheet_name=None, dtype=TEXT)
        df = pd.concat(sheets.values(), ignore_index=True)
        cache.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(cache, index=False)

    df = df.rename(columns=RENAME)
    missing = [c for c in NEEDED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in {path.name}: {missing}")
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    return df[NEEDED]
