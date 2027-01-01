"""What the past could have told me about the year ahead.

Once a year, on all the years the prices go back, a set of random portfolios
gets a forecast of how much each will swing in the year to come, made from
the two years before. Then the year is played out, and the forecast is held
up against what happened.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from downside.spread import NINE_IN_TEN, WEEKS_IN_A_YEAR, WINDOW_WEEKS

SIZE = 5  # companies in each portfolio, a handful, which is what a small saver often owns
PORTFOLIOS = 100  # each year, enough to see which way the forecasts lean


def yearly_swings(together: np.ndarray, weights: np.ndarray) -> float:
    """The swings of a portfolio over a year, from how its companies moved week by week.

    It is the standard deviation, so about two years in three end within this
    far from the usual.
    """
    return float(np.sqrt(weights @ together @ weights * WEEKS_IN_A_YEAR))


def test_forecasts(
    returns: pd.DataFrame, size: int = SIZE, portfolios: int = PORTFOLIOS, seed: int = 1
) -> pd.DataFrame:
    """Forecast the swings of random portfolios once a year, and see what they became.

    One row for every portfolio, with the day the forecast was made, what it
    said and what happened in the year after. A forecast never sees the year
    it is about.
    """
    rng = np.random.default_rng(seed)
    complete = returns.dropna()
    weeks = complete.to_numpy()
    rows = []
    for made in range(WINDOW_WEEKS, len(weeks) - WEEKS_IN_A_YEAR + 1, WEEKS_IN_A_YEAR):
        before = np.cov(weeks[made - WINDOW_WEEKS : made].T)
        after = np.cov(weeks[made : made + WEEKS_IN_A_YEAR].T)
        for _ in range(portfolios):
            weights = np.zeros(weeks.shape[1])
            weights[rng.choice(weeks.shape[1], size, replace=False)] = 1 / size
            rows.append(
                {
                    "made": complete.index[made],
                    "forecast": yearly_swings(before, weights),
                    "happened": yearly_swings(after, weights),
                }
            )
    return pd.DataFrame(rows, columns=["made", "forecast", "happened"])


def right_order(tests: pd.DataFrame) -> float:
    """How often the portfolio that was forecast to swing more of two also did.

    Every pair of portfolios from the same year is looked at. Half would be
    right by guessing.
    """
    right = pairs = 0
    for _, year in tests.groupby("made"):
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
    years = tests.groupby("made")[["forecast", "happened"]].mean()
    return (years["happened"] / years["forecast"]).rename("times the forecast")


def usual_range(tests: pd.DataFrame) -> tuple[float, float]:
    """What happened as a multiple of the forecast, for nine in ten of the portfolios."""
    low, high = (tests["happened"] / tests["forecast"]).quantile(list(NINE_IN_TEN))
    return float(low), float(high)
