"""Command line entry point: python -m downside run, and python -m downside review"""

from __future__ import annotations

import argparse
from pathlib import Path

from downside.fetch import TICKERS, default_period, fetch_prices
from downside.prices import load_prices
from downside.report import write_report
from downside.review import holdings_from, review


def run(data_dir: Path, report_dir: Path, refresh: bool) -> int:
    """Download the prices, run the analysis and write the report."""
    raw_dir = data_dir / "raw"
    first, last = default_period()
    for ticker in TICKERS:
        path = fetch_prices(ticker, raw_dir, first, last, refresh=refresh)
        print(f"{ticker}: {path.name}")
    prices = load_prices(raw_dir)
    first_day, last_day = prices.index[0], prices.index[-1]
    print(f"{len(prices):,} trading days from {first_day:%Y-%m-%d} to {last_day:%Y-%m-%d}")
    print(f"Report written to {write_report(prices, report_dir)}")
    return 0


def look_at(items: list[str], amount: float, data_dir: Path, report_dir: Path) -> int:
    """Write a review of what is owned, from the prices that are already downloaded."""
    raw_dir = data_dir / "raw"
    if not any(raw_dir.glob("*.json")):
        print("There are no prices yet. Run this first: python -m downside run")
        return 1
    try:
        holdings = holdings_from(items, amount)
    except ValueError as problem:
        print(problem)
        return 1
    text = review(load_prices(raw_dir), holdings)
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "review.md").write_text(text, encoding="utf-8")
    print(text)
    print(f"Review written to {report_dir / 'review.md'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="downside", description="How many different things do I own on Oslo Børs?"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run", help="download prices, analyse and write the report")
    run_parser.add_argument("--refresh", action="store_true", help="download again")
    review_parser = sub.add_parser("review", help="look at what I own")
    review_parser.add_argument(
        "holdings", nargs="+", help="companies, like EQNR=30000 DNB=20000, or EQNR DNB"
    )
    review_parser.add_argument(
        "--amount", type=float, default=100_000, help="kroner in all, when none are given"
    )
    for one in (run_parser, review_parser):
        one.add_argument("--data-dir", type=Path, default=Path("data"))
        one.add_argument("--report-dir", type=Path, default=Path("reports"))
    args = parser.parse_args(argv)
    if args.command == "review":
        return look_at(args.holdings, args.amount, args.data_dir, args.report_dir)
    return run(args.data_dir, args.report_dir, args.refresh)
