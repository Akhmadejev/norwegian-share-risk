"""Write the report: what the companies are made of, and what the past could tell."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from downside import figures, forecast, spread
from downside.backtest import Backtest, backtest
from downside.fetch import COMPANIES, ESTABLISHED, GROWTH
from downside.prices import daily_returns, long_view, recent
from downside.var import MODELS
from downside.weights import WINDOW, follow, promised_swings

# The model pays this share of everything it buys or sells, which is about what the fee and
# the gap between the buying and the selling price come to for large Norwegian shares.
TRADING_COST = 0.002
ENDS = 4  # companies named at each end of a movement, enough to see what it is about
MISSES_NAMED = 2  # the years that get their number in the figure, the two worst

CRISES = {
    "The financial crisis": (pd.Timestamp("2007-06-01"), pd.Timestamp("2009-12-31")),
    "The oil price fall": (pd.Timestamp("2014-06-01"), pd.Timestamp("2016-12-31")),
    "The pandemic": (pd.Timestamp("2020-01-01"), pd.Timestamp("2020-12-31")),
}


def short(ticker: str) -> str:
    """The name of a company without what it does, so Equinor and not Equinor (oil and gas)."""
    return COMPANIES[ticker].split(" (")[0]


def in_words(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def most_alike(returns: pd.DataFrame, size: int = forecast.SIZE) -> tuple[list[str], float]:
    """The set of companies of one size that is worth the fewest independent shares."""
    together = returns.dropna().cov().to_numpy()
    each = np.sqrt(np.diag(together))
    best, fewest = (), np.inf
    for chosen in combinations(range(len(together)), size):
        picked = list(chosen)
        worth = each[picked].sum() ** 2 / together[np.ix_(picked, picked)].sum()
        if worth < fewest:
            best, fewest = chosen, worth
    return [returns.columns[position] for position in best], float(fewest)


@dataclass
class Model:
    """The weights chosen for calm, against the same companies in equal parts."""

    promised: float  # swings in a year that the model expected
    gave: float
    equal_parts: float


def calm_model(returns: pd.DataFrame) -> Model:
    result, weights = follow(returns, cost=TRADING_COST)
    yearly = np.sqrt(WINDOW)
    return Model(
        promised=promised_swings(returns, weights),
        gave=float(result.std() * yearly),
        equal_parts=float(returns.loc[result.index].mean(axis=1).std() * yearly),
    )


def worst_day_tests(returns: pd.Series) -> list[Backtest]:
    """Test the three formulas for the worst day in a hundred on one series of daily returns."""
    return [backtest(name, returns, formula(returns)) for name, formula in MODELS.items()]


def with_year(tests: pd.DataFrame) -> pd.DataFrame:
    """Add the year each forecast is about, which is the year most of its weeks are in."""
    about = tests["made"] + pd.Timedelta(weeks=spread.WEEKS_IN_A_YEAR // 2)
    return tests.assign(year=about.dt.year)


def _movement_rows(shares: np.ndarray, parts: pd.DataFrame, count: int) -> list[str]:
    rows = ["| Movement | Share of all movement | One way | The other way |", "|---|---:|---|---|"]
    for number in range(1, count + 1):
        part = parts[number].sort_values()
        up = in_words([short(ticker) for ticker in part.index[::-1][:ENDS]])
        down = in_words([short(ticker) for ticker in part.index[:ENDS]])
        if (part > 0).all():
            up, down = "every company, most of all " + up, ""
        rows.append(f"| {number} | {shares[number - 1]:.0%} | {up} | {down} |")
    return rows


def write_report(prices: pd.DataFrame, out_dir: Path) -> Path:
    """Work everything out, save the three figures and write report.md."""
    out_dir.mkdir(parents=True, exist_ok=True)
    ten_years = recent(prices)
    everything = long_view(prices)
    weeks = spread.weekly_returns(ten_years[list(COMPANIES)])
    long_weeks = spread.weekly_returns(everything[list(ESTABLISHED)])
    long_days = daily_returns(everything[list(ESTABLISHED)])

    shares, parts = spread.movements(weeks)
    chance = spread.by_chance(weeks)
    real = spread.stand_out(shares, chance)
    limit = spread.noise_limit(weeks.shape[1], len(weeks.dropna()))
    sizes = spread.by_size(weeks)
    alike, alike_worth = most_alike(weeks)
    worth = spread.through_time(long_weeks)
    tests = with_year(forecast.test_forecasts(long_weeks))
    misses = forecast.by_year(tests)
    worst = misses.sort_values(ascending=False).head(MISSES_NAMED)
    worst_years = [int(tests.loc[tests["made"] == made, "year"].iloc[0]) for made in worst.index]
    low, high = forecast.usual_range(tests)
    model = calm_model(long_days)
    formulas = worst_day_tests(long_days.mean(axis=1))
    often = [test.breaches / test.expected for test in formulas]

    figures.movements_figure(shares, chance, limit).savefig(out_dir / "movements.png", dpi=150)
    figures.time_figure(worth, CRISES).savefig(out_dir / "time.png", dpi=150)
    figures.forecast_figure(tests, worst_years).savefig(out_dir / "forecast.png", dpi=150)

    handful = sizes.loc[forecast.SIZE]
    first_day, last_day = ten_years.index[0], ten_years.index[-1]
    lines = [
        "# How many different things do I own?",
        "",
        f"Weekly changes in {len(COMPANIES)} companies on Oslo Børs from {first_day:%B %Y} to "
        f"{last_day:%B %Y}, and in the {len(ESTABLISHED)} established ones back to "
        f"{long_weeks.index[0]:%Y}.",
        "A look at what has happened, not advice about what to buy.",
        "",
        "## Fewer things than companies",
        "",
        "The number says how many shares that never move together the companies are worth.",
        "",
        "| In equal parts | Companies | Moves like |",
        "|---|---:|---:|",
        f"| All of them | {len(COMPANIES)} | {spread.independent(weeks):.1f} |",
        f"| The established | {len(ESTABLISHED)} | "
        f"{spread.independent(weeks[list(ESTABLISHED)]):.1f} |",
        f"| Green and new technology | {len(GROWTH)} | "
        f"{spread.independent(weeks[list(GROWTH)]):.1f} |",
        f"| {forecast.SIZE} picked at random | {forecast.SIZE} | {handful['typical']:.1f} "
        f"({handful['low']:.1f} to {handful['high']:.1f}) |",
        f"| The {forecast.SIZE} most alike | {forecast.SIZE} | {alike_worth:.1f} |",
        "",
        f"The {forecast.SIZE} most alike are {in_words([short(ticker) for ticker in alike])}.",
        f"Ten picked at random are worth about {sizes.loc[10, 'typical']:.1f} and twenty about "
        f"{sizes.loc[20, 'typical']:.1f}, so the gain from each new company gets small quickly.",
        "",
        "## What they share",
        "",
        "![The movements the companies share](movements.png)",
        "",
        f"{real} of the movements are stronger than anything the shuffled companies gave.",
        f"The shuffled companies reach {chance.max():.1%} at the most, and random-matrix theory "
        f"puts the limit for pure noise at {limit:.1%}.",
        "",
        *_movement_rows(shares, parts, real),
        "",
        "## Through the years",
        "",
        "![The number of independent shares through the years](time.png)",
        "",
        f"The {len(ESTABLISHED)} established companies were usually worth {worth.median():.1f} "
        f"independent shares, and {worth.min():.1f} at the lowest, in the two years up to "
        f"{worth.idxmin():%B %Y}.",
        "",
        "## What the past could tell",
        "",
        "![Forecast swings against what happened](forecast.png)",
        "",
        f"Once a year from {tests['year'].min()} to {tests['year'].max()}, {forecast.PORTFOLIOS} "
        f"random portfolios of {forecast.SIZE} established companies got a forecast of their "
        "swings in the year ahead, made from the two years before.",
        "",
        "| Question | What the test said |",
        "|---|---|",
        "| Which of two portfolios swings more next year | right in "
        f"{forecast.right_order(tests):.0%} of the pairs, where guessing gives 50% |",
        "| How much a portfolio swings next year | off by "
        f"{forecast.typical_miss(tests):.0%} on average, and nine in ten landed between "
        f"{low:.1f} and {high:.1f} times the forecast |",
        "| The years it missed most | "
        + " and ".join(
            f"{year}, {times:.1f} times the forecast"
            for year, times in zip(worst_years, worst, strict=True)
        )
        + " |",
        "| The worst day in a hundred, from three formulas | came "
        f"{min(often):.1f} to {max(often):.1f} times as often as promised |",
        f"| Weights chosen for calm | promised swings of {model.promised:.0%} a year and gave "
        f"{model.gave:.0%}, where equal parts gave {model.equal_parts:.0%} |",
        "",
        "The worst day and the weights are tested day by day on the established companies in "
        f"equal parts since {long_days.index[0]:%Y}.",
        f"The weights are chosen again every month from the year before, and the model pays "
        f"{TRADING_COST:.1%} of everything it buys or sells.",
    ]
    errors = prices.attrs.get("errors", 0)
    if errors:
        lines += ["", f"{errors} prices in the source were plainly wrong and are left out."]
    path = out_dir / "report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
