import numpy as np
import pandas as pd
import pytest

from downside import spread


def weeks_of(columns: dict[str, np.ndarray]) -> pd.DataFrame:
    days = pd.date_range("2020-01-03", periods=len(next(iter(columns.values()))), freq="W-FRI")
    return pd.DataFrame(columns, index=days)


@pytest.fixture
def apart() -> pd.DataFrame:
    """Four made-up companies that never move together and swing equally much."""
    rng = np.random.default_rng(3)
    return weeks_of({name: rng.normal(0, 0.03, 4000) for name in "abcd"})


def test_weekly_returns_go_from_friday_to_friday():
    days = pd.bdate_range("2024-01-01", periods=10)  # a Monday to the Friday of the week after
    prices = pd.DataFrame({"a": np.linspace(100, 109, 10)}, index=days)
    weekly = spread.weekly_returns(prices)
    assert list(weekly.index) == [pd.Timestamp("2024-01-12")]
    assert weekly["a"].iloc[0] == pytest.approx(np.log(109 / 104))


def test_companies_that_never_move_together_are_worth_as_many_as_there_are(apart):
    assert spread.independent(apart) == pytest.approx(4, abs=0.15)


def test_companies_that_always_move_together_are_worth_one(apart):
    same = weeks_of({"a": apart["a"].to_numpy(), "b": 2 * apart["a"].to_numpy()})
    assert spread.independent(same) == pytest.approx(1)


def test_everything_in_one_company_is_worth_one(apart):
    weights = pd.Series({"a": 1.0, "b": 0.0, "c": 0.0, "d": 0.0})
    assert spread.independent(apart, weights) == pytest.approx(1)


def test_weights_follow_the_names_and_need_not_add_up_to_one(apart):
    weights = pd.Series({"d": 50_000.0, "c": 50_000.0, "b": 0.0, "a": 0.0})
    assert spread.independent(apart, weights) == pytest.approx(2, abs=0.1)


def test_one_shared_movement_is_found_and_holds_most(apart):
    shared = apart["a"].to_numpy()
    rng = np.random.default_rng(4)
    together = weeks_of({name: shared + rng.normal(0, 0.01, len(shared)) for name in "abcd"})
    shares, parts = spread.movements(together)
    assert shares.sum() == pytest.approx(1)
    assert shares[0] > 0.8
    assert (parts[1] > 0).all()  # every company takes part the same way
    chance = spread.by_chance(together, times=20)
    assert spread.stand_out(shares, chance) == 1


def test_nothing_stands_out_when_nothing_is_shared(apart):
    shares, _ = spread.movements(apart)
    assert spread.stand_out(shares, spread.by_chance(apart, times=50)) == 0


def test_shuffling_is_the_same_every_time(apart):
    assert np.array_equal(spread.by_chance(apart, times=3), spread.by_chance(apart, times=3))


def test_the_shuffled_companies_land_close_to_the_limit_from_theory(apart):
    chance = spread.by_chance(apart.iloc[:400], times=50)
    limit = spread.noise_limit(companies=4, weeks=400)
    assert limit == pytest.approx((1 + np.sqrt(4 / 400)) ** 2 / 4)
    assert chance[:, 0].mean() == pytest.approx(limit, rel=0.1)


def test_more_companies_are_worth_more_but_never_more_than_there_are(apart):
    sizes = spread.by_size(apart, picks=20)
    assert list(sizes.index) == [1, 2, 3, 4]
    assert sizes["typical"].is_monotonic_increasing
    assert sizes.loc[1, "typical"] == pytest.approx(1)
    assert (sizes["low"] <= sizes["typical"]).all() and (sizes["typical"] <= sizes["high"]).all()


def test_through_time_only_looks_at_the_weeks_up_to_each_week(apart):
    start = apart.iloc[:300].copy()
    changed = start.copy()
    changed.iloc[200:] = changed.iloc[200:, [0]].to_numpy()  # from week 200 they all do the same
    before, after = spread.through_time(start, weeks=100), spread.through_time(changed, weeks=100)
    assert before.index[0] == start.index[99]
    assert before.iloc[:100].equals(after.iloc[:100])
    assert after.iloc[-1] == pytest.approx(1)
