"""Write the report: what happened, what lowered the risk, and whether the formulas held."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from downside import figures
from downside.backtest import Backtest, backtest
from downside.choices import holding, mixes, monthly_saving, number_of_companies
from downside.fetch import COMPANIES, ESTABLISHED
from downside.history import (
    change_between,
    deepest_fall,
    fall_within,
    longest_wait,
)
from downside.prices import (
    ESTABLISHED_BASKET,
    GROWTH_BASKET,
    OSLO,
    daily_returns,
    long_view,
    recent,
    values,
)
from downside.simulate import TRADING_DAYS, one_year_outcomes
from downside.var import MODELS, bell_curve
from downside.weights import follow, traded_in_a_year

MONTHS_TO_SAVE = 100  # the monthly amount is the lump sum spread over this many months
TRADING_COST = 0.002  # the model pays this share of everything it buys or sells

# World markets peaked on 19 February 2020 and reached the bottom on 23 March.
CRASH = (pd.Timestamp("2020-02-19"), pd.Timestamp("2020-03-23"))
PERIODS = {
    "Before the pandemic": (pd.Timestamp.min, CRASH[0]),
    "The crash, five weeks": CRASH,
    "The rebound, to the end of 2021": (CRASH[1], pd.Timestamp("2021-12-31")),
    "From 2022": (pd.Timestamp("2021-12-31"), pd.Timestamp.max),
}
# The three crises since 2005. Each is looked for between these days.
CRISES = {
    "The financial crisis": (pd.Timestamp("2007-06-01"), pd.Timestamp("2009-12-31")),
    "The oil price fall": (pd.Timestamp("2014-06-01"), pd.Timestamp("2016-12-31")),
    "The pandemic": (pd.Timestamp("2020-01-01"), pd.Timestamp("2020-12-31")),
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


def model_against_equal_parts(prices: pd.DataFrame, companies: list[str]) -> dict:
    """Follow the model and equal parts over the same days, and sum each of them up.

    The model pays for its trading. Also says how much it trades and which
    companies it held most of, on average.
    """
    returns = daily_returns(prices[companies])
    model, weights = follow(returns, cost=TRADING_COST)
    rows = {}
    for name, series in [("The model", model), ("Equal parts", returns.mean(axis=1))]:
        value = (1 + series.loc[model.index]).cumprod()
        rows[name] = {
            "swings": float(series.loc[model.index].std() * TRADING_DAYS**0.5),
            "deepest_fall": deepest_fall(value).depth,
            "longest_wait": longest_wait(value),
            "end_value": float(value.iloc[-1]),
        }
    favourites = weights.mean().sort_values(ascending=False).head(3)
    return {
        "rows": rows,
        "first_day": model.index[0],
        "traded": traded_in_a_year(weights),
        "favourites": {
            COMPANIES[ticker].split(" (")[0]: share for ticker, share in favourites.items()
        },
    }


def _kr(amount: float) -> str:
    return f"{amount:,.0f} kr"


def _years(count: float) -> str:
    return f"{count:.1f} years"


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    """A table in Markdown, with the first column to the left and the rest to the right."""
    return [
        f"| {' | '.join(header)} |",
        "|---|" + "---:|" * (len(header) - 1),
        *(f"| {' | '.join(row)} |" for row in rows),
    ]


def _three_ways(value: pd.DataFrame, amount: float) -> list[str]:
    names = list(value.columns)
    return _table(
        ["", *names],
        [
            ["Value at the end", *(_kr(value[name].iloc[-1] * amount) for name in names)],
            ["Deepest fall", *(f"{-deepest_fall(value[name]).depth:.0%}" for name in names)],
            ["Longest wait for a new top", *(_years(longest_wait(value[name])) for name in names)],
        ],
    )


def _pandemic(value: pd.DataFrame) -> list[str]:
    rows = []
    for label, (first, last) in PERIODS.items():
        changes = [change_between(value[name], first, last) for name in value.columns]
        if None not in changes:
            rows.append([label, *(f"{change:+.0%}" for change in changes)])
    return _table(["", *value.columns], rows) if rows else []


def _crises(market: pd.Series) -> list[str]:
    rows = []
    for name, (first, last) in CRISES.items():
        fall = fall_within(market, first, last)
        if fall is None:
            continue
        back = _years((fall.recovered - fall.peak).days / 365.25) if fall.recovered else "Not yet"
        rows.append([f"{name}, {fall.peak:%B %Y}", f"{-fall.depth:.0%}", back])
    return _table(["", "Fall from the top", "Back at the old top after"], rows) if rows else []


def _held(tables: dict[str, pd.DataFrame]) -> list[str]:
    rows = []
    for name, table in tables.items():
        for years, row in table.iterrows():
            rows.append(
                [
                    name,
                    f"{years} year{'s' * (years > 1)}",
                    f"{row['share_with_loss']:.0%}",
                    f"{row['worst']:+.0%}",
                    f"{row['typical']:+.0%}",
                ]
            )
    return _table(["", "Held for", "Ended with a loss", "Worst", "Typical"], rows)


def _model(test: dict, amount: float) -> list[str]:
    rows = [
        [
            name,
            f"{row['swings']:.0%}",
            f"{-row['deepest_fall']:.0%}",
            _years(row["longest_wait"]),
            _kr(row["end_value"] * amount),
        ]
        for name, row in test["rows"].items()
    ]
    header = ["", "Swings in a year", "Deepest fall", "Longest wait", "Value at the end"]
    most = ", ".join(f"{name} ({share:.0%})" for name, share in test["favourites"].items())
    return [
        *_table(header, rows),
        "",
        f"The model held most of {most}.",
        f"In a year it bought and sold {test['traded']:.1f} times the value of the basket.",
    ]


def write_report(prices: pd.DataFrame, out_dir: Path, amount: float = 100_000) -> Path:
    """Write report.md and its figures to out_dir and return the path of the report."""
    out_dir.mkdir(parents=True, exist_ok=True)
    ten_years = recent(prices)
    since_2005 = long_view(prices)
    value = values(ten_years)
    returns = daily_returns(value)
    market = values(since_2005)[OSLO]
    names = list(value.columns)

    falls = number_of_companies(daily_returns(ten_years[list(COMPANIES)]))
    shown = sorted({count for count in (1, 2, 5, 10, 20, len(falls)) if count <= len(falls)})
    mix = mixes(returns[ESTABLISHED_BASKET], returns[GROWTH_BASKET])
    monthly = amount / MONTHS_TO_SAVE
    saved = {name: monthly_saving(value[name], monthly) for name in names}
    held_long = holding(market, years=(1, 3, 5, 10))
    held_growth = holding(value[GROWTH_BASKET])
    model_long = model_against_equal_parts(since_2005, list(ESTABLISHED))
    model_all = model_against_equal_parts(ten_years, list(COMPANIES))
    tested = {name: backtests(returns[name]) for name in names}
    verdicts = [result.verdict for results in tested.values() for result in results]
    growth_risk = bell_curve(returns[GROWTH_BASKET])
    growth_test = backtest("Bell curve", returns[GROWTH_BASKET], growth_risk)
    outcomes = {name: bad_year(one_year_outcomes(returns[name])) for name in names}

    def save(figure, name: str) -> None:
        figure.savefig(out_dir / name, dpi=150)

    save(figures.value_figure(value, amount, CRASH), "value.png")
    save(figures.companies_figure(falls), "companies.png")
    save(figures.mix_figure(mix), "mix.png")
    shaded = {
        name: (fall.peak, fall.bottom)
        for name, days in CRISES.items()
        if (fall := fall_within(market, *days)) is not None
    }
    save(figures.long_figure(market, amount, shaded), "long.png")
    subtitle = f"Oslo Børs since {market.index[0].year}, out of every possible day to buy on."
    save(figures.holding_figure({OSLO: held_long}, subtitle), "holding.png")
    save(
        figures.breach_figure(returns[GROWTH_BASKET], growth_risk, growth_test, GROWTH_BASKET),
        "breaches.png",
    )

    lines = [
        "# How do I lower the risk?",
        "",
        f"The last ten years are {value.index[0]:%d %B %Y} to {value.index[-1]:%d %B %Y}, "
        f"and the long view starts on {market.index[0]:%d %B %Y}.",
        f"All amounts start from {_kr(amount)}.",
        f"{prices.attrs.get('errors', 0)} prices that were plainly wrong were left out.",
        "",
        "## The last ten years",
        "",
        *_three_ways(value, amount),
        "",
        "![Value over time](value.png)",
        "",
        "The change before, during and after the pandemic:",
        "",
        *_pandemic(value),
        "",
        "## Own several companies",
        "",
        f"The deepest fall, on average, by how many of the {len(falls)} companies I own "
        "in equal parts.",
        "",
        *_table(
            ["Companies", *(str(count) for count in shown)],
            [["Deepest fall", *(f"{-falls[count]:.0%}" for count in shown)]],
        ),
        "",
        "![The deepest fall by number of companies](companies.png)",
        "",
        "## Keep the growth companies to a part of it",
        "",
        "The rest is in the established companies.",
        "",
        *_table(
            ["Share in growth companies", "Deepest fall", "Longest wait", "Value at the end"],
            [
                [
                    f"{share:.0%}",
                    f"{-row['deepest_fall']:.0%}",
                    _years(row["longest_wait"]),
                    _kr(row["end_value"] * amount),
                ]
                for share, row in mix.iloc[::2].iterrows()
            ],
        ),
        "",
        "![The deepest fall and the longest wait by share in growth companies](mix.png)",
        "",
        "## A bit every month",
        "",
        f"{_kr(monthly)} put in on the first trading day of every month, "
        "instead of everything on day one.",
        "",
        *_table(
            ["", *names],
            [
                ["Paid in", *(_kr(saved[name][0]) for name in names)],
                ["Worth at the end", *(_kr(saved[name][1]) for name in names)],
            ],
        ),
        "",
        f"## Since {market.index[0].year}",
        "",
        "![The market since 2005](long.png)",
        "",
        *_crises(market),
        "",
        "Every trading day is a day I could have bought on.",
        "The table shows how many of those days ended with a loss, and the worst that happened.",
        "",
        *_held(
            {
                f"Oslo Børs since {market.index[0].year}": held_long,
                "Green and new technology, ten years": held_growth,
            }
        ),
        "",
        "![How often a holding period ended with a loss](holding.png)",
        "",
        "## Can a model choose better than equal parts?",
        "",
        "The model finds the weights that would have given the smallest swings over the last year.",
        "It chooses again every month, and only ever from the days before.",
        f"It pays {TRADING_COST:.1%} of everything it buys or sells, taken from its return.",
        "",
        f"The twenty established companies, from {model_long['first_day']:%B %Y}:",
        "",
        *_model(model_long, amount),
        "",
        f"All {len(COMPANIES)} companies, from {model_all['first_day']:%B %Y}:",
        "",
        *_model(model_all, amount),
        "",
        "## What a risk formula says",
        "",
        "Banks and funds put a number on a bad day with a formula, which says that the loss "
        "will be larger than this on only one day in a hundred.",
        "I tested three versions of it on the last ten years, each day using only the days "
        "before it, and counted the days when the loss was larger.",
        "",
        *_table(
            ["Days the loss was larger", "Promised", *MODELS],
            [
                [name, f"{results[0].expected:.0f}", *(str(result.breaches) for result in results)]
                for name, results in tested.items()
            ],
        ),
        "",
        f"{verdicts.count('fails')} of the {len(verdicts)} fail a statistical test, which means "
        "the count is too far from the promise to be bad luck.",
        "",
        "![Days worse than the formula said](breaches.png)",
        "",
        "Ten thousand possible years, built from four-week stretches of the days that did happen:",
        "",
        *_table(
            ["", "A bad year, 1 in 20", "A typical year", "A good year, 1 in 20", "With a loss"],
            [
                [
                    name,
                    f"{summary['bad']:+.0%}",
                    f"{summary['typical']:+.0%}",
                    f"{summary['good']:+.0%}",
                    f"{summary['share_with_loss']:.0%}",
                ]
                for name, summary in outcomes.items()
            ],
        ),
        "",
        "Prices: Yahoo Finance. This is a look at history. It is not advice about what to buy.",
        "",
    ]
    report_path = out_dir / "report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path
