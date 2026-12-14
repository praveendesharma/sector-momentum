"""Download, cache and clean price data for the sector momentum backtest.

Run from the project root:  python -m src.data
"""
from datetime import date
from pathlib import Path

import pandas as pd
import yfinance as yf

# The 9 original SPDR sector ETFs, in the fixed order used to break ties.
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
BENCHMARK = "SPY"
TICKERS = SECTORS + [BENCHMARK]

START = "1998-12-01"  # sector ETFs launched Dec 1998; 12-1 needs the Dec 1998 price
CACHE = Path("data/prices.csv")  # raw daily Adj Close
STAMP = Path("data/download_date.txt")  # the date the cache was downloaded


def download_prices(refresh: bool = False) -> pd.DataFrame:
    """Daily Adj Close for all tickers, read from the cache if it exists."""
    if CACHE.exists() and not refresh:
        return pd.read_csv(CACHE, index_col=0, parse_dates=True)

    # auto_adjust=False keeps the raw Close and a separate Adj Close column;
    # Adj Close includes dividends, so its changes are total returns.
    # threads=False downloads one ticker at a time; parallel threads can lock
    # yfinance's shared SQLite timezone cache ("database is locked").
    raw = yf.download(TICKERS, start=START, auto_adjust=False, progress=False,
                      threads=False)
    prices = raw["Adj Close"][TICKERS]  # one column per ticker, fixed order
    prices.index = pd.to_datetime(prices.index).tz_localize(None)

    # yfinance prints errors instead of raising them, so check before caching:
    # a failed ticker comes back as an all-NaN column.
    failed = [t for t in TICKERS if prices[t].isna().all()]
    if prices.empty or failed:
        raise RuntimeError(f"Download failed for {failed or TICKERS}; nothing cached.")

    CACHE.parent.mkdir(exist_ok=True)
    prices.to_csv(CACHE)
    STAMP.write_text(date.today().isoformat())  # needed to spot a partial month
    return prices


def to_month_end(daily: pd.DataFrame, download_date: date) -> pd.DataFrame:
    """Keep the last trading day of each month; drop the month of download."""
    months = daily.index.to_period("M")
    # tail(1) per month keeps the actual last trading date (e.g. 2024-03-28),
    # not the calendar end, and does not silently fill a missing value.
    monthly = daily.groupby(months).tail(1)

    # The month the data was downloaded in is unfinished: its "month-end"
    # price is only a mid-month price, so it must not be used.
    current = pd.Period(download_date, freq="M")
    return monthly[monthly.index.to_period("M") < current]


def monthly_returns(monthly_prices: pd.DataFrame) -> pd.DataFrame:
    """Simple return from one month-end to the next, labeled by the later month."""
    # fill_method=None: a missing price stays missing instead of being
    # carried forward, which would fake a 0% return.
    return monthly_prices.pct_change(fill_method=None).iloc[1:]


def load(refresh: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Month-end prices and monthly returns, ready for the backtest."""
    daily = download_prices(refresh)
    download_date = date.fromisoformat(STAMP.read_text().strip())
    prices = to_month_end(daily, download_date)
    return prices, monthly_returns(prices)


if __name__ == "__main__":
    prices, rets = load()
    fmt = "%Y-%m"

    print(f"Month-end prices: {prices.index[0]:{fmt}} to {prices.index[-1]:{fmt}}, "
          f"{len(prices)} months")
    print(f"Monthly returns:  {rets.index[0]:{fmt}} to {rets.index[-1]:{fmt}}, "
          f"{len(rets)} months")
    print(f"Last month-end date used: {prices.index[-1].date()}")

    missing = prices.isna().sum()
    print("\nMissing month-end prices per ticker:")
    print(missing.to_string() if missing.any() else "  none")

    print("\nLargest and smallest monthly returns per ticker:")
    for t in TICKERS:
        r = rets[t].dropna()
        top = ", ".join(f"{d:{fmt}} {v:+.1%}" for d, v in r.nlargest(3).items())
        bot = ", ".join(f"{d:{fmt}} {v:+.1%}" for d, v in r.nsmallest(3).items())
        print(f"  {t}  top: {top}\n       bottom: {bot}")