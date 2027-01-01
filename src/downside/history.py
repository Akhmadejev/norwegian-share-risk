"""What actually happened: the deepest fall, and how long it took to get back."""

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
