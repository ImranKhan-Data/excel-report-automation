"""Create a small MADE-UP sales file for tests and the automatic GitHub run.
It is not real data. Results from it mean nothing."""
import random
from datetime import datetime

import pandas as pd

random.seed(1)
products = [(f"{10000 + i}", f"SAMPLE ITEM {i}", random.randint(1, 20)) for i in range(30)]
rows, invoice = [], 500000
for year, month in [(2010, m) for m in range(10, 13)] + [(2011, m) for m in range(1, 13)]:
    for _ in range(60):
        invoice += 1
        cancel = random.random() < 0.05
        when = datetime(year, month, random.randint(1, 28), 12)
        customer = random.choice([None, 12001, 12002, 12003, 12004])
        for code, name, price in random.sample(products, 3):
            qty = random.randint(1, 12)
            rows.append([("C" if cancel else "") + str(invoice), code, name,
                         -qty if cancel else qty, when, price, customer, "Sample"])

pd.DataFrame(rows, columns=["Invoice", "StockCode", "Description", "Quantity",
                            "InvoiceDate", "Price", "Customer ID", "Country"]
             ).to_csv("data/sample/sample_sales.csv", index=False)
print("Wrote data/sample/sample_sales.csv")
