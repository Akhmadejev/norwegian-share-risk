"""The figures in the report.

Every function takes numbers that are already worked out and returns a figure.
"""

from __future__ import annotations

import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from downside.backtest import Backtest
from downside.prices import ESTABLISHED_BASKET, GROWTH_BASKET, OSLO

COLOURS = {ESTABLISHED_BASKET: "#257de0", GROWTH_BASKET: "#00a37f", OSLO: "#8a8a8a"}
BREACH_COLOUR = "#f47230"
INK = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"

kroner = FuncFormatter(lambda value, _: f"{value:,.0f}")
per_cent = FuncFormatter(lambda value, _: f"{value:.0f} %")


def _tidy(ax: Axes) -> None:
    """The look every chart shares: no box, light horizontal lines, quiet ticks."""
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _title(ax: Axes, title: str, subtitle: str) -> None:
    ax.set_title(title, loc="left", color=INK, fontsize=12, fontweight="bold", pad=22)
    ax.text(0, 1.0, subtitle, transform=ax.transAxes, va="bottom", color=MUTED, fontsize=9.5)


def value_figure(
    value: pd.DataFrame, amount: float, crash: tuple[pd.Timestamp, pd.Timestamp] | None = None
) -> Figure:
    """The value of the same amount in each of the three, day by day."""
    fig = Figure(figsize=(8.6, 4.6), layout="constrained")
    ax = fig.subplots()
    if crash and value.index[0] <= crash[0] and crash[1] <= value.index[-1]:
        ax.axvspan(*crash, color="#ececec", lw=0)
        ax.annotate(
            "The pandemic crash", (crash[0], 1), xycoords=("data", "axes fraction"),
            xytext=(-4, -4), textcoords="offset points", ha="right", va="top",
            fontsize=8.5, color=MUTED,
        )
    for name in value.columns:
        ax.plot(value.index, value[name] * amount, label=name, color=COLOURS[name], linewidth=1.8)
    ax.axhline(amount, color=MUTED, linewidth=0.8)
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Kroner", color=MUTED, fontsize=9)
    ax.yaxis.set_major_formatter(kroner)
    ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncols=3)
    _tidy(ax)
    _title(ax, f"What {amount:,.0f} kr became", "Put in on the first day and left alone.")
    return fig


def companies_figure(falls: pd.Series) -> Figure:
    """The deepest fall against the number of companies owned."""
    fig = Figure(figsize=(8.6, 4.2), layout="constrained")
    ax = fig.subplots()
    depth = -falls * 100
    ax.plot(depth.index, depth, color=COLOURS[ESTABLISHED_BASKET], linewidth=2, marker="o",
            markersize=7, markeredgecolor="white", markeredgewidth=1.5)
    for count in (depth.index[0], depth.index[-1]):
        ax.annotate(
            f"{depth[count]:.0f} %", (count, depth[count]), xytext=(0, 9),
            textcoords="offset points", ha="center", fontsize=9, color=INK,
        )
    ax.set_xticks([count for count in depth.index if count == 1 or count % 5 == 0])
    ax.set_ylim(0, depth.max() * 1.18)
    ax.set_xlabel("Number of companies owned, in equal parts", color=MUTED, fontsize=9)
    ax.yaxis.set_major_formatter(per_cent)
    _tidy(ax)
    _title(ax, "More companies, smaller falls", "The deepest fall from a top, on average.")
    return fig


def mix_figure(table: pd.DataFrame) -> Figure:
    """The deepest fall and the longest wait as more is put in the growth companies."""
    fig = Figure(figsize=(8.6, 4.2), layout="constrained")
    left, right = fig.subplots(1, 2)
    shares = [f"{share:.0%}".replace("%", "") for share in table.index]
    for ax, column, scale, title, unit in [
        (left, "deepest_fall", -100, "The deepest fall", "Per cent"),
        (right, "longest_wait", 1, "The longest wait for a new top", "Years"),
    ]:
        ax.bar(shares, table[column] * scale, width=0.62, color=COLOURS[GROWTH_BASKET])
        ax.set_xlabel("Share in green and new technology, per cent", color=MUTED, fontsize=9)
        _tidy(ax)
        _title(ax, title, unit)
    return fig


def holding_figure(tables: dict[str, pd.DataFrame], subtitle: str) -> Figure:
    """How often a holding period ended with a loss, for each series it is given."""
    fig = Figure(figsize=(8.6, 4.4), layout="constrained")
    ax = fig.subplots()
    width = 0.78 / len(tables)
    for place, (name, table) in enumerate(tables.items()):
        offset = (place - (len(tables) - 1) / 2) * width
        bars = ax.bar(
            [row + offset for row in range(len(table))], table["share_with_loss"] * 100,
            width=width - 0.04, color=COLOURS[name], label=name,
        )
        ax.bar_label(bars, fmt="%.0f %%", fontsize=9, color=INK, padding=2)
    years = list(next(iter(tables.values())).index)
    labels = [f"Held for {count} year{'s' * (count > 1)}" for count in years]
    ax.set_xticks(range(len(years)), labels)
    ax.yaxis.set_major_formatter(per_cent)
    if len(tables) > 1:
        ax.legend(
            frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncols=3
        )
    _tidy(ax)
    _title(ax, "How often did it end with a loss?", subtitle)
    return fig


def long_figure(value: pd.Series, amount: float, crises: dict[str, tuple]) -> Figure:
    """The market since 2005, with the crises marked."""
    fig = Figure(figsize=(8.6, 4.4), layout="constrained")
    ax = fig.subplots()
    for name, (first, last) in crises.items():
        if value.index[0] <= first and last <= value.index[-1]:
            ax.axvspan(first, last, color="#ececec", lw=0)
            ax.annotate(
                name, (first, 1), xycoords=("data", "axes fraction"), xytext=(2, -4),
                textcoords="offset points", ha="left", va="top", fontsize=8.5, color=MUTED,
            )
    ax.plot(value.index, value * amount, color="#4a4a4a", linewidth=1.8)
    ax.axhline(amount, color=MUTED, linewidth=0.8)
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Kroner", color=MUTED, fontsize=9)
    ax.yaxis.set_major_formatter(kroner)
    _tidy(ax)
    _title(ax, f"{amount:,.0f} kr in Oslo Børs since {value.index[0].year}",
           "The 25 most traded shares, dividends included.")
    return fig


def breach_figure(returns: pd.Series, risk: pd.Series, result: Backtest, name: str) -> Figure:
    """Daily changes with the formula's limit, and the days that went past it."""
    fig = Figure(figsize=(8.6, 4.4), layout="constrained")
    ax = fig.subplots()
    ax.plot(risk.index, returns.loc[risk.index] * 100, color="#b9b9b9", linewidth=0.6,
            label="Change in one day")
    ax.plot(risk.index, -risk * 100, color=INK, linewidth=1.3,
            label="The formula: worse than this 1 day in 100")
    ax.scatter(
        result.breach_days, returns.loc[result.breach_days] * 100, color=BREACH_COLOUR, s=22,
        edgecolor="white", linewidth=0.6, zorder=3,
        label=f"Worse than the formula said ({result.breaches} days)",
    )
    ax.yaxis.set_major_formatter(per_cent)
    ax.legend(frameon=False, fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.08), ncols=3)
    _tidy(ax)
    _title(ax, "The days the formula did not see coming",
           f"{name}. The formula promised {result.expected:.0f} such days.")
    return fig
