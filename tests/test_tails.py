import numpy as np
import pandas as pd
import pytest

from downside import tails


def returns_from(values):
    return pd.Series(values, index=pd.bdate_range("2015-01-05", periods=len(values)))


def test_the_tail_exponent_of_a_known_power_law():
    rng = np.random.default_rng(2)
    # Losses drawn from a power law with exponent 3, and gains that do not matter.
    losses = -(rng.pareto(3, 20_000) + 1) * 0.01
    gains = np.full(20_000, 0.01)
    returns = returns_from(np.concatenate([losses, gains]))
    assert tails.tail_exponent(returns) == pytest.approx(3, rel=0.1)


def test_a_bell_curve_has_a_much_thinner_tail_than_fat_tailed_returns():
    rng = np.random.default_rng(2)
    bell = tails.tail_exponent(returns_from(rng.normal(0, 0.01, 20_000)))
    fat = tails.tail_exponent(returns_from(0.01 * rng.standard_t(3, 20_000)))
    assert fat < 4 < bell


def test_the_size_of_a_move_is_remembered_when_the_nerves_come_in_stretches():
    rng = np.random.default_rng(2)
    nerves = np.repeat(rng.choice([0.5, 3.0], 100), 50)
    direction, size = tails.memory(returns_from(nerves * rng.normal(0, 0.01, len(nerves))))
    assert abs(direction) < 0.05
    assert size > 0.2


def test_rarity_counts_the_days_at_least_as_bad():
    rarity = tails.rarity(returns_from([-0.03, -0.01, 0.02, 0.02]))
    assert list(rarity["share"]) == [0.25, 0.5]
    assert rarity["size"].is_monotonic_decreasing
    assert (rarity["bell_curve"] < 0.5).all()
