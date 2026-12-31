import numpy as np
import pandas as pd
import pytest

from downside.weights import calmest_weights, follow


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
