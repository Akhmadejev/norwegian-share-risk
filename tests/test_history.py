import pandas as pd
import pytest

from downside.history import (
    change_between,
    deepest_fall,
    drawdown,
    fall_within,
    worst_day,
    worst_month,
)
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


def test_change_between_two_days_uses_the_trading_day_before():
    prices = series([100, 110, 121, 133.1])  # Monday 5 January 2026 to Thursday 8 January
    saturday = pd.Timestamp("2026-01-10")
    assert change_between(prices, prices.index[0], prices.index[2]) == pytest.approx(0.21)
    assert change_between(prices, prices.index[1], saturday) == pytest.approx(0.21)


def test_change_between_days_outside_the_prices():
    prices = series([100, 110, 121])
    assert change_between(prices, pd.Timestamp.min, pd.Timestamp.max) == pytest.approx(0.21)
    assert change_between(prices, pd.Timestamp("2027-01-01"), pd.Timestamp.max) is None


def test_fall_within_a_period_finds_the_recovery_after_it():
    # A small fall first, then a big one in the period, and back at the old top long after.
    prices = series([100, 90, 100, 110, 55, 60, 70, 80, 111])
    fall = fall_within(prices, prices.index[2], prices.index[5])
    assert fall.depth == pytest.approx(-0.5)
    assert (fall.peak, fall.bottom, fall.recovered) == (
        prices.index[3],
        prices.index[4],
        prices.index[8],
    )


def test_fall_within_a_period_the_prices_do_not_cover():
    prices = series([100, 90, 100])
    assert fall_within(prices, pd.Timestamp("2008-01-01"), pd.Timestamp("2008-12-31")) is None
