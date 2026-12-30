"""Command line entry point: python -m downside run"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from downside.fetch import TICKERS, default_period, fetch_prices
from downside.prices import load_prices
from downside.report import write_report


def run(
    first: date, last: date, data_dir: Path, report_dir: Path, amount: float, refresh: bool
) -> int:
    """Download the prices, run the analysis and write the report."""
    raw_dir = data_dir / "raw"
    for ticker in TICKERS:
        path = fetch_prices(ticker, raw_dir, first, last, refresh=refresh)
        print(f"{ticker}: {path.name}")
    prices = load_prices(raw_dir)
    first_day, last_day = prices.index[0], prices.index[-1]
    print(f"{len(prices):,} trading days from {first_day:%Y-%m-%d} to {last_day:%Y-%m-%d}")
    print(f"Report written to {write_report(prices, report_dir, amount)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    first, last = default_period()
    parser = argparse.ArgumentParser(
        prog="downside", description="How much can Norwegian shares fall?"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run", help="download prices, analyse and write the report")
    run_parser.add_argument("--from", dest="first", type=date.fromisoformat, default=first)
    run_parser.add_argument("--to", dest="last", type=date.fromisoformat, default=last)
    run_parser.add_argument(
        "--amount", type=float, default=100_000, help="kroner put in on day one"
    )
    run_parser.add_argument("--refresh", action="store_true", help="download again")
    run_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    run_parser.add_argument("--report-dir", type=Path, default=Path("reports"))
    args = parser.parse_args(argv)
    return run(args.first, args.last, args.data_dir, args.report_dir, args.amount, args.refresh)
