import pandas as pd
import pytest

from downside.history import deepest_fall, drawdown, worst_day, worst_month
from downside.prices import daily_returns


def series(values, start="2026-01-05"):
    return pd.Series(values, index=pd.bdate_range(start, periods=len(values)), dtype="float64")


def test_deepest_fall_with_recovery():
    prices = series([100, 120, 90, 95, 130])
    fall = deepest_fall(prices)
    assert fall.depth == pytest.approx(-0.25)
    assert (fall.peak, fall.bottom, fall.recovered) == (
        prices.index[1],
        prices.index[2],
        prices.index[4],
    )


def test_deepest_fall_that_has_not_recovered():
    fall = deepest_fall(series([100, 200, 50, 80]))
    assert fall.depth == pytest.approx(-0.75)
    assert fall.recovered is None


def test_drawdown_is_zero_at_every_new_top():
    assert list(drawdown(series([100, 110, 99, 121]))) == pytest.approx([0, 0, -0.1, 0])


def test_worst_day_and_worst_month():
    # Ends January at 100 and falls to 80 in February, with the worst day in the middle.
    prices = series([100] * 20 + [95, 76, 80], start="2026-01-05")
    returns = daily_returns(prices)
    day, loss = worst_day(returns)
    assert (day, loss) == (prices.index[21], pytest.approx(-0.2))
    month, month_loss = worst_month(returns)
    assert (str(month), month_loss) == ("2026-02", pytest.approx(-0.2))
