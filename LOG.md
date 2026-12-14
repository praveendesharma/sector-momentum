# Build log: sector momentum backtest
## Pre-committed design (written before loading data)
- Setting: 12-1 momentum, top 3 of 9 SPDR sectors, equal weight, monthly. From the literature (Moskowitz & Grinblatt 1999), not chosen from data.
- No parameter search. Results reported pre-2015 and post-2015 whatever they show.
- Costs: 10 bps x sum|target - drifted weights|, same for equal-weight benchmark.
- Primary benchmark: equal weight of the 9 sectors. SPY for context.
- Primary test: mean monthly excess vs equal weight, Newey-West t-stat.
## Known limitations (accepted)
Risk-free = 0; trades at signal close; 9 assets only; GICS 2016/2018 changes; yfinance data.
## Notes during build
- Fixed before any results, not listed above: ties broken by fixed ticker order (XLB...XLY); Newey-West lag = 3; data from 1998-12-01 so the first 12-1 signal (Dec 1999) has 12 prior months.
- Data: the first download attempt cached an empty file because yfinance reports failures without raising an error. Added a check that refuses to cache unless every ticker has data.
- Data: XLY failed with "database is locked" (yfinance's threaded downloads collide on its SQLite timezone cache). Fixed with threads=False.
- Data: the incomplete month (Dec 2026) is dropped, using the recorded download date. Result: 336 month-ends (Dec 1998 to Nov 2026), no missing values.
- Data: checked extreme months against outside sources: XLK Apr/May 2026 (+20.0%/+19.8%), XLK best/worst months (Oct 2002 +24.8%, Feb 2001 -24.9%), XLP Oct 2026 (+10.9%). All real market moves, not data errors.
- Look-ahead test: the first version (compare everything up to the cutoff) could not catch a same-month leak, because that leak only changes results after the cutoff. Added a check on the weights held the month after the cutoff, and 12 cutoffs instead of 1 (top-3 membership is discrete, so one month of noise may not reorder it).
- Look-ahead test shown to catch a real leak: removing the shift AND setting skip = 0 fails 8 of 12 cutoffs. Removing the shift alone passes, correctly: the skip month already lags the signal, so that version is an honest 11-month signal, not a leak.
- Newey-West t-stat checked against statsmodels: same to 6 decimals.

## Results (2026-12-14)
Data snapshot downloaded 2026-12-14. Costs 10 bps per dollar traded.

| Period | Portfolio | CAGR | Vol | Sharpe (rf=0) | Max DD | Turnover/mo |
|---|---|---|---|---|---|---|
| Pre-2015 (2000-01 to 2014-12) | Momentum | 6.04% | 15.61% | 0.45 | -41.42% | 0.47 |
| | Equal weight | 6.55% | 14.91% | 0.50 | -49.15% | 0.03 |
| | SPY | 4.17% | 15.24% | 0.35 | -50.78% | - |
| Post-2015 (2015-01 to 2026-11) | Momentum | 12.35% | 14.48% | 0.88 | -15.93% | 0.41 |
| | Equal weight | 11.73% | 14.42% | 0.84 | -23.60% | 0.03 |
| | SPY | 13.08% | 14.88% | 0.90 | -23.93% | - |

Primary test, momentum minus equal weight (mean monthly net return, Newey-West t-stat):

| Costs | Pre-2015 | Post-2015 |
|---|---|---|
| 0 bps | +0.013%, t = +0.09 | +0.086%, t = +0.56 |
| 10 bps | -0.032%, t = -0.21 | +0.047%, t = +0.30 |
| 20 bps | -0.076%, t = -0.51 | +0.007%, t = +0.05 |

**Conclusion:** No statistically detectable edge over equal weight in either period, at any cost level tested (all |t| < 0.6, far below about 2). Momentum's drawdowns were shallower in both periods, but that is one historical path with one setting, and its small return edge is mostly gone at 10-20 bps.

**Sanity checks passed:** all three curves start at $1 in Jan 2000; returns fall steadily as costs rise (about 0.6%/yr per 10 bps for momentum, roughly 0.47 turnover x 10 bps x 12); SPY identical at every cost level; SPY pre-2015 CAGR (4.2%) in line with the S&P 500's total return over 2000-2014.

**Not done (out of scope for this version):** risk-free rate, parameter grid, next-day execution test, subperiod and rolling analysis, bootstrap intervals

Added after results: drawdowns use month-end prices, so they understate intra-month losses; the post-2015 period was not truly unseen, since its market history (e.g. tech's run) was known when the setting was chosen.