"""Four ways to say how much can be lost on a bad day.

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
# Two years for the measure that reads the worst days straight off the past. The worst one
# per cent of a single year is two or three days, which is too few to place it.
LONG_WINDOW = 2 * WINDOW
DECAY = 0.94  # how much each day back counts less than the day after it, the usual choice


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
    returns: pd.Series, level: float = LEVEL, window: int = WINDOW, decay: float = DECAY
) -> pd.Series:
    """The bell curve again, but with the spread measured mostly on the last few weeks.

    Yesterday counts most and each day before it a little less. This is the
    method many banks use, because markets that were nervous yesterday tend to
    be nervous today.
    """
    variance = (returns**2).ewm(alpha=1 - decay, adjust=False).mean().shift(1)
    # Skip the first year, so the three methods are compared on the same days.
    return (_bell_curve_factor(level) * np.sqrt(variance)).iloc[window:]


def recent_volatility(returns: pd.Series, decay: float = DECAY) -> pd.Series:
    """How much the value swings from day to day, measured mostly on the last few weeks.

    Each day only knows the days before it.
    """
    return np.sqrt((returns**2).ewm(alpha=1 - decay, adjust=False).mean().shift(1))


def scaled_past_losses(
    returns: pd.Series, level: float = LEVEL, window: int = LONG_WINDOW, decay: float = DECAY
) -> pd.Series:
    """Past losses, each measured against how nervous the market was that day.

    The two measures above each get one thing right. Past losses keeps the
    real shape of the losses, with its fat tail, but treats a calm month and
    a nervous one alike. The bell curve with recent volatility follows the nerves, but puts a
    bell curve on top. This one does both: every past day is divided by the
    volatility at the time, the loss that 1 % of those days exceeded is read
    off, and it is multiplied by the volatility now.
    """
    volatility = recent_volatility(returns, decay)
    scaled = (returns / volatility).shift(1).rolling(window).quantile(1 - level)
    return (-scaled * volatility).iloc[window:].dropna()


MODELS = {
    "Bell curve": bell_curve,
    "Past losses": past_losses,
    "Bell curve with recent volatility": recent_weighted,
    "Past losses, scaled by recent volatility": scaled_past_losses,
}
