"""What could one year look like?

Ten years hold only ten different calendar years, which is too few to say
what a bad year is. The simulation builds many possible years from the days
that did happen. It draws four-week stretches of real days and puts them
after one another, so that calm and nervous periods stay together the way
they do in the market.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 250
BLOCK = 20  # about four weeks


def one_year_outcomes(
    returns: pd.Series, *, runs: int = 10_000, block: int = BLOCK, seed: int = 1
) -> np.ndarray:
    """The return over one year in each of many simulated years."""
    rng = np.random.default_rng(seed)
    days = returns.to_numpy()
    blocks_per_year = -(-TRADING_DAYS // block)
    starts = rng.integers(0, len(days) - block + 1, size=(runs, blocks_per_year))
    picked = days[starts[:, :, None] + np.arange(block)]
    years = picked.reshape(runs, -1)[:, :TRADING_DAYS]
    return (1 + years).prod(axis=1) - 1
