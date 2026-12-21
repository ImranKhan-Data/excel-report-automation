"""Price, volume and mix analysis (Preis-, Mengen- und Mixabweichung).

For products sold in both months:
    price  = sum((p1 - p0) * q1)
    volume = (Q1 - Q0) * P0            P0 = old average price per unit
    mix    = sum(q1 * p0) - Q1 * P0
Products sold in only one month are shown as "new" or "lost".
The five effects add up exactly to the revenue change.
"""
import pandas as pd


def price_volume_mix(sales, old_month, new_month):
    def per_product(month):
        g = sales[sales["Month"] == month].groupby("StockCode")
        return g[["Quantity", "Value"]].sum()

    old, new = per_product(old_month), per_product(new_month)
    if old.empty or new.empty:
        raise ValueError(f"No sales in {old_month} or {new_month}")

    both = old.join(new, how="inner", lsuffix="0", rsuffix="1")
    q0, q1 = both["Quantity0"], both["Quantity1"]
    p0, p1 = both["Value0"] / q0, both["Value1"] / q1
    avg_p0 = both["Value0"].sum() / q0.sum() if len(both) else 0.0

    return {
        "start": float(old["Value"].sum()),
        "price": float(((p1 - p0) * q1).sum()),
        "volume": float((q1.sum() - q0.sum()) * avg_p0),
        "mix": float((q1 * p0).sum() - q1.sum() * avg_p0),
        "new": float(new.loc[~new.index.isin(old.index), "Value"].sum()),
        "lost": float(-old.loc[~old.index.isin(new.index), "Value"].sum()),
        "end": float(new["Value"].sum()),
    }
