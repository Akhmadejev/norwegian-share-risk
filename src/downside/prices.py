"""Read the downloaded files into one table of prices.

The prices are looked at in two ways. The last ten years have every company
in them. The long view goes back to 2005 and has the market and the
established companies, since most of the others were not listed then.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from downside.fetch import ESTABLISHED, MARKET, TICKERS

RECENT_YEARS = 10  # as far back as all thirty companies were listed


def read_prices(path: Path) -> pd.Series:
    """One file as a series of closing prices by date.

    The prices are adjusted for dividends and share splits, so the change from
    day to day is what an owner of the share actually got.
    """
    result = json.loads(path.read_text(encoding="utf-8"))["chart"]["result"][0]
    moments = pd.to_datetime(result["timestamp"], unit="s", utc=True)
    days = moments.tz_convert(result["meta"]["exchangeTimezoneName"]).normalize().tz_localize(None)
    prices = pd.Series(result["indicators"]["adjclose"][0]["adjclose"], index=days, dtype="float64")
    prices.index.name = "date"
    return prices.dropna()


def without_errors(prices: pd.Series) -> pd.Series:
    """Leave out prices that are plainly wrong.

    The source has a few days where a price is many times what it was just
    before and just after. A price is left out when it is more than three
    times the middle price of the five days before it and of the five days
    after it, or less than a third of both. A real crash is kept, since the
    days after it stay low.
    """
    before = prices.shift(1).rolling(5, min_periods=1).median()
    after = prices[::-1].shift(1).rolling(5, min_periods=1).median()[::-1]
    too_high = (prices > 3 * before) & (prices > 3 * after)
    too_low = (prices < before / 3) & (prices < after / 3)
    return prices[~(too_high | too_low)]


def load_prices(raw_dir: Path) -> pd.DataFrame:
    """Prices of the index and every company, with empty cells where one did not trade.

    How many prices were left out as errors is kept in prices.attrs["errors"].
    """
    read = {ticker: read_prices(raw_dir / f"{ticker}.json") for ticker in TICKERS}
    kept = {ticker: without_errors(series) for ticker, series in read.items()}
    prices = pd.concat(kept, axis=1)
    prices.attrs["errors"] = sum(len(read[ticker]) - len(kept[ticker]) for ticker in TICKERS)
    return prices


def recent(prices: pd.DataFrame, years: int = RECENT_YEARS) -> pd.DataFrame:
    """The last ten years, for the days when everything traded."""
    first = prices.index[-1] - pd.DateOffset(years=years)
    return prices.loc[first:].dropna()


def long_view(prices: pd.DataFrame) -> pd.DataFrame:
    """The market and the established companies, for all the days all of them traded."""
    return prices[[MARKET, *ESTABLISHED]].dropna()


def daily_returns(prices: pd.Series | pd.DataFrame) -> pd.Series | pd.DataFrame:
    """Change from one trading day to the next, as a share of the value the day before."""
    return prices.pct_change().dropna()


def growth_of_one_krone(returns: pd.Series, start: pd.Timestamp) -> pd.Series:
    value = (1 + returns).cumprod()
    value.loc[start] = 1.0
    return value.sort_index()
