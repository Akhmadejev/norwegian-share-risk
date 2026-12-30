"""Three ways to say how much can be lost on a bad day.

Each function answers the same question for every day in the series: looking
only at the days before, what loss should be exceeded on just one day in a
hundred? The answer is called the value at risk and is given as a positive
share of the value, so 0.03 means a loss of 3 %.
"""

from __future__ import annotations

from statistics import NormalDist

import numpy as np
import pandas as pd

LEVEL = 0.99
WINDOW = 250  # about one year of trading days


def _bell_curve_factor(level: float) -> float:
    """How many standard deviations below the mean the bad day lies (2.33 at 99 %)."""
    return -NormalDist().inv_cdf(1 - level)


def bell_curve(returns: pd.Series, level: float = LEVEL, window: int = WINDOW) -> pd.Series:
    """The textbook formula: assume daily returns follow a bell curve.

    The mean and the spread are measured over the last year.
    """
    past = returns.shift(1).rolling(window)
    return (_bell_curve_factor(level) * past.std() - past.mean()).dropna()


def past_losses(returns: pd.Series, level: float = LEVEL, window: int = WINDOW) -> pd.Series:
    """No formula: take the loss that was exceeded on 1 % of the days in the last year."""
    return (-returns.shift(1).rolling(window).quantile(1 - level)).dropna()


def recent_weighted(
    returns: pd.Series, level: float = LEVEL, window: int = WINDOW, decay: float = 0.94
) -> pd.Series:
    """The bell curve again, but with the spread measured mostly on the last few weeks.

    Yesterday counts most and each day before it a little less. This is the
    method many banks use, because markets that were nervous yesterday tend to
    be nervous today.
    """
    variance = (returns**2).ewm(alpha=1 - decay, adjust=False).mean().shift(1)
    # Skip the first year, so the three methods are compared on the same days.
    return (_bell_curve_factor(level) * np.sqrt(variance)).iloc[window:]


MODELS = {
    "Bell curve": bell_curve,
    "Past losses": past_losses,
    "Recent days weighted": recent_weighted,
}
