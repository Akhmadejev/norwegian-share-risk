"""What the past could have told me about the year ahead.

For every calendar year the prices cover, a set of random portfolios gets a
forecast of its volatility in that year, made from the two years before.
Then the forecast is held up against what the year turned out to be.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from downside.spread import NINE_IN_TEN, WEEKS_IN_A_YEAR, WINDOW_WEEKS

SIZE = 5  # companies in each portfolio, a handful, which is what a small saver often owns
PORTFOLIOS = 100  # each year, enough to see which way the forecasts lean
# A year is tested when it has nearly all its weeks, which leaves out the year the prices
# start in and a last year that is only begun.
WEEKS_NEEDED = 50


def yearly_swings(together: np.ndarray, weights: np.ndarray) -> float:
    """The swings of a portfolio over a year, from how its companies moved week by week.

    It is the standard deviation, so about two years in three end within this
    far from the usual.
    """
    return float(np.sqrt(weights @ together @ weights * WEEKS_IN_A_YEAR))


def test_forecasts(
    returns: pd.DataFrame, size: int = SIZE, portfolios: int = PORTFOLIOS, seed: int = 1
) -> pd.DataFrame:
    """Forecast the volatility of random portfolios for every calendar year, and see what it became.

    One row for every portfolio, with the year, the forecast made from the
    two years before it and the volatility the year turned out to have. A
    forecast never sees the year it is about.
    """
    rng = np.random.default_rng(seed)
    complete = returns.dropna()
    weeks = complete.to_numpy()
    rows = []
    for year in sorted(set(complete.index.year)):
        inside = np.flatnonzero(complete.index.year == year)
        first = inside[0]
        if first < WINDOW_WEEKS or len(inside) < WEEKS_NEEDED:
            continue
        before = np.cov(weeks[first - WINDOW_WEEKS : first].T)
        after = np.cov(weeks[inside].T)
        for _ in range(portfolios):
            weights = np.zeros(weeks.shape[1])
            weights[rng.choice(weeks.shape[1], size, replace=False)] = 1 / size
            rows.append(
                {
                    "year": year,
                    "forecast": yearly_swings(before, weights),
                    "happened": yearly_swings(after, weights),
                }
            )
    return pd.DataFrame(rows, columns=["year", "forecast", "happened"])


def right_order(tests: pd.DataFrame) -> float:
    """How often the portfolio that was forecast to swing more of two also did.

    Every pair of portfolios from the same year is looked at. Half would be
    right by guessing.
    """
    right = pairs = 0
    for _, year in tests.groupby("year"):
        said, did = year["forecast"].to_numpy(), year["happened"].to_numpy()
        forecast = np.sign(np.subtract.outer(said, said))
        happened = np.sign(np.subtract.outer(did, did))
        upper = np.triu_indices(len(year), 1)
        right += int((forecast[upper] == happened[upper]).sum())
        pairs += len(upper[0])
    return right / pairs


def typical_miss(tests: pd.DataFrame) -> float:
    """How far what happened was from the forecast on average, as a share of the forecast."""
    return float((tests["happened"] / tests["forecast"] - 1).abs().mean())


def by_year(tests: pd.DataFrame) -> pd.Series:
    """What happened as a multiple of the forecast, for the average portfolio of each year."""
    years = tests.groupby("year")[["forecast", "happened"]].mean()
    return (years["happened"] / years["forecast"]).rename("times the forecast")


def usual_range(tests: pd.DataFrame) -> tuple[float, float]:
    """What happened as a multiple of the forecast, for nine in ten of the portfolios."""
    low, high = (tests["happened"] / tests["forecast"]).quantile(list(NINE_IN_TEN))
    return float(low), float(high)
