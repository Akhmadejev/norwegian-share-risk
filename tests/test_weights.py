import numpy as np
import pandas as pd
import pytest

from downside.weights import calmest_weights, follow, promised_swings, traded_in_a_year


def made_up_returns(days: int, swings: list[float], seed: int = 5) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    index = pd.bdate_range("2020-01-01", periods=days)
    columns = {f"C{i}": rng.normal(0, swing, days) for i, swing in enumerate(swings)}
    return pd.DataFrame(columns, index=index)


def test_weights_are_shares_that_add_up_to_one():
    weights = calmest_weights(made_up_returns(250, [0.01, 0.02, 0.03, 0.04]))
    assert weights.sum() == pytest.approx(1)
    assert (weights >= 0).all()


def test_two_companies_that_do_not_move_together_get_the_textbook_weights():
    # With no connection between them, the weight is in proportion to one over the variance.
    returns = made_up_returns(5_000, [0.01, 0.02])
    variances = returns.var()
    together = returns.cov().iloc[0, 1]
    expected = (variances.iloc[1] - together) / (variances.sum() - 2 * together)
    assert calmest_weights(returns).iloc[0] == pytest.approx(expected, abs=1e-6)
    assert expected == pytest.approx(0.8, abs=0.03)


def test_the_model_is_never_wilder_than_equal_parts_on_the_days_it_looked_at():
    returns = made_up_returns(250, [0.01, 0.015, 0.02, 0.03, 0.05])
    weights = calmest_weights(returns)
    assert (returns @ weights).std() <= returns.mean(axis=1).std()


def test_a_company_that_only_adds_swings_gets_nothing():
    returns = made_up_returns(500, [0.01, 0.01])
    returns["wild"] = returns["C0"] * 5
    assert calmest_weights(returns)["wild"] == pytest.approx(0, abs=1e-9)


def test_the_weights_for_a_month_only_use_the_days_before_it():
    returns = made_up_returns(320, [0.01, 0.02, 0.03])
    result, weights = follow(returns, window=250)
    first_month = weights.index[0]
    position = returns.index.get_loc(first_month)
    assert position >= 250
    expected = calmest_weights(returns.iloc[position - 250 : position])
    assert list(weights.iloc[0]) == pytest.approx(list(expected))
    # A crash on that first day does not change the weights chosen for it.
    crashed = returns.copy()
    crashed.iloc[position] = -0.5
    assert list(follow(crashed, window=250)[1].iloc[0]) == pytest.approx(list(expected))
    assert result.index[0] == first_month


def test_trading_is_paid_for_on_the_day_the_weights_change():
    returns = made_up_returns(340, [0.01, 0.02, 0.03])
    free, weights = follow(returns, window=250)
    paid, _ = follow(returns, window=250, cost=0.01)
    second_month = weights.index[1]
    traded = (weights.iloc[1] - weights.iloc[0]).abs().sum()
    assert traded > 0
    assert free[second_month] - paid[second_month] == pytest.approx(traded * 0.01)
    # Nothing is paid on the other days, and nothing for the first purchase.
    other_days = free.index.difference(weights.index[1:])
    assert (free[other_days] == paid[other_days]).all()


def test_traded_in_a_year_is_twelve_average_months():
    months = pd.date_range("2026-01-01", periods=3, freq="MS")
    weights = pd.DataFrame({"A": [0.5, 0.6, 0.4], "B": [0.5, 0.4, 0.6]}, index=months)
    # 0.2 is moved in the second month and 0.4 in the third.
    assert traded_in_a_year(weights) == pytest.approx(12 * 0.3)


def test_the_promise_is_close_to_what_calm_made_up_companies_give():
    rng = np.random.default_rng(6)
    days = pd.bdate_range("2020-01-01", periods=900)
    returns = pd.DataFrame(rng.normal(0, 0.01, (900, 4)), index=days, columns=list("abcd"))
    result, weights = follow(returns)
    given = result.std() * np.sqrt(250)
    assert promised_swings(returns, weights) == pytest.approx(given, rel=0.15)
