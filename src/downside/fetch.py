"""Download daily prices from Yahoo Finance, back to 2005.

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

# The 25 most traded shares on Oslo Børs, dividends included. It goes back to 2004.
MARKET = "OBX.OL"
# Twenty large companies that have been listed on Oslo Børs since before 2005.
ESTABLISHED = {
    "EQNR.OL": "Equinor (oil and gas)",
    "DNB.OL": "DNB (bank)",
    "TEL.OL": "Telenor (telecom)",
    "NHY.OL": "Norsk Hydro (aluminium)",
    "MOWI.OL": "Mowi (salmon)",
    "YAR.OL": "Yara (fertiliser)",
    "ORK.OL": "Orkla (food and consumer goods)",
    "STB.OL": "Storebrand (insurance and pensions)",
    "SUBC.OL": "Subsea 7 (offshore engineering)",
    "TGS.OL": "TGS (seismic data)",
    "FRO.OL": "Frontline (oil tankers)",
    "AKER.OL": "Aker (industrial holding)",
    "LSG.OL": "Lerøy Seafood (seafood)",
    "ATEA.OL": "Atea (IT services)",
    "VEI.OL": "Veidekke (construction)",
    "AFG.OL": "AF Gruppen (construction)",
    "MING.OL": "SpareBank 1 SMN (bank)",
    "SB1NO.OL": "SpareBank 1 Sør-Norge (bank)",
    "NAS.OL": "Norwegian Air Shuttle (airline)",
    "DNO.OL": "DNO (oil and gas)",
}
# Ten companies in green energy and new technology that were listed by the end of 2016,
# the ones that went badly included.
GROWTH = {
    "NEL.OL": "Nel (hydrogen)",
    "SCATC.OL": "Scatec (solar power)",
    "TOM.OL": "Tomra (recycling)",
    "HEX.OL": "Hexagon Composites (hydrogen and gas tanks)",
    "NOD.OL": "Nordic Semiconductor (chips)",
    "KIT.OL": "Kitron (electronics)",
    "BONHR.OL": "Bonheur (wind power)",
    "IDEX.OL": "IDEX Biometrics (fingerprint sensors)",
    "ENSU.OL": "Ensurge Micropower (batteries)",
    "VOW.OL": "Vow (waste to energy)",
}
# Five companies that were listed in 2005 and have lost more than nine tenths of their value
# since. A company that leaves the exchange is taken out of the source, so the ones that went
# bankrupt cannot be fetched, and these are the closest I get to them.
FALLEN = {
    "SOFF.OL": "Solstad Offshore (offshore vessels)",
    "PRS.OL": "Prosafe (accommodation rigs)",
    "HAVI.OL": "Havila Shipping (offshore vessels)",
    "KOA.OL": "Kongsberg Automotive (car parts)",
    "REACH.OL": "Reach Subsea (subsea services)",
}
SINCE_2005 = {**ESTABLISHED, **FALLEN}
COMPANIES = {**SINCE_2005, **GROWTH}
# A fund that follows the MSCI World index, which is the large companies of the rich
# countries. It is priced in euros, so the euro in kroner is fetched with it.
WORLD = "EUNL.DE"
EURO = "EURNOK=X"
TICKERS = [MARKET, *COMPANIES, WORLD, EURO]
FIRST_DAY = date(2005, 1, 1)


def default_period(today: date | None = None) -> tuple[date, date]:
    """From 2005 up to and including yesterday. Today's price is not final yet."""
    return FIRST_DAY, (today or date.today()) - timedelta(days=1)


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
