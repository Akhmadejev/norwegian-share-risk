"""What actually happened: the worst day, the worst month, the deepest fall and the longest wait."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class Fall:
    """The deepest fall from a peak, and how long it took to get back."""

    peak: pd.Timestamp
    bottom: pd.Timestamp
    depth: float  # for example -0.34 for a fall of 34 %
    recovered: pd.Timestamp | None  # None if the old peak has not been reached again


def worst_day(returns: pd.Series) -> tuple[pd.Timestamp, float]:
    return returns.idxmin(), returns.min()


def monthly_returns(returns: pd.Series) -> pd.Series:
    """Return per calendar month, with the daily returns compounded."""
    return (1 + returns).groupby(returns.index.to_period("M")).prod() - 1


def worst_month(returns: pd.Series) -> tuple[pd.Period, float]:
    months = monthly_returns(returns)
    return months.idxmin(), months.min()


def drawdown(prices: pd.Series) -> pd.Series:
    """How far the value is below its highest level so far, day by day."""
    return prices / prices.cummax() - 1


def deepest_fall(prices: pd.Series) -> Fall:
    below_peak = drawdown(prices)
    bottom = below_peak.idxmin()
    peak = prices.loc[:bottom].idxmax()
    after = prices.loc[bottom:]
    back = after[after >= prices.loc[peak]]
    return Fall(peak, bottom, below_peak.loc[bottom], back.index[0] if len(back) else None)


def longest_wait(prices: pd.Series) -> float:
    """The longest time the value stayed below an earlier top, in years.

    If the value is below its top on the last day, the wait up to that day counts too.
    """
    tops = prices.index[drawdown(prices) == 0]
    ends = tops[1:].append(prices.index[-1:])
    return float((ends - tops).max().days / 365.25)


def change_between(prices: pd.Series, first: pd.Timestamp, last: pd.Timestamp) -> float | None:
    """The change in value from the end of one day to the end of another.

    The days are moved to the nearest trading day before them. None is returned
    if the prices do not cover any of the time between the two.
    """
    first, last = max(first, prices.index[0]), min(last, prices.index[-1])
    if first >= last:
        return None
    return float(prices.asof(last) / prices.asof(first) - 1)


def fall_within(prices: pd.Series, first: pd.Timestamp, last: pd.Timestamp) -> Fall | None:
    """The deepest fall that started and reached its bottom between two days.

    When it got back to the old top is looked for in all the prices, also after
    the last day. None is returned if the prices do not cover the two days.
    """
    if prices.index[0] > first or prices.index[-1] < last:
        return None
    fall = deepest_fall(prices.loc[first:last])
    after = prices.loc[fall.bottom :]
    back = after[after >= prices.loc[fall.peak]]
    return Fall(fall.peak, fall.bottom, fall.depth, back.index[0] if len(back) else None)
