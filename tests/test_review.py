import pandas as pd
import pytest

from downside.prices import load_prices
from downside.report import in_words, most_alike, short, with_year
from downside.review import holdings_from, review
from downside.spread import weekly_returns


def test_holdings_in_kroner_or_in_equal_parts():
    assert holdings_from(["EQNR=30000", "dnb.ol=10000"], 0).to_dict() == {
        "EQNR.OL": 30_000,
        "DNB.OL": 10_000,
    }
    assert holdings_from(["EQNR", "DNB", "MOWI", "NEL"], 100_000).to_dict() == {
        "EQNR.OL": 25_000,
        "DNB.OL": 25_000,
        "MOWI.OL": 25_000,
        "NEL.OL": 25_000,
    }


def test_names_in_words():
    assert short("EQNR.OL") == "Equinor"
    assert in_words(["a"]) == "a"
    assert in_words(["a", "b", "c"]) == "a, b and c"


def test_the_review_of_made_up_companies_that_never_move_together(raw_dir):
    prices = load_prices(raw_dir)
    text = review(prices, holdings_from(["EQNR", "DNB", "MOWI", "NEL"], 100_000))
    assert "100,000 kr in Equinor, DNB, Mowi and Nel" in text
    worth = float(text.split("have moved like ")[1].split(" shares")[0])
    assert worth == pytest.approx(4, abs=0.3)
    assert "| What I own |" in text and "| Oslo Børs |" in text
    # In equal parts already, so that row is not repeated.
    assert "The same companies in equal parts" not in text
    # The made-up prices start in 2021, after the crises.
    assert "What it has been through" not in text


def test_uneven_holdings_are_put_next_to_equal_parts(raw_dir):
    text = review(load_prices(raw_dir), holdings_from(["EQNR=90000", "DNB=10000"], 0))
    assert "| The same companies in equal parts |" in text


def test_one_company_is_worth_one(raw_dir):
    text = review(load_prices(raw_dir), holdings_from(["EQNR"], 10_000))
    assert "The 1 companies have moved like 1.0 shares" not in text
    assert "One company on its own is worth 1." in text


def test_the_most_alike_are_the_ones_that_move_together(raw_dir):
    weeks = weekly_returns(load_prices(raw_dir)[["EQNR.OL", "DNB.OL", "MOWI.OL", "NEL.OL"]]).copy()
    weeks["NEL.OL"] = weeks["EQNR.OL"] * 1.5  # Nel now does what Equinor does
    alike, worth = most_alike(weeks, size=2)
    assert alike == ["EQNR.OL", "NEL.OL"]
    assert worth == pytest.approx(1)


def test_a_forecast_is_about_the_year_most_of_its_weeks_are_in():
    tests = pd.DataFrame({"made": [pd.Timestamp("2019-12-20"), pd.Timestamp("2008-01-04")]})
    assert list(with_year(tests)["year"]) == [2020, 2008]
