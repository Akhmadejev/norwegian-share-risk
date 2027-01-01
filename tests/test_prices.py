import pandas as pd

from downside.fetch import COMPANIES, EURO, MARKET, SINCE_2005, WORLD
from downside.prices import (
    load_prices,
    long_view,
    read_prices,
    recent,
    without_errors,
    world_in_kroner,
)
from tests.conftest import write_chart


def test_prices_are_read_by_oslo_date_and_empty_days_are_dropped(tmp_path):
    days = pd.DatetimeIndex(
        ["2026-03-27", "2026-03-30", "2026-03-31"]
    )  # summer time starts between
    write_chart(tmp_path / "NEL.OL.json", days, [2.0, None, 2.2])
    prices = read_prices(tmp_path / "NEL.OL.json")
    assert list(prices.index) == [pd.Timestamp("2026-03-27"), pd.Timestamp("2026-03-31")]
    assert list(prices) == [2.0, 2.2]


def test_a_price_that_is_plainly_wrong_is_left_out():
    days = pd.bdate_range("2026-01-05", periods=9)
    prices = pd.Series([100, 101, 99, 100, 640, 102, 98, 100, 101], index=days, dtype="float64")
    assert list(without_errors(prices)) == [100, 101, 99, 100, 102, 98, 100, 101]


def test_a_real_crash_is_kept():
    days = pd.bdate_range("2026-01-05", periods=9)
    prices = pd.Series([100, 101, 99, 100, 30, 31, 29, 30, 31], index=days, dtype="float64")
    assert len(without_errors(prices)) == 9


def test_the_views_keep_the_days_when_everything_in_them_traded(raw_dir):
    days = pd.bdate_range("2021-01-04", periods=1500)
    # Nel is listed 100 days after the others, and one price is an error.
    late = [1.0] * 1400
    late[300] = 50.0
    write_chart(raw_dir / "NEL.OL.json", days[100:], late)
    prices = load_prices(raw_dir)
    assert list(prices.columns) == [MARKET, *COMPANIES]
    assert prices.attrs["errors"] == 1
    assert len(prices) == 1500
    assert len(recent(prices)) == 1399
    # Nel was not listed in 2005, so the long view has every day.
    assert len(long_view(prices)) == 1500
    assert list(long_view(prices).columns) == [MARKET, *SINCE_2005]


def test_the_last_ten_years_start_ten_years_before_the_last_day():
    days = pd.bdate_range("2010-01-04", "2026-12-30")
    prices = pd.DataFrame({ticker: 10.0 for ticker in [MARKET, *COMPANIES]}, index=days)
    assert recent(prices).index[0] == pd.Timestamp("2016-12-30")


def test_the_world_fund_is_turned_into_kroner_with_the_last_known_euro(tmp_path):
    days = pd.bdate_range("2024-01-01", periods=3)
    write_chart(tmp_path / f"{WORLD}.json", days, [100.0, 110.0, 120.0])
    # The euro has no price on the second day, so the first day's is used for it.
    write_chart(tmp_path / f"{EURO}.json", days, [10.0, None, 11.0])
    assert list(world_in_kroner(tmp_path)) == [1000.0, 1100.0, 1320.0]


def test_a_price_of_zero_is_left_out(tmp_path):
    days = pd.bdate_range("2024-01-01", periods=3)
    write_chart(tmp_path / "x.json", days, [5.0, 0.0, 6.0])
    assert list(read_prices(tmp_path / "x.json")) == [5.0, 6.0]
