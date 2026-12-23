"""Download daily closes of a few market series into data/numbers.csv.

Usage: python fetch_numbers.py

Dates are the trading date in each exchange's own time zone, so a row dated
before an EGX session was known before that session opened.
Foreign investor flows are not here: no free history of them was found.
"""
import json
import urllib.request
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent.parent / "data" / "numbers.csv"
SERIES = {
    "usd_egp": "EGP=X",
    "brent": "BZ=F",
    "gold": "GC=F",
    "sp500": "%5EGSPC",
    "emerging": "EEM",
}
URL = ("https://query1.finance.yahoo.com/v8/finance/chart/{}"
       "?period1=1727740800&period2=1798070400&interval=1d")


def fetch(symbol):
    request = urllib.request.Request(URL.format(symbol), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)["chart"]["result"][0]
    zone = result["meta"]["exchangeTimezoneName"]
    days = pd.to_datetime(result["timestamp"], unit="s", utc=True).tz_convert(zone).date
    series = pd.Series(result["indicators"]["quote"][0]["close"], index=days, dtype=float)
    series = series.dropna()
    return series[~series.index.duplicated(keep="last")]


if __name__ == "__main__":
    table = pd.DataFrame({name: fetch(symbol) for name, symbol in SERIES.items()}).sort_index()
    table.to_csv(OUT, index_label="date")
    for name in SERIES:
        column = table[name].dropna()
        jump = column.pct_change().abs()
        print(f"{name}: {len(column)} days, {column.index[0]} to {column.index[-1]}, "
              f"biggest daily move {jump.max():.1%} on {jump.idxmax()}")
