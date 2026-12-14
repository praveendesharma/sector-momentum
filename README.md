# Sector Momentum Rotation: An Honest Backtest

## Summary
A 12-1 momentum strategy across the 9 SPDR sector ETFs, with its rules fixed before testing, did not show a reliable edge over simply holding all 9 sectors in equal weight. From January 2015 to November 2026, after 10 bps trading costs, it returned 12.35% a year versus 11.73% for equal weight. That gap cannot be distinguished from zero (Newey-West t = 0.30), and the strategy trailed SPY (13.08%). It also trailed equal weight from 2000 to 2014 (6.04% vs 6.55% a year), though its worst drawdowns were shallower in both periods.

## Hypothesis
Sectors with the strongest returns over the past year, skipping the most recent month, keep outperforming the next month. This is the industry momentum effect described by Moskowitz & Grinblatt (1999).

- **Null hypothesis:** the strategy's mean monthly return, net of costs, equals that of an equal-weight portfolio of the same 9 sectors.
- **Primary test:** mean monthly excess return over equal weight, with a Newey-West t-stat.

The strategy, benchmark and test were all fixed before any data was loaded. No parameters were searched or tuned.

## Data
- **Universe:** XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY (the 9 original SPDR sector ETFs, launched December 1998). SPY is used for context.
- **Source:** daily Adjusted Close from yfinance 1.8.0 (`auto_adjust=False`), from 1998-12-01. Adjusted Close includes dividends, so returns are total returns.
- **Snapshot:** downloaded 2026-12-14 and cached in `data/prices.csv`. All results come from this file.
- **Month-ends:** the last actual trading day of each month. The month of the download (December 2026) is dropped because it is incomplete. That leaves 336 month-ends (Dec 1998 to Nov 2026) and no missing values.
- **Checks:** the most extreme monthly returns were compared with outside sources, for example XLK's best and worst months (Oct 2002 +24.8%, Feb 2001 -24.9%) and Apr/May 2026 (+20.0% and +19.8%). All are real market moves.

## Method
Let $P_{i,t}$ be the adjusted price of sector $i$ at month-end $t$, and $r_{i,t} = P_{i,t}/P_{i,t-1} - 1$ its return during month $t$.

**Signal (12-1 momentum)**, computed at month-end $t$ from prices up to $t-1$:

$$s_{i,t} = \frac{P_{i,t-1}}{P_{i,t-12}} - 1$$

**Target weights:** rank the 9 signals and put $w_{i,t} = 1/3$ on the top 3, 0 on the rest. Ties go to the earlier ticker alphabetically.

**Timing:** weights chosen at the close of month $t$ are held during month $t+1$:

$$R_{t+1} = \sum_i w_{i,t}\, r_{i,t+1}$$

The first holding month is January 2000.

**Drift:** during the month each position grows with its own return, so the weights at month-end are

$$\tilde w_{i,t+1} = \frac{w_{i,t}(1 + r_{i,t+1})}{1 + R_{t+1}}$$

**Turnover:** at each rebalance the portfolio trades from its drifted weights to the new target. The first month starts from cash, so its turnover is 1.

$$TO_t = \sum_i \left| w_{i,t} - \tilde w_{i,t} \right|$$

**Costs:** $c = 10$ bps per dollar traded, buys and sells both counted, paid at the start of the month:

$$R^{net}_{t+1} = (1 - c \cdot TO_t)(1 + R_{t+1}) - 1$$

**Benchmarks**
- *Equal weight:* 1/9 in each sector, rebalanced monthly, with the same drift and cost model.
- *SPY:* buy-and-hold, with no costs.

**Metrics**
- CAGR.
- Annualized volatility: monthly standard deviation × √12.
- Sharpe ratio: risk-free rate = 0, annualized.
- Maximum drawdown, from month-end values.
- Average monthly turnover.
- Mean monthly excess over equal weight, with a Newey-West t-stat (3 lags, Bartlett weights, fixed in advance). The Newey-West code is checked against statsmodels.

**Periods:** pre-2015 (2000-01 to 2014-12, 180 months) and post-2015 (2015-01 to 2026-11, 143 months), reported side by side.

## Results
Net of 10 bps costs:

| Period | Portfolio | CAGR | Volatility | Sharpe (rf = 0) | Max drawdown | Turnover / month |
|---|---|---|---|---|---|---|
| Pre-2015 | Momentum | 6.04% | 15.61% | 0.45 | -41.42% | 0.47 |
| | Equal weight | 6.55% | 14.91% | 0.50 | -49.15% | 0.03 |
| | SPY | 4.17% | 15.24% | 0.35 | -50.78% | – |
| Post-2015 | Momentum | 12.35% | 14.48% | 0.88 | -15.93% | 0.41 |
| | Equal weight | 11.73% | 14.42% | 0.84 | -23.60% | 0.03 |
| | SPY | 13.08% | 14.88% | 0.90 | -23.93% | – |

**Primary test:** momentum minus equal weight, mean monthly net return (Newey-West t-stat).

| Costs | Pre-2015 | Post-2015 |
|---|---|---|
| 0 bps | +0.013% (t = +0.09) | +0.086% (t = +0.56) |
| 10 bps | -0.032% (t = -0.21) | +0.047% (t = +0.30) |
| 20 bps | -0.076% (t = -0.51) | +0.007% (t = +0.05) |

![Growth of $1, net of costs](figures/cumulative.png)

**What this says:** no t-stat comes close to the usual bar of about 2, so the strategy's difference from equal weight looks like noise in both periods and at every cost level tested. Its shallower drawdowns are worth noting, but they come from one historical path with one setting. Costs of 10–20 bps per dollar traded remove most of its small return advantage. Momentum loses about 0.6% a year per 10 bps of cost, because it replaces roughly one of its three sectors every other month.

All metrics at all three cost levels are in `results/summary.csv` and `results/excess_vs_equal_weight.csv`.

## How I avoided look-ahead and selection bias
- **One setting, chosen in advance.** 12-1 and top 3 come from the literature. There was no parameter search, and the post-2015 period was run once and reported as it came out. The design was written down in `LOG.md` before any data was loaded.
- **The right benchmark.** Equal weight trades the same 9 sectors under the same cost model, so any difference comes from the ranking itself, not from market exposure or cap weighting.
- **A strict timing rule.** Weights chosen at month-end $t$ earn only month $t+1$'s returns, enforced in one line (`target.shift(1)`).
- **A look-ahead test that is shown to work.** `tests/test_lookahead.py` replaces all returns after a cutoff with random noise. It then checks that every weight and return up to the cutoff, and the weights for the month after it, are unchanged. It runs at 12 cutoffs.
  - Deliberately introducing a leak makes it fail at 8 of the 12 cutoffs: trading on the same month's close with no skip month.
  - Removing the shift alone does not make it fail, and that is correct. With the skip month, that version only uses prices up to the previous month-end, so it is a different strategy but not a leak.
- **Hand check.** For three consecutive months, the portfolio return was checked by hand against the average return of the 3 chosen sectors.
- **No hidden data problems.** Failed downloads are never cached, the incomplete current month is dropped, and missing prices are never filled forward.

## Limitations
- **Risk-free rate = 0.** Sharpe ratios are overstated, most in the high-rate early 2000s. The comparison with equal weight is unaffected because both are treated the same way.
- **Trading at the signal close.** Signals and trades use the same month-end close. That is achievable with market-on-close orders, but slightly optimistic.
- **Only 9 assets.** Holding 3 sectors is concentrated, and 9 sectors give the ranking little to choose from. About 15 and 12 years of monthly data also limit statistical power: a real but small edge could go undetected.
- **GICS reclassifications.** In 2016 real estate left XLF. In 2018 Alphabet and Meta left XLK, and Amazon left XLY, for the new Communication Services sector. So "XLK" holds different companies in 2010 and in 2020. XLRE and XLC are excluded to keep the universe constant.
- **yfinance data.** It is an unofficial source, and its adjusted prices can be revised. Results come from the 2026-12-14 snapshot.
- **Monthly drawdowns.** Drawdowns use month-end prices, so they understate losses within a month.
- **Hindsight.** The post-2015 period was not truly unseen. The market's history after 2015 was public knowledge when the setting was chosen.

## Next steps
- **Robustness grid:** lookbacks of 3/6/9/12 months, with and without the skip month, holding the top 1–4 sectors. Report the whole grid, not just the best result.
- **Sharpe in excess of T-bill rates,** using a real risk-free series.
- **Next-day execution:** signal at month-end, trade at the next day's close, to see whether results depend on trading at the same close.

## How to run
```bash
pip install -r requirements.txt
python -m src.data        # load data/prices.csv (downloads only if the file is missing) and print data checks
python -m pytest -q       # look-ahead test (12 cutoffs, synthetic data, no download needed)
python -m src.strategy    # hand-check printout for three months
python run.py             # writes results/*.csv and figures/cumulative.png
```
To re-download the data, delete `data/prices.csv` and `data/download_date.txt`. Results will then change slightly, because the data is revised and the latest month changes. `notebooks/exploration.ipynb` has charts for every step.

```
data/        prices.csv (daily Adj Close snapshot), download_date.txt
src/         data.py, strategy.py, metrics.py
tests/       test_lookahead.py
notebooks/   exploration.ipynb
results/     summary.csv, excess_vs_equal_weight.csv
figures/     cumulative.png
run.py, LOG.md, requirements.txt
```