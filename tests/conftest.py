"""Shared test data: made-up prices written in the same format as the downloaded files."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from downside.fetch import COMPANIES, EURO, MARKET, WORLD


def write_chart(path: Path, days: pd.DatetimeIndex, prices: list[float | None]) -> None:
    """Write one file the way Yahoo's chart service answers."""
    opening = days.tz_localize("Europe/Oslo") + pd.Timedelta(hours=9)
    chart = {
        "chart": {
            "result": [
                {
                    "meta": {"currency": "NOK", "exchangeTimezoneName": "Europe/Oslo"},
                    "timestamp": [int(moment.timestamp()) for moment in opening],
                    "indicators": {"adjclose": [{"adjclose": prices}]},
                }
            ],
            "error": None,
        }
    }
    path.write_text(json.dumps(chart), encoding="utf-8")


@pytest.fixture
def raw_dir(tmp_path: Path) -> Path:
    """Six years of made-up prices for the index, every company, the world fund and the euro.

    The companies swing three times as much as the index, and none of them
    move together. Six years is enough for three yearly forecasts.
    """
    folder = tmp_path / "data" / "raw"
    folder.mkdir(parents=True)
    days = pd.bdate_range("2021-01-04", periods=1500)
    rng = np.random.default_rng(7)
    for ticker in [MARKET, *COMPANIES, WORLD, EURO]:
        spread = 0.03 if ticker in COMPANIES else 0.01
        prices = 100 * np.cumprod(1 + rng.normal(0.0003, spread, len(days)))
        write_chart(folder / f"{ticker}.json", days, [float(p) for p in prices])
    return folder
