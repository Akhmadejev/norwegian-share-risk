import numpy as np
import pandas as pd
import pytest

from downside.backtest import backtest, chance_of_count
from downside.simulate import one_year_outcomes
from downside.var import MODELS, bell_curve, past_losses, recent_weighted


def returns_from(values):
    return pd.Series(values, index=pd.bdate_range("2015-01-05", periods=len(values)))


@pytest.fixture
def calm():
    """Twenty years of daily returns that really do follow a bell curve."""
    return returns_from(np.random.default_rng(3).normal(0.0004, 0.01, 5000))


def test_the_three_measures_cover_the_same_days(calm):
    index = bell_curve(calm).index
    assert len(index) == 5000 - 250
    for model in MODELS.values():
        assert model(calm).index.equals(index)


def test_measures_only_look_at_earlier_days(calm):
    changed = calm.copy()
    changed.iloc[-1] = -0.5  # a crash on the last day must not change that day's own measure
    for model in (bell_curve, past_losses, recent_weighted):
        assert model(changed).iloc[-1] == pytest.approx(model(calm).iloc[-1])


def test_bell_curve_is_about_2_33_spreads_for_calm_returns(calm):
    assert bell_curve(calm).mean() == pytest.approx(2.33 * 0.01, rel=0.1)


def test_the_bell_curve_holds_when_returns_follow_a_bell_curve(calm):
    result = backtest("Bell curve", calm, bell_curve(calm))
    assert result.expected == pytest.approx(47.5)
    assert 30 <= result.breaches <= 70
    assert result.verdict == "holds"


def test_the_bell_curve_fails_when_crashes_are_more_common():
    rng = np.random.default_rng(5)
    wild = rng.standard_t(df=3, size=5000) * 0.01  # the same shape with far more extreme days
    result = backtest("Bell curve", returns_from(wild), bell_curve(returns_from(wild)))
    assert result.breaches > 1.5 * result.expected
    assert result.verdict == "fails"


def test_chance_of_count():
    # 1 % promised on 1,000 days is 10 days. Ten is as expected, twenty is not bad luck.
    assert chance_of_count(1000, 10) == pytest.approx(1.0)
    # By hand: the test statistic is 7.83, which a chi-squared variable exceeds 0.51 % of the time.
    assert chance_of_count(1000, 20) == pytest.approx(0.0051, abs=0.0001)
    assert 0 < chance_of_count(1000, 0) < 0.001


def test_breach_days_are_the_days_with_a_larger_loss():
    days = pd.bdate_range("2026-01-05", periods=4)
    returns = pd.Series([-0.01, -0.05, 0.02, -0.031], index=days)
    risk = pd.Series(0.03, index=days)
    result = backtest("Fixed", returns, risk)
    assert list(result.breach_days) == [days[1], days[3]]


def test_simulated_years_are_repeatable_and_look_like_the_data(calm):
    first = one_year_outcomes(calm, runs=2000)
    assert np.array_equal(first, one_year_outcomes(calm, runs=2000))
    assert first.shape == (2000,)
    # 250 days at 0.04 % a day is about 10 % a year, with a spread of about 16 %.
    assert np.median(first) == pytest.approx(0.10, abs=0.03)
    assert first.std() == pytest.approx(0.17, abs=0.04)
