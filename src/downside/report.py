"""Write the report: what happened, whether the risk formula held, and what a bad year is."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from downside.backtest import Backtest, backtest
from downside.history import deepest_fall, worst_day, worst_month
from downside.prices import (
    BASKETS,
    ESTABLISHED_BASKET,
    GROWTH_BASKET,
    OSLO,
    daily_returns,
    values,
)
from downside.simulate import one_year_outcomes
from downside.var import LEVEL, MODELS, bell_curve

COLOURS = {ESTABLISHED_BASKET: "#1f5a99", GROWTH_BASKET: "#2e7d4f", OSLO: "#4a4a4a"}
BREACH_COLOUR = "#c0392b"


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


def bad_day(returns: pd.Series) -> float:
    """The loss that was exceeded on one trading day in a hundred."""
    return float(returns.quantile(1 - LEVEL))


def value_figure(value: pd.DataFrame, amount: float) -> Figure:
    fig = Figure(figsize=(8, 4.2), layout="tight")
    ax = fig.subplots()
    for name in value.columns:
        ax.plot(value.index, value[name] * amount, label=name, color=COLOURS[name], linewidth=1.6)
    ax.axhline(amount, color="black", linewidth=0.6)
    ax.set_ylabel("Value in kroner")
    ax.set_title(f"What {amount:,.0f} kr became")
    ax.yaxis.set_major_formatter(lambda x, _: f"{x:,.0f}")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    ax.legend(frameon=False)
    return fig


def breach_figure(returns: pd.Series, name: str) -> Figure:
    """Daily returns with the bell curve's worst-case line, and the days that went below it."""
    risk = bell_curve(returns)
    result = backtest("Bell curve", returns, risk)
    fig = Figure(figsize=(8, 4.2), layout="tight")
    ax = fig.subplots()
    ax.plot(
        risk.index,
        returns.loc[risk.index] * 100,
        color="#9aa0a6",
        linewidth=0.6,
        label="Daily change",
    )
    ax.plot(
        risk.index,
        -risk * 100,
        color="black",
        linewidth=1.2,
        label="Formula: worse than this 1 day in 100",
    )
    ax.scatter(
        result.breach_days,
        returns.loc[result.breach_days] * 100,
        color=BREACH_COLOUR,
        s=14,
        zorder=3,
        label=f"Worse than the formula said ({result.breaches} days)",
    )
    ax.set_ylabel("Change in one day, per cent")
    ax.set_title(f"{name}: the days the formula did not see coming")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncols=3, fontsize=8)
    return fig


def year_figure(outcomes: dict[str, np.ndarray]) -> Figure:
    """One bar per investment, from a bad year to a good year, with the typical year marked."""
    fig = Figure(figsize=(8, 3.2), layout="tight")
    ax = fig.subplots()
    for row, (name, years) in enumerate(reversed(outcomes.items())):
        summary = bad_year(years)
        ax.plot(
            [summary["bad"] * 100, summary["good"] * 100],
            [row, row],
            color=COLOURS[name],
            linewidth=8,
            alpha=0.5,
            solid_capstyle="butt",
        )
        ax.plot(summary["typical"] * 100, row, "o", color=COLOURS[name], markersize=9)
        ax.annotate(
            f"{summary['bad']:+.0%}",
            (summary["bad"] * 100, row),
            (-6, 0),
            textcoords="offset points",
            ha="right",
            va="center",
            fontsize=9,
        )
        ax.annotate(
            f"{summary['good']:+.0%}",
            (summary["good"] * 100, row),
            (6, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=9,
        )
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_yticks(range(len(outcomes)), list(reversed(outcomes)))
    ax.set_ylim(-0.6, len(outcomes) - 0.4)
    ax.margins(x=0.12)
    ax.set_xlabel("Change over one year, per cent")
    ax.set_title("One year: from a bad year (1 in 20) to a good year (1 in 20), dot is typical")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    return fig


def _kr(amount: float) -> str:
    return f"{amount:,.0f} kr"


def _history_rows(value: pd.DataFrame, amount: float) -> list[str]:
    rows = {
        "Value at the end": [],
        "Highest value": [],
        "Deepest fall": [],
        "Back at the old top": [],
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
        rows["Highest value"].append(f"{_kr(series.max() * amount)} ({series.idxmax():%B %Y})")
        rows["Deepest fall"].append(f"{fall.depth:.0%} ({fall.peak:%b %Y} to {fall.bottom:%b %Y})")
        rows["Back at the old top"].append(
            f"{fall.recovered:%B %Y}" if fall.recovered else "Not yet"
        )
        rows["Worst day"].append(f"{day_loss:.1%} ({day:%d %b %Y})")
        rows["Worst month"].append(f"{month_loss:.0%} ({month.strftime('%B %Y')})")
    return [f"| {label} | {' | '.join(cells)} |" for label, cells in rows.items()]


def _company_rows(prices: pd.DataFrame, amount: float) -> list[str]:
    rows = []
    for basket, companies in BASKETS.items():
        for ticker, name in companies.items():
            alone = prices[ticker] / prices[ticker].iloc[0]
            rows.append(
                f"| {name} | {basket} | {deepest_fall(alone).depth:.0%} "
                f"| {bad_day(daily_returns(alone)):.1%} | {_kr(alone.iloc[-1] * amount)} |"
            )
    return rows


def _spreading_lines(prices: pd.DataFrame, value: pd.DataFrame) -> list[str]:
    """How much smaller the deepest fall is when the companies are held together."""
    lines = []
    for basket, companies in BASKETS.items():
        alone = np.mean([deepest_fall(prices[ticker]).depth for ticker in companies])
        together = deepest_fall(value[basket]).depth
        lines.append(
            f"- {basket}: on their own the companies fell {-alone:.0%} on average at the "
            f"deepest. Held together they fell {-together:.0%}."
        )
    return lines


def write_report(prices: pd.DataFrame, out_dir: Path, amount: float = 100_000) -> Path:
    """Write report.md and three figures to out_dir and return the path of the report."""
    out_dir.mkdir(parents=True, exist_ok=True)
    value = values(prices)
    returns = daily_returns(value)
    outcomes = {name: one_year_outcomes(returns[name]) for name in value.columns}

    value_figure(value, amount).savefig(out_dir / "value.png", dpi=120)
    breach_figure(returns[GROWTH_BASKET], GROWTH_BASKET).savefig(out_dir / "breaches.png", dpi=120)
    year_figure(outcomes).savefig(out_dir / "year.png", dpi=120)

    lines = [
        "# How much could I lose?",
        "",
        f"Period: {value.index[0]:%d %B %Y} to {value.index[-1]:%d %B %Y}, "
        f"{len(value):,} trading days. All amounts start from {_kr(amount)}.",
        "",
        "## What happened",
        "",
        f"| | {' | '.join(value.columns)} |",
        f"|---|{'---|' * len(value.columns)}",
        *_history_rows(value, amount),
        "",
        "![Value over time](value.png)",
        "",
        "## Company by company",
        "",
        "A bad day is the loss that was exceeded on one trading day in a hundred.",
        "",
        "| Company | Basket | Deepest fall | A bad day | Value at the end |",
        "|---|---|---:|---:|---:|",
        *_company_rows(prices, amount),
        "",
        "Spreading the money helps:",
        "",
        *_spreading_lines(prices, value),
        "",
        "## Did the risk formula hold?",
        "",
        "Each method says, every day, which loss should be exceeded on only one day in a hundred.",
        "The table counts the days when the loss was larger.",
        "",
        "| | Method | Days tested | Promised | Happened | Verdict |",
        "|---|---|---:|---:|---:|---|",
    ]
    for name in value.columns:
        for result in backtests(returns[name]):
            lines.append(
                f"| {name} | {result.model} | {result.days:,} | {result.expected:.0f} "
                f"| {result.breaches} | {result.verdict} |"
            )
    lines += [
        "",
        "![Days worse than the formula said](breaches.png)",
        "",
        "## What one year can look like",
        "",
        "Ten thousand possible years, built from four-week stretches of the days that did happen.",
        "",
        "| | A bad year, 1 in 20 | A typical year | A good year, 1 in 20 | Years with a loss |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, years in outcomes.items():
        summary = bad_year(years)
        lines.append(
            f"| {name} | {summary['bad']:+.0%} ({_kr(amount * (1 + summary['bad']))} left) "
            f"| {summary['typical']:+.0%} | {summary['good']:+.0%} "
            f"| {summary['share_with_loss']:.0%} |"
        )
    lines += [
        "",
        "![Simulated years](year.png)",
        "",
        "Prices: Yahoo Finance. This is a look at history. It is not advice about what to buy.",
        "",
    ]
    report_path = out_dir / "report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path
