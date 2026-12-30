"""Read the downloaded files and build the three things that are compared.

Two baskets and the market. A basket holds its companies in equal parts and is
put back to equal parts every day. The market is the Oslo Børs benchmark
index. All three start at 1, so they can be read as the value of one krone
put in on day one.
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


def load_prices(raw_dir: Path) -> pd.DataFrame:
    """Prices of the index and every company, for the days all of them traded."""
    series = {ticker: read_prices(raw_dir / f"{ticker}.json") for ticker in TICKERS}
    return pd.concat(series, axis=1).dropna()


def daily_returns(prices: pd.Series | pd.DataFrame) -> pd.Series | pd.DataFrame:
    """Change from one trading day to the next, as a share of the value the day before."""
    return prices.pct_change().dropna()


def growth_of_one_krone(returns: pd.Series, start: pd.Timestamp) -> pd.Series:
    value = (1 + returns).cumprod()
    value.loc[start] = 1.0
    return value.sort_index()


def values(prices: pd.DataFrame) -> pd.DataFrame:
    """The value of one krone in each basket and in the market, day by day."""
    returns = daily_returns(prices)
    start = prices.index[0]
    columns = {
        name: growth_of_one_krone(returns[list(companies)].mean(axis=1), start)
        for name, companies in BASKETS.items()
    }
    columns[OSLO] = growth_of_one_krone(returns[MARKET], start)
    return pd.DataFrame(columns)
