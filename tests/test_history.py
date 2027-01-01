import pandas as pd
import pytest

from downside.history import deepest_fall, drawdown, fall_within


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
