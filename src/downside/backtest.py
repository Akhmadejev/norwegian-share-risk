"""Test a risk measure against what happened.

A value at risk of 99 % promises that the loss is larger on one day in a
hundred. The test counts the days when it was, and asks whether that count is
close enough to the promise to be bad luck.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import erfc, log, sqrt

import pandas as pd

from downside.var import LEVEL


@dataclass
class Backtest:
    model: str
    days: int
    breaches: int
    expected: float
    p_value: float
    breach_days: pd.DatetimeIndex

    @property
    def verdict(self) -> str:
        """Fails if a count this far off would happen by chance less than 5 % of the time."""
        return "holds" if self.p_value >= 0.05 else "fails"


def chance_of_count(days: int, breaches: int, level: float = LEVEL) -> float:
    """The chance of a count at least this far from the promise if the measure were right.

    This is Kupiec's proportion of failures test. A small number means the
    measure is wrong, not unlucky.
    """
    promised = 1 - level
    observed = breaches / days

    def log_likelihood(share: float) -> float:
        if breaches == 0:
            return days * log(1 - share)
        if breaches == days:
            return days * log(share)
        return (days - breaches) * log(1 - share) + breaches * log(share)

    statistic = max(0.0, -2 * (log_likelihood(promised) - log_likelihood(observed)))
    # For a chi-squared distribution with one degree of freedom.
    return erfc(sqrt(statistic / 2))


def backtest(model: str, returns: pd.Series, risk: pd.Series, level: float = LEVEL) -> Backtest:
    """Count the days when the loss was larger than the measure said."""
    actual = returns.loc[risk.index]
    breach_days = actual.index[actual < -risk]
    return Backtest(
        model=model,
        days=len(risk),
        breaches=len(breach_days),
        expected=len(risk) * (1 - level),
        p_value=chance_of_count(len(risk), len(breach_days), level),
        breach_days=breach_days,
    )
