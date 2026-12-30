"""Download ten years of daily prices from Yahoo Finance.

Yahoo's chart service answers with one JSON file per share or index and needs
no account. It is not an official data product, so the files are kept out of
the repository and the address may change.
"""

from __future__ import annotations

import shutil
import urllib.request
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

BASE_URL = "https://query1.finance.yahoo.com/v8/finance/chart"
USER_AGENT = "Mozilla/5.0 (downside, personal project)"

MARKET = "OSEBX.OL"  # the Oslo Børs benchmark index, dividends included
ESTABLISHED = {
    "EQNR.OL": "Equinor (oil and gas)",
    "DNB.OL": "DNB (bank)",
    "TEL.OL": "Telenor (telecom)",
    "NHY.OL": "Norsk Hydro (aluminium)",
    "MOWI.OL": "Mowi (salmon)",
    "YAR.OL": "Yara (fertiliser)",
    "ORK.OL": "Orkla (food and consumer goods)",
}
GROWTH = {
    "NEL.OL": "Nel (hydrogen)",
    "SCATC.OL": "Scatec (solar power)",
    "TOM.OL": "Tomra (recycling)",
    "HEX.OL": "Hexagon Composites (hydrogen and gas tanks)",
    "NOD.OL": "Nordic Semiconductor (chips)",
}
COMPANIES = {**ESTABLISHED, **GROWTH}
TICKERS = [MARKET, *COMPANIES]


def default_period(today: date | None = None) -> tuple[date, date]:
    """The ten years up to and including yesterday. Today's price is not final yet."""
    last = (today or date.today()) - timedelta(days=1)
    return last - timedelta(days=3652), last


def _seconds(day: date) -> int:
    return int(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp())


def url_for(ticker: str, first: date, last: date) -> str:
    end = last + timedelta(days=1)  # the service leaves out the end point itself
    return f"{BASE_URL}/{ticker}?period1={_seconds(first)}&period2={_seconds(end)}&interval=1d"


def _download(url: str, target: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response, target.open("wb") as out:
        shutil.copyfileobj(response, out)


def fetch_prices(
    ticker: str,
    raw_dir: Path,
    first: date,
    last: date,
    *,
    refresh: bool = False,
    download: Callable[[str, Path], None] = _download,
) -> Path:
    """Download the prices of one share or index and return the path of the file.

    A file that is already on disk is kept unless refresh is set. The file is
    written under a temporary name and renamed when complete, so an interrupted
    download never leaves a half-written file that looks finished.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    target = raw_dir / f"{ticker}.json"
    if target.exists() and not refresh:
        return target
    partial = target.with_suffix(".json.part")
    download(url_for(ticker, first, last), partial)
    partial.replace(target)
    return target
