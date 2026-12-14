"""Run the full backtest and write results/ and figures/.

Run from the project root:  python run.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # draw to files, no window needed
import matplotlib.pyplot as plt
import pandas as pd

from src.data import load
from src.metrics import NW_LAGS, newey_west_tstat, summarize
from src.strategy import run_all

COSTS_BPS = [0, 10, 20]  # 10 is the main case; 0 and 20 show sensitivity
MAIN_BPS = 10
PERIODS = {"pre-2015": slice("2000-01", "2014-12"), "post-2015": slice("2015-01", None)}
NAMES = {"momentum": "Momentum 12-1, top 3", "equal_weight": "Equal weight (9 sectors)",
         "spy": "SPY buy-and-hold"}
COLORS = {"momentum": "#008a17", "equal_weight": "#257de0", "spy": "#ec4647"}


def evaluate(out: dict, cost_bps: int) -> tuple[list[dict], list[dict]]:
    """Metrics rows and excess-vs-equal-weight rows for one cost level."""
    mom, ew, spy = out["momentum"], out["equal_weight"], out["spy"]
    rows, excess_rows = [], []
    for period, months in PERIODS.items():
        # SPY is buy-and-hold: no trading, so no turnover or costs.
        for name, r, to in [("momentum", mom["net"], mom["turnover"]),
                            ("equal_weight", ew["net"], ew["turnover"]),
                            ("spy", spy, None)]:
            stats = summarize(r.loc[months], None if to is None else to.loc[months])
            rows.append({"cost_bps": cost_bps, "period": period, "portfolio": name, **stats})

        # The main test: monthly net return of momentum minus equal weight.
        diff = (mom["net"] - ew["net"]).loc[months]
        excess_rows.append({
            "cost_bps": cost_bps, "period": period, "months": len(diff),
            "mean_monthly_excess": diff.mean(),
            "nw_tstat": newey_west_tstat(diff),
            "share_of_months_ahead": (diff > 0).mean(),
        })
    return rows, excess_rows


def plot_cumulative(out: dict, path: Path) -> None:
    """Growth of $1 after costs, log scale, with a line at the start of 2015."""
    series = {"momentum": out["momentum"]["net"], "equal_weight": out["equal_weight"]["net"],
              "spy": out["spy"]}
    start = series["spy"].index[0] - pd.offsets.MonthEnd(1)  # Dec 1999: everyone starts at $1

    fig, ax = plt.subplots(figsize=(10, 5.5))
    for key, r in series.items():
        wealth = pd.concat([pd.Series([1.0], index=[start]), (1 + r).cumprod()])
        ax.plot(wealth.index, wealth, color=COLORS[key], lw=2,
                ls="--" if key == "spy" else "-", label=NAMES[key])
        ax.annotate(f"${wealth.iloc[-1]:.2f}", (wealth.index[-1], wealth.iloc[-1]),
                    xytext=(6, 0), textcoords="offset points", va="center", fontsize=9)

    split = pd.Timestamp("2014-12-31")  # wealth at the end of Dec 2014 = start of Jan 2015
    ax.axvline(split, color="#191919", lw=1, ls=":")
    ax.text(split, 0.98, "  2015-01: post-2015 period starts", transform=ax.get_xaxis_transform(),
            va="top", fontsize=9, color="#666666")

    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(lambda y, _: f"${y:g}")
    ax.set_title(f"Growth of $1, net of {MAIN_BPS} bps costs (log scale)", loc="left",
                 fontweight="bold")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#999999")
    ax.grid(color="#ececec")
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def main() -> None:
    prices, returns = load()
    Path("results").mkdir(exist_ok=True)
    Path("figures").mkdir(exist_ok=True)

    rows, excess_rows, main_out = [], [], None
    for bps in COSTS_BPS:
        out = run_all(prices, returns, cost=bps / 10_000)
        r, e = evaluate(out, bps)
        rows += r
        excess_rows += e
        if bps == MAIN_BPS:
            main_out = out

    summary = pd.DataFrame(rows)
    excess = pd.DataFrame(excess_rows)
    summary.to_csv("results/summary.csv", index=False)
    excess.to_csv("results/excess_vs_equal_weight.csv", index=False)
    plot_cumulative(main_out, Path("figures/cumulative.png"))

    # ---- print ----
    pd.set_option("display.width", 120)
    pct = lambda x: f"{x:.2%}"
    fmt = {"cagr": pct, "ann_vol": pct, "max_drawdown": pct,
           "sharpe_rf0": "{:.2f}".format, "avg_turnover": "{:.2f}".format}

    mom = main_out["momentum"]
    print(f"Backtest {mom.index[0]:%Y-%m} to {mom.index[-1]:%Y-%m}. "
          f"Sharpe uses risk-free = 0. Newey-West lags = {NW_LAGS}.\n")

    main = summary[summary.cost_bps == MAIN_BPS].drop(columns="cost_bps")
    print(f"MAIN TABLE ({MAIN_BPS} bps per dollar traded)")
    print(main.set_index(["period", "portfolio"]).to_string(formatters=fmt))

    print("\nMOMENTUM MINUS EQUAL WEIGHT (monthly net returns)")
    print(excess.set_index(["cost_bps", "period"]).to_string(formatters={
        "mean_monthly_excess": lambda x: f"{x:+.3%}", "nw_tstat": "{:+.2f}".format,
        "share_of_months_ahead": pct}))

    print("\nCOST SENSITIVITY (momentum and equal weight; SPY has no costs)")
    sens = summary[summary.portfolio != "spy"].pivot_table(
        index=["period", "portfolio"], columns="cost_bps", values=["cagr", "sharpe_rf0"])
    sens = sens.reindex(list(PERIODS), level="period")  # pre-2015 first, not alphabetical
    print(sens.to_string(float_format=lambda x: f"{x:.4f}"))

    print("\nWrote results/summary.csv, results/excess_vs_equal_weight.csv, "
          "figures/cumulative.png")


if __name__ == "__main__":
    main()