"""Write the report: what happened, what lowered the risk, and whether the risk formula held."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from downside import figures
from downside.backtest import Backtest, backtest
from downside.choices import holding, mixes, monthly_saving, number_of_companies
from downside.fetch import COMPANIES
from downside.history import (
    change_between,
    deepest_fall,
    longest_wait,
    worst_day,
    worst_month,
)
from downside.prices import (
    BASKETS,
    ESTABLISHED_BASKET,
    GROWTH_BASKET,
    daily_returns,
    values,
)
from downside.simulate import one_year_outcomes
from downside.var import MODELS, bell_curve

MONTHS_TO_SAVE = 100  # the monthly amount is the lump sum spread over this many months

# The pandemic is the one real crisis in the period, so it gets a table of its own.
# World markets peaked on 19 February 2020 and reached the bottom on 23 March.
CRASH = (pd.Timestamp("2020-02-19"), pd.Timestamp("2020-03-23"))
PERIODS = {
    "Before the pandemic": (pd.Timestamp.min, CRASH[0]),
    "The crash, five weeks": CRASH,
    "The rebound, to the end of 2021": (CRASH[1], pd.Timestamp("2021-12-31")),
    "From 2022": (pd.Timestamp("2021-12-31"), pd.Timestamp.max),
}


def backtests(returns: pd.Series) -> list[Backtest]:
    """Test each of the three risk measures on one series of daily returns."""
    return [backtest(name, returns, model(returns)) for name, model in MODELS.items()]


def bad_year(outcomes: np.ndarray) -> dict[str, float]:
    """A bad, a typical and a good year among the simulated years."""
    bad, typical, good = np.percentile(outcomes, [5, 50, 95])
    return {
        "bad": float(bad),
        "typical": float(typical),
        "good": float(good),
        "share_with_loss": float((outcomes < 0).mean()),
    }


def _kr(amount: float) -> str:
    return f"{amount:,.0f} kr"


def _history_rows(value: pd.DataFrame, amount: float) -> list[str]:
    rows = {
        "Value at the end": [],
        "Deepest fall": [],
        "Longest wait for a new top": [],
        "Worst day": [],
        "Worst month": [],
    }
    for name in value.columns:
        series = value[name]
        returns = daily_returns(series)
        fall = deepest_fall(series)
        day, day_loss = worst_day(returns)
        month, month_loss = worst_month(returns)
        rows["Value at the end"].append(_kr(series.iloc[-1] * amount))
        rows["Deepest fall"].append(f"{-fall.depth:.0%} ({fall.peak:%b %Y} to {fall.bottom:%b %Y})")
        rows["Longest wait for a new top"].append(f"{longest_wait(series):.1f} years")
        rows["Worst day"].append(f"{day_loss:.1%} ({day:%d %b %Y})")
        rows["Worst month"].append(f"{month_loss:.0%} ({month.strftime('%B %Y')})")
    return [f"| {label} | {' | '.join(cells)} |" for label, cells in rows.items()]


def _period_rows(value: pd.DataFrame) -> list[str]:
    """The change in each of the three, period by period. Periods without prices are left out."""
    rows = []
    for label, (first, last) in PERIODS.items():
        changes = [change_between(value[name], first, last) for name in value.columns]
        if None not in changes:
            rows.append(f"| {label} | {' | '.join(f'{change:+.0%}' for change in changes)} |")
    return rows


def _company_rows(prices: pd.DataFrame, amount: float) -> list[str]:
    rows = []
    for basket, companies in BASKETS.items():
        for ticker, name in companies.items():
            alone = prices[ticker] / prices[ticker].iloc[0]
            rows.append(
                f"| {name} | {basket} | {-deepest_fall(alone).depth:.0%} "
                f"| {_kr(alone.iloc[-1] * amount)} |"
            )
    return rows


def write_report(prices: pd.DataFrame, out_dir: Path, amount: float = 100_000) -> Path:
    """Write report.md and its figures to out_dir and return the path of the report."""
    out_dir.mkdir(parents=True, exist_ok=True)
    value = values(prices)
    returns = daily_returns(value)
    names = list(value.columns)

    falls = number_of_companies(daily_returns(prices[list(COMPANIES)]))
    mix = mixes(returns[ESTABLISHED_BASKET], returns[GROWTH_BASKET])
    held = {name: holding(value[name]) for name in names}
    monthly = amount / MONTHS_TO_SAVE
    saved = {name: monthly_saving(value[name], monthly) for name in names}
    outcomes = {name: bad_year(one_year_outcomes(returns[name])) for name in names}
    tested = {name: backtests(returns[name]) for name in names}
    growth_risk = bell_curve(returns[GROWTH_BASKET])
    growth_test = backtest("Bell curve", returns[GROWTH_BASKET], growth_risk)

    shown = [count for count in (1, 2, 4, 8, 12, len(falls)) if count <= len(falls)]
    shown = sorted(set(shown))

    def save(figure, name: str) -> None:
        figure.savefig(out_dir / name, dpi=150)

    save(figures.value_figure(value, amount, CRASH), "value.png")
    save(figures.companies_figure(falls), "companies.png")
    save(figures.mix_figure(mix), "mix.png")
    save(figures.holding_figure(held), "holding.png")
    save(
        figures.breach_figure(returns[GROWTH_BASKET], growth_risk, growth_test, GROWTH_BASKET),
        "breaches.png",
    )

    header = f"| | {' | '.join(names)} |"
    divider = f"|---|{'---:|' * len(names)}"
    lines = [
        "# How do I lower the risk?",
        "",
        f"Period: {value.index[0]:%d %B %Y} to {value.index[-1]:%d %B %Y}, "
        f"{len(value):,} trading days. All amounts start from {_kr(amount)}.",
        "",
        "## Three ways to invest",
        "",
        header,
        divider,
        *_history_rows(value, amount),
        "",
        "![Value over time](value.png)",
        "",
        "## The pandemic",
        "",
        "The change in value before, during and after the one real crisis in the period.",
        "",
        header,
        divider,
        *_period_rows(value),
        "",
        "## Own several companies",
        "",
        "The deepest fall, on average, by how many of the twelve companies I own in equal parts.",
        "",
        "| Companies | " + " | ".join(str(count) for count in shown) + " |",
        "|---|" + "---:|" * len(shown),
        "| Deepest fall | " + " | ".join(f"{-falls[count]:.0%}" for count in shown) + " |",
        "",
        "![The deepest fall by number of companies](companies.png)",
        "",
        "Each company on its own:",
        "",
        "| Company | Basket | Deepest fall | Value at the end |",
        "|---|---|---:|---:|",
        *_company_rows(prices, amount),
        "",
        "## Keep the growth companies to a part of it",
        "",
        "The rest is in the established companies.",
        "",
        "| Share in green and new technology | Deepest fall | Longest wait for a new top "
        "| Value at the end |",
        "|---:|---:|---:|---:|",
    ]
    for share, row in mix.iloc[::2].iterrows():
        lines.append(
            f"| {share:.0%} | {-row['deepest_fall']:.0%} | {row['longest_wait']:.1f} years "
            f"| {_kr(row['end_value'] * amount)} |"
        )
    lines += [
        "",
        "![The deepest fall and the longest wait by share in growth companies](mix.png)",
        "",
        "## Give it time",
        "",
        "Every trading day is a day I could have bought on.",
        "The table shows how many of those days ended with a loss after one, three and five years, "
        "and the worst that happened.",
        "",
        "| | Held for | Ended with a loss | Worst | Typical |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, table in held.items():
        for years, row in table.iterrows():
            lines.append(
                f"| {name} | {years} year{'s' * (years > 1)} | {row['share_with_loss']:.0%} "
                f"| {row['worst']:+.0%} | {row['typical']:+.0%} |"
            )
    lines += [
        "",
        "![How often a holding period ended with a loss](holding.png)",
        "",
        "## A bit every month",
        "",
        f"{_kr(monthly)} put in on the first trading day of every month, "
        "instead of everything on day one.",
        "",
        header,
        divider,
        "| Paid in | " + " | ".join(_kr(saved[name][0]) for name in names) + " |",
        "| Worth at the end | " + " | ".join(_kr(saved[name][1]) for name in names) + " |",
        "",
        "## What a risk formula says",
        "",
        "Banks and funds put a number on a bad day with a formula, which says that the loss "
        "will be larger than this on only one day in a hundred.",
        "I tested three versions of it, each day using only the days before it, and counted "
        "the days when the loss was larger.",
        "",
        "| Days the loss was larger | Promised | " + " | ".join(MODELS) + " |",
        "|---|---:|" + "---:|" * len(MODELS),
    ]
    for name, results in tested.items():
        counts = " | ".join(str(result.breaches) for result in results)
        lines.append(f"| {name} | {results[0].expected:.0f} | {counts} |")
    verdicts = [result.verdict for results in tested.values() for result in results]
    lines += [
        "",
        f"{verdicts.count('fails')} of the {len(verdicts)} fail a statistical test, which means "
        "the count is too far from the promise to be bad luck.",
    ]
    lines += [
        "",
        "![Days worse than the formula said](breaches.png)",
        "",
        "Ten thousand possible years, built from four-week stretches of the days that did happen:",
        "",
        "| | A bad year, 1 in 20 | A typical year | A good year, 1 in 20 | Years with a loss |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, summary in outcomes.items():
        lines.append(
            f"| {name} | {summary['bad']:+.0%} | {summary['typical']:+.0%} "
            f"| {summary['good']:+.0%} | {summary['share_with_loss']:.0%} |"
        )
    lines += [
        "",
        "Prices: Yahoo Finance. This is a look at history. It is not advice about what to buy.",
        "",
    ]
    report_path = out_dir / "report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path
