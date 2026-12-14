"""12-1 sector momentum, the equal-weight and SPY benchmarks, and the backtest.

Run from the project root:  python -m src.strategy   (prints a hand-check)
"""
import pandas as pd

from src.data import BENCHMARK, SECTORS

LOOKBACK = 12   # signal window starts 12 months back...
SKIP = 1        # ...and ends 1 month back (skip the most recent month)
TOP_N = 3       # number of sectors held
COST = 0.0010   # 10 bps per dollar traded (buys and sells both count)


def momentum_signal(prices: pd.DataFrame) -> pd.DataFrame:
    """12-1 momentum at month-end t: price at t-1 / price at t-12 - 1.

    shift(k) moves each value k rows down, so row t sees the price from t-k.
    Only prices at or before t are used. The first 12 rows are NaN.
    """
    return prices.shift(SKIP) / prices.shift(LOOKBACK) - 1


def top_n_weights(signal: pd.DataFrame, n: int = TOP_N) -> pd.DataFrame:
    """Weight 1/n on the n highest signals, 0 elsewhere. Row t = chosen at t."""
    # Rank 1 = highest signal. method="first" breaks ties by column order,
    # and the columns are in the fixed ticker order XLB ... XLY.
    ranks = signal.rank(axis=1, ascending=False, method="first")
    weights = (ranks <= n).astype(float) / n
    weights.loc[signal.isna().any(axis=1)] = float("nan")  # no signal, no portfolio
    return weights


def backtest(target: pd.DataFrame, returns: pd.DataFrame, cost: float = COST):
    """Monthly backtest with drift and costs.

    target.loc[t] = weights chosen at the close of month t.
    returns.loc[t] = return earned during month t (from close t-1 to close t).
    Returns (results, held): results has gross, turnover and net returns per
    month; held is the weights actually held during each month.
    """
    # THE SHIFT: weights chosen at the close of month t are held during t+1.
    held = target.shift(1).dropna(how="all")
    rets = returns.loc[held.index, held.columns]
    assert rets.notna().all().all(), "missing return in a held month"

    gross = (held * rets).sum(axis=1)  # portfolio return before costs

    # During the month each position grows by (1 + its return), so by
    # month-end the weights have drifted to w * (1 + r) / (1 + portfolio return).
    drifted = (held * (1 + rets)).div(1 + gross, axis=0)

    # At the start of each month we trade from last month's drifted weights to
    # the new weights. Month one starts from cash (all zeros): buying the whole
    # portfolio counts as turnover 1.0.
    before = drifted.shift(1).fillna(0.0)
    turnover = (held - before).abs().sum(axis=1)

    # Costs are paid at the start of the month, and what's left earns the
    # gross return.
    net = (1 - cost * turnover) * (1 + gross) - 1

    results = pd.DataFrame({"gross": gross, "turnover": turnover, "net": net})
    return results, held


def run_all(prices: pd.DataFrame, returns: pd.DataFrame, cost: float = COST) -> dict:
    """Momentum strategy, equal-weight benchmark and SPY, over the same months."""
    signal = momentum_signal(prices[SECTORS])
    target = top_n_weights(signal)
    mom, mom_held = backtest(target, returns, cost)

    # Equal weight: 1/9 in each sector, starting in the same month as momentum.
    ew_target = pd.DataFrame(1 / len(SECTORS), index=target.index,
                             columns=SECTORS).where(target.notna())
    ew, _ = backtest(ew_target, returns, cost)

    spy = returns.loc[mom.index, BENCHMARK]  # buy-and-hold: no trades, no costs

    return {"signal": signal, "target": target, "held": mom_held,
            "momentum": mom, "equal_weight": ew, "spy": spy}


if __name__ == "__main__":
    from src.data import load

    prices, returns = load()
    out = run_all(prices, returns)
    fmt = "%Y-%m"
    print(f"Backtest months: {out['momentum'].index[0]:{fmt}} to "
          f"{out['momentum'].index[-1]:{fmt}}")

    # Hand-check: three consecutive formation months (all in the pre-2015 period).
    for month in ["2004-12", "2005-01", "2005-02"]:
        t = prices.index[prices.index.to_period("M") == pd.Period(month)][0]
        nxt = returns.index[returns.index.get_loc(t) + 1]  # the month the weights are held

        table = pd.DataFrame({
            "signal_12_1": out["signal"].loc[t],
            "chosen": out["target"].loc[t] > 0,
            "next_month_ret": returns.loc[nxt, SECTORS],
        }).sort_values("signal_12_1", ascending=False)

        chosen = table.index[table["chosen"]].tolist()
        row = out["momentum"].loc[nxt]
        print(f"\nSignal formed at {t.date()}, held during {nxt:{fmt}}")
        print(table.to_string(float_format=lambda x: f"{x:+.4f}"))
        print(f"Chosen: {chosen}")
        print(f"By hand: mean of chosen next-month returns = "
              f"{table.loc[chosen, 'next_month_ret'].mean():+.6f}")
        print(f"Backtest: gross {row.gross:+.6f}, turnover {row.turnover:.4f}, "
              f"net {row.net:+.6f}")