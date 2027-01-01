"""The figures in the report.

Every function takes numbers that are already worked out and returns a figure.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from matplotlib import colormaps, patheffects
from matplotlib.axes import Axes
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MaxNLocator

ORDER = colormaps["viridis"]  # for what comes in an order: the strongest first, the years
INK = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"
CHANCE = "#9a9a9a"
SHADE = "#efefef"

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


def movements_figure(shares: np.ndarray, chance: np.ndarray, limit: float) -> Figure:
    """The share of the variance that each common factor holds, next to what chance gives.

    chance has the shuffled companies, and limit is the most that pure noise gives in theory.
    """
    fig = Figure(figsize=(8.6, 4.2), layout="constrained")
    ax = fig.subplots()
    ranks = np.arange(1, len(shares) + 1)
    ax.bar(ranks, shares * 100, width=0.78, color=ORDER(np.linspace(0, 0.95, len(shares))))
    middle = chance.mean(axis=0) * 100
    reach = np.abs(np.array([chance.min(axis=0), chance.max(axis=0)]) * 100 - middle)
    ax.errorbar(
        ranks,
        middle,
        yerr=reach,
        fmt="D",
        markersize=3.2,
        color=CHANCE,
        markerfacecolor="white",
        elinewidth=1,
        label="The same companies with their weeks shuffled",
    )
    for rank, share in zip(ranks, shares, strict=True):
        if share > chance.max():
            ax.text(rank, share * 100 + 0.5, f"{share:.0%}", ha="center", color=INK, fontsize=9)
    ax.axhline(limit * 100, color=MUTED, linewidth=1, linestyle=(0, (4, 3)))
    ax.text(
        len(shares) + 0.6,
        limit * 100,
        "upper limit for pure noise (Marchenko-Pastur)",
        ha="right",
        va="bottom",
        color=MUTED,
        fontsize=8.5,
    )
    ax.set_xlim(0.3, len(shares) + 0.7)
    ax.set_ylim(0, shares.max() * 112)  # room for the number above the tallest bar
    ax.set_xlabel("Common factors, from the strongest", color=MUTED, fontsize=9)
    ax.yaxis.set_major_formatter(per_cent)
    ax.legend(frameon=False, fontsize=9, loc="upper right", labelcolor=MUTED)
    _tidy(ax)
    _title(
        ax,
        "A few common factors hold most of the variance",
        "The share of the variance in the weekly returns that each factor holds.",
    )
    return fig


def time_figure(worth: pd.Series, crises: dict[str, tuple[pd.Timestamp, pd.Timestamp]]) -> Figure:
    """The number of independent bets through the years, with the crises marked."""
    fig = Figure(figsize=(8.6, 3.8), layout="constrained")
    ax = fig.subplots()
    for name, (first, last) in crises.items():
        if last < worth.index[0] or first > worth.index[-1]:
            continue
        ax.axvspan(max(first, worth.index[0]), last, color=SHADE, lw=0)
        ax.annotate(
            name,
            (max(first, worth.index[0]), 1),
            xycoords=("data", "axes fraction"),
            xytext=(3, -4),
            textcoords="offset points",
            va="top",
            fontsize=8.5,
            color=MUTED,
        )
    ax.plot(worth.index, worth, color=ORDER(0.3), linewidth=1.8)
    ax.set_ylim(1, np.ceil(worth.max()) + 0.5)
    ax.set_ylabel("Independent bets", color=MUTED, fontsize=9)
    _tidy(ax)
    _title(
        ax,
        "Diversification falls in a crisis",
        "Equal weights of the companies listed since 2005, over the two years up to each week.",
    )
    return fig


def forecast_figure(tests: pd.DataFrame, named: list[int]) -> Figure:
    """The forecast volatility of every test portfolio against the realised, coloured by year.

    named has the years that get their number written by their dots.
    """
    fig = Figure(figsize=(6.6, 5.4), layout="constrained")
    ax = fig.subplots()
    years = tests["year"].to_numpy()
    scale = Normalize(years.min(), years.max())
    ax.scatter(
        tests["forecast"] * 100,
        tests["happened"] * 100,
        c=years,
        cmap=ORDER,
        norm=scale,
        s=9,
        alpha=0.7,
        linewidths=0,
    )
    top = float(max(tests["forecast"].max(), tests["happened"].max()) * 105)
    ax.plot([0, top], [0, top], color=MUTED, linewidth=1, linestyle=(0, (4, 3)))
    ax.annotate(
        "as forecast",
        (top * 0.93, top * 0.93),
        xytext=(-4, 6),
        textcoords="offset points",
        ha="right",
        color=MUTED,
        fontsize=8.5,
        rotation=45,
        rotation_mode="anchor",
    )
    for year in named:
        dots = tests[tests["year"] == year]
        ax.annotate(
            str(year),
            (dots["forecast"].mean() * 100, dots["happened"].max() * 100),
            xytext=(0, 5),
            textcoords="offset points",
            ha="center",
            color=INK,
            fontsize=9,
            path_effects=[patheffects.withStroke(linewidth=2.5, foreground="white")],
        )
    ax.set_xlim(0, top)
    ax.set_ylim(0, top)
    ax.set_aspect("equal")
    ax.set_xlabel("Forecast volatility for the year ahead", color=MUTED, fontsize=9)
    ax.set_ylabel("Realised volatility", color=MUTED, fontsize=9)
    ax.xaxis.set_major_formatter(per_cent)
    ax.yaxis.set_major_formatter(per_cent)
    bar = fig.colorbar(ScalarMappable(scale, ORDER), ax=ax, shrink=0.6, aspect=28, pad=0.02)
    bar.locator = MaxNLocator(integer=True, nbins=5)
    bar.update_ticks()
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=0, labelsize=8.5, colors=MUTED)
    _tidy(ax)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    _title(
        ax,
        "The past gets the ranking right, not the level",
        "Each dot is a portfolio of five companies in one year.",
    )
    return fig


def tails_figure(rarity: pd.DataFrame, exponent: float, tail: float) -> Figure:
    """How rare large daily losses are, next to the bell curve and a power law.

    rarity has every loss with the share of days that were at least as bad,
    exponent is the power law of the tail, and tail is the share of the days
    that the power law was fitted to.
    """
    fig = Figure(figsize=(7.2, 4.6), layout="constrained")
    ax = fig.subplots()
    ax.plot(
        rarity["size"],
        rarity["bell_curve"],
        color=MUTED,
        linewidth=1.2,
        linestyle=(0, (4, 3)),
        label="Bell curve",
    )
    fitted = rarity[rarity["share"] <= tail]
    start = fitted.iloc[-1]
    ax.plot(
        fitted["size"],
        start["share"] * (fitted["size"] / start["size"]) ** -exponent,
        color=INK,
        linewidth=1.2,
        label=f"Power law, exponent {exponent:.1f}",
    )
    ax.scatter(
        rarity["size"],
        rarity["share"],
        s=9,
        color=ORDER(0.3),
        linewidths=0,
        label="Daily losses",
        zorder=3,
    )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.5, rarity["size"].max() * 1.3)
    ax.set_ylim(rarity["share"].min() / 2, 1)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
    ax.xaxis.set_minor_formatter(
        FuncFormatter(lambda value, _: f"{value:g}" if value in (2, 5) else "")
    )
    ax.yaxis.set_major_formatter(
        FuncFormatter(
            lambda value, _: f"{value:.2g}".rstrip("0") if value >= 0.001 else f"{value:g}"
        )
    )
    ax.set_xlabel("Daily loss, in standard deviations", color=MUTED, fontsize=9)
    ax.set_ylabel("Share of days with a loss at least this large", color=MUTED, fontsize=9)
    ax.legend(frameon=False, fontsize=9, loc="lower left", labelcolor=INK)
    _tidy(ax)
    _title(
        ax,
        "Large losses are far more common than the bell curve says",
        "Both axes are logarithmic, so a power law is a straight line.",
    )
    return fig
