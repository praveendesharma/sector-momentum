"""Performance metrics for monthly return series.

All inputs are monthly simple returns (0.01 = 1%). Annualized figures assume 12 months a year.
"""
import numpy as np
import pandas as pd

MONTHS = 12
NW_LAGS = 3  # Newey-West lag, fixed in advance (not tuned)


def cagr(r: pd.Series) -> float:
    """Compound annual growth rate: the constant yearly return giving the same end wealth."""
    growth = (1 + r).prod()
    return growth ** (MONTHS / len(r)) - 1


def ann_vol(r: pd.Series) -> float:
    """Annualized volatility: monthly standard deviation x sqrt(12)."""
    return r.std(ddof=1) * np.sqrt(MONTHS)


def sharpe(r: pd.Series) -> float:
    """Annualized Sharpe ratio with risk-free rate = 0 (a stated simplification)."""
    return r.mean() * MONTHS / ann_vol(r)


def max_drawdown(r: pd.Series) -> float:
    """Worst fall from a previous peak, using month-end values (e.g. -0.35 = -35%)."""
    wealth = (1 + r).cumprod()
    # The peak includes the starting $1, so a loss in month one counts as a drawdown.
    peak = wealth.cummax().clip(lower=1.0)
    return (wealth / peak - 1).min()


def newey_west_tstat(x: pd.Series, lags: int = NW_LAGS) -> float:
    """t-stat of the mean of x, with a standard error robust to autocorrelation.

    Ordinary t-stats assume each month is independent. Newey-West adds the first
    `lags` autocovariances, down-weighted linearly (Bartlett weights 1 - k/(lags+1)),
    so a series that drifts in streaks does not look more certain than it is.
    """
    d = x.to_numpy() - x.mean()
    n = len(d)
    var = d @ d / n  # lag-0 term: the ordinary variance
    for k in range(1, lags + 1):
        gamma_k = d[k:] @ d[:-k] / n  # covariance between x_t and x_{t-k}
        var += 2 * (1 - k / (lags + 1)) * gamma_k
    return x.mean() / np.sqrt(var / n)


def summarize(r: pd.Series, turnover: pd.Series | None = None) -> dict:
    """All headline metrics for one monthly return series."""
    return {
        "months": len(r),
        "cagr": cagr(r),
        "ann_vol": ann_vol(r),
        "sharpe_rf0": sharpe(r),
        "max_drawdown": max_drawdown(r),
        "avg_turnover": turnover.mean() if turnover is not None else np.nan,
    }