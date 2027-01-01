"""A review of what I own: how spread it is, what a year could bring, what it has been through."""

from __future__ import annotations

import numpy as np
import pandas as pd

from downside import forecast, spread
from downside.backtest import backtest
from downside.fetch import COMPANIES, ESTABLISHED, MARKET
from downside.history import deepest_fall, fall_within
from downside.prices import daily_returns, growth_of_one_krone, long_view
from downside.report import CRISES, in_words, short
from downside.var import WINDOW, bell_curve

DAYS_IN_A_YEAR = 365.25


def holdings_from(items: list[str], amount: float) -> pd.Series:
    """Read what is owned from words like EQNR=30000, or just EQNR for equal parts of the amount.

    A company can be written with or without .OL, in small or large letters.
    """
    tickers = {ticker.split(".")[0]: ticker for ticker in COMPANIES}
    owned = {}
    for item in items:
        name, _, kroner = item.partition("=")
        ticker = tickers.get(name.upper().split(".")[0])
        if ticker is None:
            raise ValueError(f"{name} is not one of the companies: {', '.join(sorted(tickers))}")
        owned[ticker] = float(kroner) if kroner else np.nan
    holdings = pd.Series(owned)
    if holdings.isna().all():
        return holdings.fillna(amount / len(holdings))
    if holdings.isna().any():
        raise ValueError("give kroner for every company or for none of them")
    return holdings


def _value(prices: pd.DataFrame, weights: pd.Series) -> pd.Series:
    """The value of one krone kept at these shares of each company, day by day."""
    returns = daily_returns(prices[list(weights.index)])
    return growth_of_one_krone((returns * weights).sum(axis=1), prices.index[0])


def _swings(value: pd.Series) -> float:
    weekly = np.log(value.resample(spread.WEEK).last()).diff().dropna()
    return float(weekly.std() * np.sqrt(spread.WEEKS_IN_A_YEAR))


def _row(name: str, worth: float | None, value: pd.Series) -> str:
    alike = f"{worth:.1f}" if worth is not None else ""
    return f"| {name} | {alike} | {_swings(value):.0%} | {-deepest_fall(value).depth:.0%} |"


def review(prices: pd.DataFrame, holdings: pd.Series) -> str:
    """The review as text, for the days when all the companies in it traded."""
    total = float(holdings.sum())
    weights = holdings / total
    own = prices[[MARKET, *holdings.index]].dropna()
    weeks = spread.weekly_returns(own)
    mine = weeks[list(holdings.index)]
    value = _value(own, weights)
    equal = pd.Series(1 / len(holdings), index=holdings.index)

    lines = [
        "# A review of what I own",
        "",
        f"{total:,.0f} kr in {in_words([short(ticker) for ticker in holdings.index])}, looked at "
        f"from {own.index[0]:%B %Y} to {own.index[-1]:%B %Y}.",
        "It shows what has happened and is not advice about what to buy.",
        "",
        "## How spread it is",
        "",
    ]
    if len(holdings) > 1:
        worth = spread.independent(mine, weights)
        lines.append(
            f"The {len(holdings)} companies have moved like {worth:.1f} shares that never move "
            "together."
        )
    else:
        worth = 1.0
        lines.append("One company on its own is worth 1.")
    market = np.log(own[MARKET].resample(spread.WEEK).last()).diff().dropna()
    follows = float(np.corrcoef((mine * weights).sum(axis=1), market)[0, 1] ** 2)
    lines.append(f"{follows:.0%} of the ups and downs followed Oslo Børs as a whole.")
    if len(holdings) > 1:
        together = mine.corr()
        pairs = together.where(np.triu(np.ones(together.shape, dtype=bool), 1)).stack()
        first, second = pairs.idxmax()
        lines.append(f"The two that moved most alike were {short(first)} and {short(second)}.")

    recent_weeks = mine.iloc[-spread.WINDOW_WEEKS :]
    swings = forecast.yearly_swings(recent_weeks.cov().to_numpy(), weights.to_numpy())
    tests = forecast.test_forecasts(spread.weekly_returns(long_view(prices)[list(ESTABLISHED)]))
    low, high = forecast.usual_range(tests)
    days = daily_returns(value)
    bad_day = bell_curve(days)
    tested = backtest("Bell curve", days, bad_day)
    lines += [
        "",
        "## What a year could look like",
        "",
        f"From the last two years the forecast is swings of {swings:.0%} a year, which is about "
        f"{round(swings * total, -2):,.0f} kr up or down.",
        f"In the test of such forecasts nine in ten landed between {low:.1f} and {high:.1f} times "
        f"the forecast, so I read it as somewhere between {swings * low:.0%} and "
        f"{swings * high:.0%}.",
        f"The textbook formula says the worst day in a hundred is a loss of "
        f"{round(bad_day.iloc[-1] * total, -2):,.0f} kr.",
    ]
    if tested.days >= WINDOW:
        lines.append(
            f"For these companies a day that bad has come {tested.breaches / tested.expected:.1f} "
            "times as often as the formula promised."
        )

    falls = {name: fall_within(value, first, last) for name, (first, last) in CRISES.items()}
    falls = {name: fall for name, fall in falls.items() if fall is not None}
    if falls:
        lines += [
            "",
            "## What it has been through",
            "",
            "| | Fall | Back after |",
            "|---|---:|---:|",
        ]
        for name, fall in falls.items():
            back = (
                f"{(fall.recovered - fall.peak).days / DAYS_IN_A_YEAR:.1f} years"
                if fall.recovered is not None
                else "not yet"
            )
            lines.append(f"| {name} | {-fall.depth:.0%} | {back} |")

    lines += [
        "",
        "## Next to something else",
        "",
        "| | Moves like | Swings a year | Deepest fall |",
        "|---|---:|---:|---:|",
        _row("What I own", worth, value),
    ]
    if len(holdings) > 1 and not np.allclose(weights, equal):
        lines.append(
            _row("The same companies in equal parts", spread.independent(mine), _value(own, equal))
        )
    lines.append(_row("Oslo Børs", None, own[MARKET] / own[MARKET].iloc[0]))
    return "\n".join(lines) + "\n"
