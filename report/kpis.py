"""Monthly KPIs, top lists and the target."""
import pandas as pd

TARGET_GROWTH = 0.05  # our own assumption: same month last year + 5 %


def shift_month(month, n):
    return str(pd.Period(month, freq="M") + n)


def monthly_kpis(sales, cancels):
    m = sales.groupby("Month").agg(
        gross=("Value", "sum"),
        orders=("Invoice", "nunique"),
        units=("Quantity", "sum"),
        customers=("Customer ID", "nunique"),
    )
    m["cancelled"] = cancels.groupby("Month")["Value"].sum()
    m["cancelled"] = m["cancelled"].fillna(0)
    m["net"] = m["gross"] - m["cancelled"]
    m["aov"] = m["gross"] / m["orders"]
    m["cancel_rate"] = m["cancelled"] / m["gross"]
    previous_year = [shift_month(x, -12) for x in m.index]
    m["target"] = m["net"].reindex(previous_year).to_numpy() * (1 + TARGET_GROWTH)
    return m.sort_index()


def top_products(frame, month, n=10):
    f = frame[frame["Month"] == month]
    out = f.groupby("StockCode").agg(
        Description=("Description", "first"),
        Units=("Quantity", "sum"),
        Value=("Value", "sum"),
    )
    out["Units"] = out["Units"].abs()
    return out.nlargest(n, "Value").reset_index()


def top_cancel_customers(cancels, month, n=10):
    f = cancels[cancels["Month"] == month]
    f = f.assign(Customer=f["Customer ID"].map(
        lambda v: "unknown" if pd.isna(v) else str(int(float(v)))))
    out = f.groupby("Customer").agg(Invoices=("Invoice", "nunique"),
                                    Value=("Value", "sum"))
    return out.nlargest(n, "Value").reset_index()
