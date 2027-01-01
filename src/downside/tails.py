"""Two things about daily returns that the bell curve leaves out.

Large losses are far more common than a bell curve allows, and calm and
nervous days come in stretches. Both are measured here, since they are the
reason the textbook worst day fails.
"""

from __future__ import annotations

from statistics import NormalDist

import numpy as np
import pandas as pd

# The tail is the worst hundredth of the days, which are the days the value at risk is about.
# Further in, the losses have not yet settled into a power law.
TAIL = 0.01
MONTH = 20  # trading days, to see whether the size of a move is remembered a month later


def slope(worst: np.ndarray) -> float:
    """The exponent of the power law that the losses follow, given with the largest first.

    This is the Hill estimate, which measures every loss against the smallest one.
    """
    return float(1 / np.mean(np.log(worst[:-1] / worst[-1])))


def tail_exponent(returns: pd.Series, tail: float = TAIL) -> float:
    """How fast larger losses get rarer, as the exponent of a power law.

    In the tail the share of days with a loss above x falls as x to the power
    of minus this number, so with 3 a loss twice as large is eight times as
    rare. A bell curve has no such number, since its tail falls faster than
    any power.
    """
    losses = np.sort(-returns[returns < 0].to_numpy())[::-1]
    return slope(losses[: max(int(len(returns) * tail), 2)])


def memory(returns: pd.Series, days: int = 1) -> tuple[float, float]:
    """How much today says about the day so many days later: of the direction, and of the size.

    Both are correlations between the return on one day and a later day,
    the first with the sign kept and the second with only the size.
    """
    return float(returns.autocorr(days)), float(returns.abs().autocorr(days))


def rarity(returns: pd.Series) -> pd.DataFrame:
    """For every loss, the share of days with a loss at least as large, next to the bell curve.

    The losses are counted in typical daily moves, which is the standard
    deviation of all the days.
    """
    size = np.sort(-returns[returns < 0].to_numpy() / returns.std())[::-1]
    share = np.arange(1, len(size) + 1) / len(returns)
    bell = [NormalDist().cdf(-one) for one in size]
    return pd.DataFrame({"size": size, "share": share, "bell_curve": bell})
