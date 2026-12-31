"""Read the downloaded files and build the things that are compared.

Two baskets and the market. A basket holds its companies in equal parts and is
put back to equal parts every day. The market is the OBX index, the 25 most
traded shares on Oslo Børs. All of them start at 1, so they can be read as the
value of one krone put in on day one.

The prices are looked at in two ways. The last ten years have every company
in them. The long view goes back to 2005 and has the market and the
established companies, since most of the others were not listed then.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from downside.fetch import ESTABLISHED, GROWTH, MARKET, TICKERS

ESTABLISHED_BASKET = "Established companies"
GROWTH_BASKET = "Green and new technology"
OSLO = "Oslo Børs"
BASKETS = {ESTABLISHED_BASKET: ESTABLISHED, GROWTH_BASKET: GROWTH}
RECENT_YEARS = 10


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


def values(prices: pd.DataFrame) -> pd.DataFrame:
    """The value of one krone in the market and in each basket that has all its companies."""
    returns = daily_returns(prices)
    start = prices.index[0]
    columns = {
        name: growth_of_one_krone(returns[list(companies)].mean(axis=1), start)
        for name, companies in BASKETS.items()
        if set(companies) <= set(prices.columns)
    }
    columns[OSLO] = growth_of_one_krone(returns[MARKET], start)
    return pd.DataFrame(columns)
