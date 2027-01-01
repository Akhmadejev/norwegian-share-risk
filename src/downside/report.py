"""Write the report: how diversified the companies are, and what the past can forecast."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from downside import figures, forecast, spread, tails
from downside.backtest import Backtest, backtest
from downside.fetch import COMPANIES, ESTABLISHED, FALLEN, GROWTH, MARKET, SINCE_2005
from downside.history import deepest_fall
from downside.prices import daily_returns, growth_of_one_krone, long_view, recent
from downside.var import MODELS, power_law_tail
from downside.weights import WINDOW, follow, promised_swings

# The model pays this share of everything it buys or sells, which is about what the fee and
# the gap between the buying and the selling price come to for large Norwegian shares.
TRADING_COST = 0.002
ENDS = 4  # companies named at each end of a factor, enough to see what it is about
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
    """The set of companies of one size that is worth the fewest independent bets."""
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
    """The minimum-variance weights, against the same companies in equal weights."""

    promised: float  # the volatility over a year that the model expected
    gave: float
    equal_weights: float


def calm_model(returns: pd.DataFrame) -> Model:
    result, weights = follow(returns, cost=TRADING_COST)
    yearly = np.sqrt(WINDOW)
    return Model(
        promised=promised_swings(returns, weights),
        gave=float(result.std() * yearly),
        equal_weights=float(returns.loc[result.index].mean(axis=1).std() * yearly),
    )


def worst_day_tests(returns: pd.Series) -> list[Backtest]:
    """Test every value-at-risk measure on one series of daily returns."""
    return [backtest(name, returns, measure(returns)) for name, measure in MODELS.items()]


def _holds_elsewhere(prices: pd.DataFrame) -> str:
    """The last measure on Oslo Børs, on the world fund and on every company on its own."""

    def test(value: pd.Series) -> Backtest:
        days = daily_returns(value.dropna())
        return backtest("Power-law tail", days, power_law_tail(days))

    oslo, world = test(prices[MARKET]), test(prices.attrs["world"])
    alone = sum(test(prices[ticker]).verdict == "holds" for ticker in COMPANIES)
    return (
        f"The last measure also holds on Oslo Børs, with {oslo.breaches} days where it promised "
        f"{oslo.expected:.0f}, on the world fund in kroner, with {world.breaches} where it "
        f"promised {world.expected:.0f}, and on {alone} of the {len(COMPANIES)} companies one "
        "by one."
    )


def yearly_volatility(value: pd.Series) -> float:
    """The volatility over a year of something that has a value every day."""
    weekly = np.log(value.resample(spread.WEEK).last()).diff().dropna()
    return float(weekly.std() * np.sqrt(spread.WEEKS_IN_A_YEAR))


def equal_weights(prices: pd.DataFrame, tickers: list[str]) -> pd.Series:
    """The value of one krone kept in equal weights of these companies, day by day."""
    return growth_of_one_krone(daily_returns(prices[tickers]).mean(axis=1), prices.index[0])


def _factor_rows(shares: np.ndarray, parts: pd.DataFrame, count: int) -> list[str]:
    rows = ["| Factor | Share of the variance | One side | The other side |", "|---|---:|---|---|"]
    for number in range(1, count + 1):
        part = parts[number].sort_values()
        up = in_words([short(ticker) for ticker in part.index[::-1][:ENDS]])
        down = in_words([short(ticker) for ticker in part.index[:ENDS]])
        if (part > 0).all():
            up, down = "every company, most of all " + up, ""
        rows.append(f"| {number} | {shares[number - 1]:.0%} | {up} | {down} |")
    return rows


def _outside_norway(prices: pd.DataFrame) -> list[str]:
    """Oslo Børs next to the world fund in kroner, on the days both traded."""
    both = pd.concat({"oslo": prices[MARKET], "world": prices.attrs["world"]}, axis=1).dropna()
    both = recent(both)
    returns = daily_returns(both)
    half = growth_of_one_krone(returns.mean(axis=1), both.index[0])
    weekly = spread.weekly_returns(both)
    rows = {
        "Oslo Børs": both["oslo"],
        "The world fund in kroner": both["world"],
        "Half in each": half,
    }
    return [
        "## Outside Norway",
        "",
        f"Oslo Børs next to a fund that follows the MSCI World index, from {both.index[0]:%B %Y}.",
        "",
        "| | Volatility a year | Deepest fall |",
        "|---|---:|---:|",
        *(
            f"| {name} | {yearly_volatility(value):.0%} | {-deepest_fall(value).depth:.0%} |"
            for name, value in rows.items()
        ),
        "",
        f"Week by week the two had a correlation of {weekly['oslo'].corr(weekly['world']):.2f}.",
    ]


def write_report(prices: pd.DataFrame, out_dir: Path) -> Path:
    """Work everything out, save the four figures and write report.md."""
    out_dir.mkdir(parents=True, exist_ok=True)
    ten_years = recent(prices)
    everything = long_view(prices)
    weeks = spread.weekly_returns(ten_years[list(COMPANIES)])
    long_weeks = spread.weekly_returns(everything[list(SINCE_2005)])
    long_days = daily_returns(everything[list(SINCE_2005)])
    all_days = long_days.mean(axis=1)

    shares, parts = spread.movements(weeks)
    chance = spread.by_chance(weeks)
    real = spread.stand_out(shares, chance)
    limit = spread.noise_limit(weeks.shape[1], len(weeks.dropna()))
    sizes = spread.by_size(weeks)
    alike, alike_worth = most_alike(weeks)
    worth = spread.through_time(long_weeks)
    tests = forecast.test_forecasts(long_weeks)
    misses = forecast.by_year(tests)
    worst = misses.sort_values(ascending=False).head(MISSES_NAMED)
    worst_years = [int(year) for year in worst.index]
    low, high = forecast.usual_range(tests)
    model = calm_model(long_days)
    measures = worst_day_tests(all_days)
    exponent = tails.tail_exponent(all_days)
    direction, size = tails.memory(all_days)
    _, size_later = tails.memory(all_days, tails.MONTH)
    survivors = equal_weights(everything, list(ESTABLISHED))
    with_fallen = equal_weights(everything, list(SINCE_2005))

    figures.movements_figure(shares, chance, limit).savefig(out_dir / "factors.png", dpi=150)
    figures.time_figure(worth, CRISES).savefig(out_dir / "time.png", dpi=150)
    figures.forecast_figure(tests, worst_years).savefig(out_dir / "forecast.png", dpi=150)
    figures.tails_figure(tails.rarity(all_days), exponent, tails.TAIL).savefig(
        out_dir / "tails.png", dpi=150
    )

    handful = sizes.loc[forecast.SIZE]
    first_day, last_day = ten_years.index[0], ten_years.index[-1]
    since = f"{everything.index[0]:%Y}"
    lines = [
        "# How diversified is a portfolio of Norwegian shares?",
        "",
        f"Weekly returns of {len(COMPANIES)} companies on Oslo Børs from {first_day:%B %Y} to "
        f"{last_day:%B %Y}, and of the {len(SINCE_2005)} that were listed in {since} back to then.",
        "This describes what has happened and is not investment advice.",
        "",
        "## Fewer independent bets than companies",
        "",
        "The number of independent bets is how many uncorrelated shares with the same volatility "
        "would diversify as well.",
        "",
        "| Equal weights | Companies | Independent bets |",
        "|---|---:|---:|",
        f"| All of them | {len(COMPANIES)} | {spread.independent(weeks):.1f} |",
        f"| The established | {len(ESTABLISHED)} | "
        f"{spread.independent(weeks[list(ESTABLISHED)]):.1f} |",
        f"| The established and the {len(FALLEN)} that nearly went under | {len(SINCE_2005)} | "
        f"{spread.independent(weeks[list(SINCE_2005)]):.1f} |",
        f"| Green and new technology | {len(GROWTH)} | "
        f"{spread.independent(weeks[list(GROWTH)]):.1f} |",
        f"| {forecast.SIZE} picked at random | {forecast.SIZE} | {handful['typical']:.1f} "
        f"({handful['low']:.1f} to {handful['high']:.1f}) |",
        f"| The {forecast.SIZE} most alike | {forecast.SIZE} | {alike_worth:.1f} |",
        "",
        f"The {forecast.SIZE} most alike are {in_words([short(ticker) for ticker in alike])}.",
        f"Ten picked at random are worth about {sizes.loc[10, 'typical']:.1f} and twenty about "
        f"{sizes.loc[20, 'typical']:.1f}.",
        "",
        f"The {len(FALLEN)} that nearly went under are "
        f"{in_words([short(ticker) for ticker in FALLEN])}, which have all lost more than nine "
        "tenths of their value.",
        f"Since {since} one krone in equal weights of the established companies grew to "
        f"{survivors.iloc[-1]:.0f}, and with the {len(FALLEN)} included it grew to "
        f"{with_fallen.iloc[-1]:.0f}, where the index grew to "
        f"{everything[MARKET].iloc[-1] / everything[MARKET].iloc[0]:.0f}.",
        "",
        "## The common factors",
        "",
        "![The share of the variance that each common factor holds](factors.png)",
        "",
        f"{real} factors are stronger than anything the shuffled companies gave.",
        f"The shuffled companies reach {chance.max():.1%} at the most, and the Marchenko-Pastur "
        f"law from random-matrix theory puts the upper limit for pure noise at {limit:.1%}.",
        "",
        *_factor_rows(shares, parts, real),
        "",
        "## Diversification through the years",
        "",
        "![The number of independent bets through the years](time.png)",
        "",
        f"The {len(SINCE_2005)} companies listed since {since} were usually worth "
        f"{worth.median():.1f} independent bets, and {worth.min():.1f} at the lowest, in the two "
        f"years up to {worth.idxmin():%B %Y}.",
        "",
        "## What the past can forecast",
        "",
        "![Forecast volatility against realised volatility](forecast.png)",
        "",
        f"For every year from {tests['year'].min()} to {tests['year'].max()}, "
        f"{forecast.PORTFOLIOS} random portfolios of {forecast.SIZE} companies got a forecast of "
        "their volatility, made from the two years before.",
        "",
        "| Question | Out of sample |",
        "|---|---|",
        "| Which of two portfolios is more volatile next year | right in "
        f"{forecast.right_order(tests):.0%} of the pairs, where guessing gives 50% |",
        "| The volatility next year | off by "
        f"{forecast.typical_miss(tests):.0%} on average, and nine in ten ended between "
        f"{low:.1f} and {high:.1f} times the forecast |",
        "| The years with the largest miss | "
        + " and ".join(
            f"{year}, {times:.1f} times the forecast"
            for year, times in zip(worst_years, worst, strict=True)
        )
        + " |",
        f"| Minimum-variance weights | expected a volatility of {model.promised:.0%} and gave "
        f"{model.gave:.0%}, where equal weights gave {model.equal_weights:.0%} |",
        "",
        "The weights are chosen again every month from the year before, and the model pays "
        f"{TRADING_COST:.1%} of everything it buys or sells.",
        "",
        "## Why the textbook value at risk fails",
        "",
        "The value at risk is the loss that should be exceeded on one day in a hundred.",
        f"It is tested day by day since {since} on the {len(SINCE_2005)} companies in equal "
        "weights.",
        "",
        "![How rare large daily losses are](tails.png)",
        "",
        f"The large losses follow a power law with an exponent of {exponent:.1f}, so a loss twice "
        f"as large is about {2**exponent:.0f} times as rare, where the bell curve makes it far "
        "rarer than that.",
        f"The size of a move is also remembered, with a correlation of {size:.2f} from one day "
        f"to the next and {size_later:.2f} a month later, while the direction is not "
        f"({direction:.2f}).",
        "",
        "| Measure | Days tested | Promised | Exceeded | |",
        "|---|---:|---:|---:|---|",
        *(
            f"| {test.model} | {test.days:,} | {test.expected:.0f} | {test.breaches} | "
            f"{test.verdict} |"
            for test in measures
        ),
        "",
        "Only the last one uses both the fat tail and the memory, and a measure fails when a "
        "count that far from the promise would happen by chance less than one time in twenty.",
        _holds_elsewhere(prices),
        "",
        *_outside_norway(prices),
    ]
    errors = prices.attrs.get("errors", 0)
    if errors:
        lines += ["", f"{errors} prices in the source were plainly wrong and are left out."]
    path = out_dir / "report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
