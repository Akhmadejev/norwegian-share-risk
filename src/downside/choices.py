"""The things I can choose, and what each of them did to the risk.

How many companies to own, how much of the money to put in the growth
companies, how long to hold, and whether to put it all in at once or a bit
every month. Each function takes prices or returns and answers one of those.
"""

from __future__ import annotations

from itertools import combinations
from math import comb

import numpy as np
import pandas as pd

from downside.history import deepest_fall, longest_wait


def number_of_companies(returns: pd.DataFrame, *, draws: int = 300, seed: int = 1) -> pd.Series:
    """The average deepest fall when owning 1, 2, 3 and so on of the companies in equal parts.

    There are millions of ways to pick ten companies out of thirty, so when
    there are more than `draws` ways, that many are picked at random.
    """
    rng = np.random.default_rng(seed)
    names = list(returns.columns)
    falls = {}
    for count in range(1, len(names) + 1):
        if comb(len(names), count) <= draws:
            selections = [list(companies) for companies in combinations(names, count)]
        else:
            selections = [list(rng.choice(names, count, replace=False)) for _ in range(draws)]
        falls[count] = np.mean(
            [
                deepest_fall((1 + returns[companies].mean(axis=1)).cumprod()).depth
                for companies in selections
            ]
        )
    return pd.Series(falls, name="deepest_fall").rename_axis("companies")


def mixes(safe: pd.Series, risky: pd.Series, steps: int = 10) -> pd.DataFrame:
    """What happens as more of the money is moved from one basket to the other.

    The index is the share in the risky basket, from 0 to 1. The mix is put
    back to those shares every day.
    """
    rows = {}
    for share in np.linspace(0, 1, steps + 1):
        value = (1 + (1 - share) * safe + share * risky).cumprod()
        rows[round(float(share), 2)] = {
            "deepest_fall": deepest_fall(value).depth,
            "longest_wait": longest_wait(value),
            "end_value": float(value.iloc[-1]),
        }
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("share")


def holding(value: pd.Series, years: tuple[int, ...] = (1, 3, 5)) -> pd.DataFrame:
    """How it went for everyone who bought on some day and held for a number of years.

    Every trading day that leaves room for the whole period is a starting day.
    A period that is longer than the prices cover is left out.
    """
    rows = {}
    for count in years:
        ends = value.index + pd.DateOffset(years=count)
        starts = ends <= value.index[-1]
        if not starts.any():
            continue
        end_position = value.index.searchsorted(ends[starts], side="right") - 1
        change = value.to_numpy()[end_position] / value.to_numpy()[starts] - 1
        rows[count] = {
            "share_with_loss": float((change < 0).mean()),
            "worst": float(change.min()),
            "typical": float(np.median(change)),
        }
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("years")


def monthly_saving(value: pd.Series, amount: float) -> tuple[float, float]:
    """Put in the same amount on the first trading day of every month.

    Returns what was paid in and what it was worth on the last day.
    """
    first_days = value.groupby(value.index.to_period("M")).head(1)
    shares = (amount / first_days).sum()
    return amount * len(first_days), float(shares * value.iloc[-1])
