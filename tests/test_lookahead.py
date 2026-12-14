"""Look-ahead test: changing the future must not change the past.

Run from the project root:  python -m pytest -q
Uses synthetic prices, so it needs no download and always gives the same result.
"""
import numpy as np
import pandas as pd
import pytest

from src.data import TICKERS, monthly_returns
from src.strategy import run_all

# Returns after the cutoff get replaced. One cutoff is not enough: top-3
# membership is discrete, so noise in a single month may happen not to change
# the ranking. Checking 12 cutoffs makes it almost certain a leak shows up.
CUTOFFS = pd.date_range("2010-01-31", "2010-12-31", freq="ME")


def make_prices(returns: pd.DataFrame, start: pd.Timestamp) -> pd.DataFrame:
    """Rebuild month-end prices from returns, starting every ticker at 100."""
    first = pd.DataFrame(100.0, index=[start], columns=returns.columns)
    return pd.concat([first, 100 * (1 + returns).cumprod()])


def synthetic_data(seed: int) -> pd.DataFrame:
    """Random monthly returns for every ticker, Jan 1999 to Nov 2026."""
    idx = pd.date_range("1999-01-31", "2026-11-30", freq="ME")
    rng = np.random.default_rng(seed)
    return pd.DataFrame(rng.normal(0.008, 0.05, (len(idx), len(TICKERS))),
                        index=idx, columns=TICKERS)


def run(returns: pd.DataFrame) -> dict:
    prices = make_prices(returns, pd.Timestamp("1998-12-31"))
    return run_all(prices, monthly_returns(prices))


@pytest.mark.parametrize("cutoff", CUTOFFS, ids=lambda d: f"{d:%Y-%m}")
def test_future_noise_does_not_change_past(cutoff):
    original = synthetic_data(seed=1)

    # Replace every return after the cutoff with unrelated random noise.
    altered = original.copy()
    future = altered.index > cutoff
    altered.loc[future] = synthetic_data(seed=2).loc[future]

    a, b = run(original), run(altered)

    # Everything up to and including the cutoff month must be identical.
    pd.testing.assert_frame_equal(a["held"].loc[:cutoff], b["held"].loc[:cutoff])
    for name in ["momentum", "equal_weight"]:
        pd.testing.assert_frame_equal(a[name].loc[:cutoff], b[name].loc[:cutoff])
    pd.testing.assert_series_equal(a["spy"].loc[:cutoff], b["spy"].loc[:cutoff])

    # The key check: weights held in the month AFTER the cutoff are chosen at
    # the cutoff's close, so they must not change either. Without this line the
    # test cannot catch the most common leak (using month m's return to choose
    # month m's weights), because that leak only changes months after the cutoff.
    next_month = a["held"].index[a["held"].index > cutoff][0]
    pd.testing.assert_series_equal(a["held"].loc[next_month], b["held"].loc[next_month])

    # Sanity check: the noise really did change the later results.
    assert not a["momentum"].loc[cutoff:].iloc[1:].equals(b["momentum"].loc[cutoff:].iloc[1:])