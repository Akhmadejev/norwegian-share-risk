"""Can a model choose the weights better than equal parts?

The model is the textbook one for lowering risk. It looks at how much each
company swings and how much they move together, and finds the weights that
would have given the calmest basket. No company can have less than nothing.

The only honest way to try it is to choose the weights from the past and see
how they did afterwards, which is what follow() does.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

WINDOW = 250  # the model looks at the last year of trading days


def _onto_shares(values: np.ndarray) -> np.ndarray:
    """The closest set of weights that are zero or more and add up to one."""
    ordered = np.sort(values)[::-1]
    running = np.cumsum(ordered) - 1
    counts = np.arange(1, len(values) + 1)
    kept = counts[ordered - running / counts > 0][-1]
    return np.maximum(values - running[kept - 1] / kept, 0)


def calmest_weights(returns: pd.DataFrame, steps: int = 2_000) -> pd.Series:
    """The weights that give the smallest swings on these days, none of them below zero.

    Found by taking small steps downhill from equal parts and moving back to
    proper weights after each step.
    """
    together = returns.cov().to_numpy()
    step = 1 / np.linalg.eigvalsh(together)[-1]
    weights = np.full(len(together), 1 / len(together))
    for _ in range(steps):
        weights = _onto_shares(weights - step * together @ weights)
    return pd.Series(weights, index=returns.columns)


def follow(
    returns: pd.DataFrame, window: int = WINDOW, cost: float = 0.0
) -> tuple[pd.Series, pd.DataFrame]:
    """Choose new weights on the first trading day of every month, from the days before it.

    Returns the daily return of following the model, and the weights it chose
    month by month. The first year has no return, since the model needs a year
    to look back on.

    Changing the weights means selling some shares and buying others. The cost
    is a share of everything that is bought or sold, and it is taken from the
    return on the day the weights change.
    """
    months = returns.index.to_period("M")
    first_days = np.flatnonzero(months[1:] != months[:-1]) + 1
    chosen = {}
    for position in first_days[first_days >= window]:
        looked_at = returns.iloc[position - window : position]
        chosen[returns.index[position]] = calmest_weights(looked_at)
    weights = pd.DataFrame(chosen).T
    held = weights.reindex(returns.index).ffill().dropna()
    result = (held * returns.loc[held.index]).sum(axis=1)
    traded = weights.diff().abs().sum(axis=1).iloc[1:]
    result.loc[traded.index] -= traded * cost
    return result, weights


def traded_in_a_year(weights: pd.DataFrame) -> float:
    """How much is bought and sold in a year, as a share of the whole basket."""
    return float(weights.diff().abs().sum(axis=1).iloc[1:].mean() * 12)


def promised_swings(returns: pd.DataFrame, weights: pd.DataFrame, window: int = WINDOW) -> float:
    """The swings in a year that the model expected from its own weights, averaged over the months.

    Every month it is worked out from the same days the weights were chosen
    on, so it is what the model would have promised before the month began.
    """
    promised = []
    for day, chosen in weights.iterrows():
        position = returns.index.get_loc(day)
        together = returns.iloc[position - window : position].cov().to_numpy()
        promised.append(np.sqrt(chosen.to_numpy() @ together @ chosen.to_numpy() * window))
    return float(np.mean(promised))
