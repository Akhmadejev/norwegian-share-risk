import numpy as np
import pandas as pd
import pytest

from downside.choices import holding, mixes, monthly_saving, number_of_companies
from downside.history import longest_wait
from downside.prices import daily_returns


def series(values, start="2026-01-05", freq="B"):
    index = pd.date_range(start, periods=len(values), freq=freq)
    return pd.Series(values, index=index, dtype="float64")


def test_longest_wait_is_measured_from_the_old_top():
    # At the top on 1 January 2020, below it in 2021 and 2022, and at a new top on 1 January 2023.
    prices = series([100, 80, 90, 120, 110], start="2020-01-01", freq="YS")
    assert longest_wait(prices) == pytest.approx(3.0, abs=0.01)


def test_a_wait_that_is_not_over_counts_up_to_the_last_day():
    prices = series([100, 120, 60, 70, 80], start="2020-01-01", freq="YS")
    assert longest_wait(prices) == pytest.approx(3.0, abs=0.01)


def test_two_companies_that_move_opposite_ways_fall_less_together():
    days = pd.bdate_range("2026-01-05", periods=4)
    returns = pd.DataFrame({"A": [0.0, -0.5, 1.0, 0.0], "B": [0.0, 0.5, -0.5, 0.0]}, index=days)
    falls = number_of_companies(returns)
    # Alone, A falls 50 % and B falls 50 %. Together the worst day is a rise of 0 %.
    assert falls[1] == pytest.approx(-0.5)
    assert falls[2] == pytest.approx(0.0)


def test_more_companies_never_means_more_draws_than_asked_for():
    rng = np.random.default_rng(3)
    days = pd.bdate_range("2026-01-05", periods=60)
    returns = pd.DataFrame(rng.normal(0, 0.02, (60, 8)), index=days, columns=list("ABCDEFGH"))
    falls = number_of_companies(returns, draws=5)
    assert list(falls.index) == [1, 2, 3, 4, 5, 6, 7, 8]
    assert (falls <= 0).all()


def test_the_ends_of_the_mix_are_the_two_baskets():
    safe = daily_returns(series([100, 101, 102, 103, 104]))
    risky = daily_returns(series([100, 150, 60, 90, 120]))
    table = mixes(safe, risky, steps=4)
    assert list(table.index) == [0.0, 0.25, 0.5, 0.75, 1.0]
    assert table.loc[0.0, "deepest_fall"] == pytest.approx(0.0)
    assert table.loc[1.0, "deepest_fall"] == pytest.approx(-0.6)
    assert table.loc[1.0, "end_value"] == pytest.approx(1.2)
    # The more of the risky basket, the deeper the fall.
    assert table["deepest_fall"].is_monotonic_decreasing


def test_holding_counts_every_starting_day_with_room_for_the_period():
    # Four yearly prices: three ways to hold one year, and two of them end lower.
    value = series([100, 90, 80, 120], start="2020-01-01", freq="YS")
    table = holding(value, years=(1, 2))
    assert table.loc[1, "share_with_loss"] == pytest.approx(2 / 3)
    assert table.loc[1, "worst"] == pytest.approx(80 / 90 - 1)
    assert table.loc[2, "share_with_loss"] == pytest.approx(0.5)
    assert table.loc[2, "typical"] == pytest.approx(np.median([80 / 100 - 1, 120 / 90 - 1]))


def test_a_period_longer_than_the_prices_is_left_out():
    value = series([100, 90, 80, 120], start="2020-01-01", freq="YS")
    assert list(holding(value, years=(1, 5)).index) == [1]


def test_monthly_saving_buys_more_when_the_price_is_low():
    # One price per month: 100, 50 and 100. 1,000 kr buys 10, 20 and 10 shares.
    value = series([100, 50, 100], start="2026-01-01", freq="MS")
    paid, worth = monthly_saving(value, 1_000)
    assert paid == 3_000
    assert worth == pytest.approx(4_000)


def test_monthly_saving_buys_once_a_month():
    value = series([100.0] * 45)  # 45 trading days from 5 January: January, February and March
    paid, worth = monthly_saving(value, 500)
    assert (paid, worth) == (1_500, pytest.approx(1_500))
