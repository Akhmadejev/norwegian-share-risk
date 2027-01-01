import numpy as np
import pandas as pd
import pytest

from downside.backtest import backtest, chance_of_count
from downside.var import (
    LONG_WINDOW,
    MODELS,
    bell_curve,
    loss_from_power_law,
    past_losses,
    power_law_tail,
    recent_weighted,
)


def returns_from(values):
    return pd.Series(values, index=pd.bdate_range("2015-01-05", periods=len(values)))


@pytest.fixture
def calm():
    """Twenty years of daily returns that really do follow a bell curve."""
    return returns_from(np.random.default_rng(3).normal(0.0004, 0.01, 5000))


def test_the_first_three_measures_cover_the_same_days(calm):
    index = bell_curve(calm).index
    assert len(index) == 5000 - 250
    for model in (past_losses, recent_weighted):
        assert model(calm).index.equals(index)
    # The last one looks two years back, and needs one day more for the first volatility.
    assert power_law_tail(calm).index.equals(calm.index[LONG_WINDOW + 1 :])


def test_measures_only_look_at_earlier_days(calm):
    changed = calm.copy()
    changed.iloc[-1] = -0.5  # a crash on the last day must not change that day's own measure
    for model in MODELS.values():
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


def test_the_days_with_a_larger_loss_are_counted():
    days = pd.bdate_range("2026-01-05", periods=4)
    returns = pd.Series([-0.01, -0.05, 0.02, -0.031], index=days)
    risk = pd.Series(0.03, index=days)
    result = backtest("Fixed", returns, risk)
    assert result.breaches == 2


def test_a_power_law_is_followed_out_to_one_day_in_a_hundred():
    # Losses where the share above x is x to the power of minus 3, so 1 % are above 100 ** (1/3).
    losses = np.random.default_rng(2).uniform(size=50_000) ** (-1 / 3)
    assert loss_from_power_law(losses, count=2_500) == pytest.approx(100 ** (1 / 3), rel=0.05)
    # With no losing days among them there is nothing to fit.
    assert np.isnan(loss_from_power_law(-losses, count=25))


def test_the_power_law_measure_holds_where_the_bell_curve_fails():
    """Made-up returns with fat tails, and with nervous and calm stretches after each other."""
    rng = np.random.default_rng(8)
    nerves = np.repeat(rng.choice([0.5, 1.0, 3.0], 40), 125)  # a new mood every half year
    returns = returns_from(0.01 * nerves * rng.standard_t(3, len(nerves)))
    bell = backtest("Bell curve", returns, bell_curve(returns))
    power_law = backtest("Power law", returns, power_law_tail(returns))
    assert bell.verdict == "fails"
    assert power_law.verdict == "holds"
