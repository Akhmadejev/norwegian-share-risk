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

from downside.tails import slope

LEVEL = 0.99
WINDOW = 250  # about one year of trading days
# Two years for the measure that reads the worst days straight off the past. The worst one
# per cent of a single year is two or three days, which is too few to place it.
LONG_WINDOW = 2 * WINDOW
DECAY = 0.94  # how much each day back counts less than the day after it, the usual choice
# The power law is fitted to the worst twentieth of the two years, which is 25 days.
# The worst hundredth alone is five days, too few to read the loss straight off, so the
# slope of the 25 is used to place it.
TAIL_SHARE = 0.05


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


def loss_from_power_law(losses: np.ndarray, count: int, level: float = LEVEL) -> float:
    """The loss that is exceeded on one day in a hundred, if the worst days follow a power law.

    The power law is fitted to the count worst losses and followed out to the level.
    With an exponent of 3, a loss that is an eighth as common is twice as large.
    """
    worst = np.sort(losses)[::-1][: count + 1]
    edge = worst[-1]
    if edge <= 0:
        return np.nan  # fewer losing days than the fit needs
    share_at_edge = count / len(losses)
    return float(edge * (share_at_edge / (1 - level)) ** (1 / slope(worst)))


def power_law_tail(
    returns: pd.Series,
    level: float = LEVEL,
    window: int = LONG_WINDOW,
    decay: float = DECAY,
    tail: float = TAIL_SHARE,
) -> pd.Series:
    """A power law in the tail, measured against how nervous the market was that day.

    The two measures above each get one thing right. Past losses keeps the
    real shape of the losses, with its fat tail, but treats a calm month and
    a nervous one alike. The bell curve with recent volatility follows the nerves, but puts a
    bell curve on top. This one does both: every past day is divided by the
    volatility at the time, a power law is fitted to the worst of those days
    and read off at one day in a hundred, and the answer is multiplied by the
    volatility now.
    """
    volatility = recent_volatility(returns, decay)
    losses = (-returns / volatility).shift(1)
    read_off = losses.rolling(window).apply(
        loss_from_power_law, raw=True, args=(int(window * tail), level)
    )
    return (read_off * volatility).iloc[window:].dropna()


MODELS = {
    "Bell curve": bell_curve,
    "Past losses": past_losses,
    "Bell curve with recent volatility": recent_weighted,
    "Power-law tail with recent volatility": power_law_tail,
}
