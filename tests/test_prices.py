import pandas as pd
import pytest

from downside.fetch import COMPANIES, ESTABLISHED, GROWTH, MARKET
from downside.prices import (
    ESTABLISHED_BASKET,
    GROWTH_BASKET,
    OSLO,
    load_prices,
    read_prices,
    values,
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


def test_only_days_when_everything_traded_are_kept(raw_dir):
    days = pd.bdate_range("2021-01-04", periods=750)
    write_chart(raw_dir / "NEL.OL.json", days[:-10], [1.0] * 740)
    prices = load_prices(raw_dir)
    assert list(prices.columns) == [MARKET, *COMPANIES]
    assert len(prices) == 740


def test_a_basket_holds_its_companies_in_equal_parts():
    days = pd.bdate_range("2026-01-05", periods=3)
    prices = pd.DataFrame({ticker: [10.0, 10.0, 10.0] for ticker in COMPANIES}, index=days)
    prices[MARKET] = [100.0, 110.0, 110.0]
    first, second = list(GROWTH)[:2]
    prices[first] = [10.0, 12.0, 12.0]  # +20 %
    prices[second] = [10.0, 8.0, 8.0]  # -20 %
    prices[list(ESTABLISHED)[0]] = [10.0, 17.0, 17.0]  # +70 % in one of seven companies

    value = values(prices)

    assert list(value[OSLO]) == pytest.approx([1.0, 1.1, 1.1])
    assert list(value[GROWTH_BASKET]) == pytest.approx([1.0, 1.0, 1.0])
    assert list(value[ESTABLISHED_BASKET]) == pytest.approx([1.0, 1.1, 1.1])
