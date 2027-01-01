import numpy as np
import pandas as pd
import pytest

from downside import forecast
from downside.spread import WEEKS_IN_A_YEAR


@pytest.fixture
def weeks() -> pd.DataFrame:
    """Five years of made-up weeks for eight companies, each swinging twice as much as the last."""
    rng = np.random.default_rng(5)
    days = pd.date_range("2015-01-02", periods=5 * WEEKS_IN_A_YEAR, freq="W-FRI")
    columns = {f"c{number}": rng.normal(0, 0.01 * 2**number, len(days)) for number in range(8)}
    return pd.DataFrame(columns, index=days)


def test_yearly_swings_of_one_company():
    together = np.array([[0.03**2, 0.0], [0.0, 0.01**2]])
    swings = forecast.yearly_swings(together, np.array([1.0, 0.0]))
    assert swings == pytest.approx(0.03 * np.sqrt(WEEKS_IN_A_YEAR))


def test_every_full_year_gets_a_forecast_that_never_sees_the_year_it_is_about(weeks):
    tests = forecast.test_forecasts(weeks, size=3, portfolios=10)
    # Five years from 2015, and the first two are needed for the first forecast.
    assert list(tests["year"].unique()) == [2017, 2018, 2019]
    wild = weeks.copy()
    wild.loc["2019"] *= 10  # the last year turns out ten times as wild
    after = forecast.test_forecasts(wild, size=3, portfolios=10)
    last = tests["year"] == 2019
    assert np.allclose(after["forecast"], tests["forecast"])
    assert np.allclose(after.loc[last, "happened"], 10 * tests.loc[last, "happened"])


def test_a_year_that_is_only_begun_is_left_out(weeks):
    tests = forecast.test_forecasts(weeks.loc[:"2019-06"], size=3, portfolios=10)
    assert list(tests["year"].unique()) == [2017, 2018]


def test_the_order_is_right_when_the_companies_keep_their_swings(weeks):
    assert forecast.right_order(forecast.test_forecasts(weeks, size=3, portfolios=30)) > 0.9


def test_the_summaries_of_a_test():
    tests = pd.DataFrame(
        {
            "year": [2020, 2020, 2020],
            "forecast": [0.10, 0.20, 0.30],
            "happened": [0.20, 0.30, 0.10],
        }
    )
    # Of the three pairs only the first two portfolios are in the right order.
    assert forecast.right_order(tests) == pytest.approx(1 / 3)
    assert forecast.typical_miss(tests) == pytest.approx((1.0 + 0.5 + 2 / 3) / 3)
    assert forecast.by_year(tests).loc[2020] == pytest.approx(1.0)
    low, high = forecast.usual_range(tests)
    assert 1 / 3 <= low < high <= 2.0
