"""A risk review of a set of holdings: how diversified, the year ahead, and the crises behind."""

from __future__ import annotations

import numpy as np
import pandas as pd

from downside import forecast, spread
from downside.backtest import backtest
from downside.fetch import COMPANIES, MARKET, SINCE_2005
from downside.history import deepest_fall, fall_within
from downside.prices import daily_returns, growth_of_one_krone, long_view
from downside.report import CRISES, in_words, short, yearly_volatility
from downside.var import LONG_WINDOW, scaled_past_losses

DAYS_IN_A_YEAR = 365.25


def holdings_from(items: list[str], amount: float) -> pd.Series:
    """Read the holdings from words like EQNR=30000, or just EQNR for equal weights of the amount.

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
    """The value of one krone kept at these weights, day by day."""
    returns = daily_returns(prices[list(weights.index)])
    return growth_of_one_krone((returns * weights).sum(axis=1), prices.index[0])


def _row(name: str, worth: float | None, value: pd.Series) -> str:
    bets = f"{worth:.1f}" if worth is not None else ""
    return (
        f"| {name} | {bets} | {yearly_volatility(value):.0%} | {-deepest_fall(value).depth:.0%} |"
    )


def review(prices: pd.DataFrame, holdings: pd.Series) -> str:
    """The review as text, for the days when all the holdings traded."""
    total = float(holdings.sum())
    weights = holdings / total
    own = prices[[MARKET, *holdings.index]].dropna()
    weeks = spread.weekly_returns(own)
    mine = weeks[list(holdings.index)]
    value = _value(own, weights)
    equal = pd.Series(1 / len(holdings), index=holdings.index)

    lines = [
        "# Risk review",
        "",
        f"{total:,.0f} kr in {in_words([short(ticker) for ticker in holdings.index])}, from "
        f"{own.index[0]:%B %Y} to {own.index[-1]:%B %Y}.",
        "This describes what has happened and is not investment advice.",
        "",
        "## Diversification",
        "",
    ]
    if len(holdings) > 1:
        worth = spread.independent(mine, weights)
        lines.append(
            f"The {len(holdings)} holdings have behaved like {worth:.1f} independent bets."
        )
    else:
        worth = 1.0
        lines.append("A single company is one bet.")
    market = np.log(own[MARKET].resample(spread.WEEK).last()).diff().dropna()
    shared = float(np.corrcoef((mine * weights).sum(axis=1), market)[0, 1] ** 2)
    lines.append(f"{shared:.0%} of the variance was shared with Oslo Børs.")
    if len(holdings) > 1:
        together = mine.corr()
        pairs = together.where(np.triu(np.ones(together.shape, dtype=bool), 1)).stack()
        first, second = pairs.idxmax()
        lines.append(
            f"The most correlated pair was {short(first)} and {short(second)}, at "
            f"{pairs.max():.2f}."
        )

    recent_weeks = mine.iloc[-spread.WINDOW_WEEKS :]
    ahead = forecast.yearly_swings(recent_weeks.cov().to_numpy(), weights.to_numpy())
    tests = forecast.test_forecasts(spread.weekly_returns(long_view(prices)[list(SINCE_2005)]))
    low, high = forecast.usual_range(tests)
    lines += [
        "",
        "## The year ahead",
        "",
        f"The last two years give a forecast volatility of {ahead:.0%} a year, which is about "
        f"{round(ahead * total, -2):,.0f} kr.",
        f"Out of sample, nine in ten such forecasts ended between {low:.1f} and {high:.1f} times "
        f"the forecast, which makes the range {ahead * low:.0%} to {ahead * high:.0%}.",
    ]
    days = daily_returns(value)
    at_risk = scaled_past_losses(days)
    if len(at_risk) >= LONG_WINDOW:
        tested = backtest("Scaled past losses", days, at_risk)
        lines += [
            f"The value at risk is {round(at_risk.iloc[-1] * total, -2):,.0f} kr, which is the "
            "loss that should be exceeded on one day in a hundred.",
            f"On these holdings that measure has been exceeded on {tested.breaches} days where it "
            f"promised {tested.expected:.0f}.",
        ]

    falls = {name: fall_within(value, first, last) for name, (first, last) in CRISES.items()}
    falls = {name: fall for name, fall in falls.items() if fall is not None}
    if falls:
        lines += ["", "## In the crises", "", "| | Fall | Back after |", "|---|---:|---:|"]
        for name, fall in falls.items():
            back = (
                f"{(fall.recovered - fall.peak).days / DAYS_IN_A_YEAR:.1f} years"
                if fall.recovered is not None
                else "not yet"
            )
            lines.append(f"| {name} | {-fall.depth:.0%} | {back} |")

    lines += [
        "",
        "## Benchmarks",
        "",
        "| | Independent bets | Volatility a year | Deepest fall |",
        "|---|---:|---:|---:|",
        _row("The portfolio", worth, value),
    ]
    if len(holdings) > 1 and not np.allclose(weights, equal):
        lines.append(
            _row("The same holdings in equal weights", spread.independent(mine), _value(own, equal))
        )
    lines.append(_row("Oslo Børs", None, own[MARKET] / own[MARKET].iloc[0]))
    world = prices.attrs["world"].loc[own.index[0] :]
    if len(world):
        later = (
            ""
            if world.index[0] <= own.index[0] + pd.Timedelta(days=7)
            else (f", from {world.index[0]:%Y}")
        )
        lines.append(_row(f"The world fund in kroner{later}", None, world / world.iloc[0]))
    return "\n".join(lines) + "\n"
