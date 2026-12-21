import pandas as pd
import pytest

from report.clean import clean
from report.variance import price_volume_mix


def frame(rows):
    return pd.DataFrame(rows, columns=["Month", "StockCode", "Quantity", "Value"])


def test_price_volume_mix_by_hand():
    # Old: A 10 x 2 = 20, B 10 x 4 = 40. New: A 5 x 3 = 15, B 20 x 4 = 80.
    sales = frame([["2011-01", "A", 10, 20], ["2011-01", "B", 10, 40],
                   ["2011-02", "A", 5, 15], ["2011-02", "B", 20, 80]])
    v = price_volume_mix(sales, "2011-01", "2011-02")
    assert v["price"] == pytest.approx(5)    # (3-2)*5
    assert v["volume"] == pytest.approx(15)  # (25-20)*3
    assert v["mix"] == pytest.approx(15)     # 90 - 25*3
    assert v["start"] + v["price"] + v["volume"] + v["mix"] == pytest.approx(v["end"])


def test_new_and_lost_products():
    sales = frame([["2011-01", "A", 1, 10], ["2011-02", "B", 1, 7]])
    v = price_volume_mix(sales, "2011-01", "2011-02")
    assert (v["new"], v["lost"]) == (7, -10)


def test_cleaning_rules():
    cols = ["Invoice", "StockCode", "Description", "Quantity",
            "InvoiceDate", "Price", "Customer ID", "Country"]
    day = pd.Timestamp("2011-01-05")
    good = ["1", "10000", "x", 2, day, 3.0, 1, "UK"]
    rows = [good, good,                                     # duplicate
            ["2", "POST", "post", 1, day, 5.0, 1, "UK"],    # not a product
            ["3", "10000", "x", 1, day, 0.0, 1, "UK"],      # zero price
            ["C4", "10000", "x", -1, day, 3.0, 1, "UK"]]    # cancellation
    sales, cancels, _ = clean(pd.DataFrame(rows, columns=cols))
    assert sales["Value"].sum() == 6
    assert cancels["Value"].sum() == 3
