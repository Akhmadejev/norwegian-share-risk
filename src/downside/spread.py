"""How many different things a set of shares really is.

Ten shares that go up and down together are not ten different things. This
file measures how much the companies move together, in three ways: one number
for what I own, the movements the companies share, and how both change over
the years.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Changes are counted from Friday to Friday. Day by day a share that trades seldom looks as if
# it moves on its own, only because its price is set at another time than the others.
WEEK = "W-FRI"
WEEKS_IN_A_YEAR = 52
# A window of two years. That is five weeks for each of the twenty established companies,
# which the numbers need to settle, and it is still short enough to show a crisis.
WINDOW_WEEKS = 2 * WEEKS_IN_A_YEAR
SHUFFLES = 200  # enough for the highest value that chance gives to settle
PICKS = 300  # random sets of companies of every size, enough for an even curve
NINE_IN_TEN = (0.05, 0.95)  # the band that nine in ten of the random sets are inside


def weekly_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """The change from one Friday to the next, for every company.

    It is the change in the logarithm of the price, which is close to the
    change in per cent and can be added up over the weeks.
    """
    return np.log(prices.resample(WEEK).last()).diff().iloc[1:]


def _independent(together: np.ndarray, weights: np.ndarray) -> float:
    each = np.sqrt(np.diag(together))
    return float((weights @ each) ** 2 / (weights @ together @ weights))


def independent(returns: pd.DataFrame, weights: pd.Series | None = None) -> float:
    """How many shares that never move together these are worth.

    Shares that never move together even each other out: with N of them that
    swing equally much, the whole swings as little as one share divided by the
    square root of N. So I look at how much less the whole swings than its
    shares do on average, and square it. Two shares that always move together
    give 1, and N that never do give N.

    Without weights every company counts the same.
    """
    together = returns.dropna().cov().to_numpy()
    if weights is None:
        shares = np.full(len(together), 1 / len(together))
    else:
        shares = weights.reindex(returns.columns).to_numpy(dtype=float)
        shares = shares / shares.sum()
    return _independent(together, shares)


def movements(returns: pd.DataFrame) -> tuple[np.ndarray, pd.DataFrame]:
    """The movements the companies share, from the strongest to the weakest.

    Every week can be written as a sum of movements that have nothing to do
    with each other, where the first is the one that explains most. They are
    the eigenvectors of how the companies move together, and the first
    answer is the share of all the movement that each one holds. The second
    has one column for every movement, with how much each company takes part
    in it. A company with a minus moves the other way.
    """
    together = returns.dropna().corr()
    sizes, parts = np.linalg.eigh(together.to_numpy())
    sizes, parts = sizes[::-1], parts[:, ::-1]
    parts = parts * np.where(parts.sum(axis=0) < 0, -1, 1)  # most companies on the plus side
    columns = pd.RangeIndex(1, len(sizes) + 1, name="movement")
    return sizes / len(sizes), pd.DataFrame(parts, index=together.index, columns=columns)


def by_chance(returns: pd.DataFrame, times: int = SHUFFLES, seed: int = 1) -> np.ndarray:
    """The same shares of the movement when nothing is shared, one row for every shuffle.

    The weeks of every company are put in a random order of their own. Each
    company still swings as much as it did, but whatever they did together is
    gone, so what is left is what chance alone gives.
    """
    rng = np.random.default_rng(seed)
    weeks = returns.dropna().to_numpy()
    rows = []
    for _ in range(times):
        sizes = np.linalg.eigvalsh(np.corrcoef(rng.permuted(weeks, axis=0).T))
        rows.append(sizes[::-1] / len(sizes))
    return np.array(rows)


def noise_limit(companies: int, weeks: int) -> float:
    """The largest share of the movement that pure noise gives, from random-matrix theory.

    When nothing is shared, the strength of the movements is spread out in a
    known way, the Marchenko-Pastur law, which physicists first used to tell
    real structure from noise in the energy levels of heavy nuclei. It has a
    sharp upper edge that only depends on how many companies and how many
    weeks there are. The shuffled companies should land close to it, which is
    a check of both.
    """
    return float((1 + np.sqrt(companies / weeks)) ** 2 / companies)


def stand_out(shares: np.ndarray, chance: np.ndarray) -> int:
    """How many movements are stronger than anything the shuffles gave."""
    return int((shares > chance.max()).sum())


def by_size(returns: pd.DataFrame, picks: int = PICKS, seed: int = 1) -> pd.DataFrame:
    """How many independent shares a random set of companies is worth, for every size of set."""
    rng = np.random.default_rng(seed)
    together = returns.dropna().cov().to_numpy()
    rows = {}
    for size in range(1, len(together) + 1):
        worth = []
        for _ in range(picks):
            chosen = rng.choice(len(together), size, replace=False)
            worth.append(_independent(together[np.ix_(chosen, chosen)], np.full(size, 1 / size)))
        low, high = np.quantile(worth, NINE_IN_TEN)
        rows[size] = {"typical": float(np.mean(worth)), "low": float(low), "high": float(high)}
    return pd.DataFrame(rows).T.rename_axis("companies")


def through_time(returns: pd.DataFrame, weeks: int = WINDOW_WEEKS) -> pd.Series:
    """The number of independent shares in the two years up to every week, in equal parts."""
    complete = returns.dropna()
    values = complete.to_numpy()
    equal = np.full(values.shape[1], 1 / values.shape[1])
    worth = {
        complete.index[end - 1]: _independent(np.cov(values[end - weeks : end].T), equal)
        for end in range(weeks, len(values) + 1)
    }
    return pd.Series(worth, name="independent")
