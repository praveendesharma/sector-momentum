# Research log: sector momentum backtest
## Pre-committed design (written before loading data)
- Setting: 12-1 momentum, top 3 of 9 SPDR sectors, equal weight, monthly. From the literature (Moskowitz & Grinblatt 1999), not chosen from data.
- No parameter search. Results reported pre-2015 and post-2015 whatever they show.
- Costs: 10 bps x sum|target - drifted weights|, same for equal-weight benchmark.
- Primary benchmark: equal weight of the 9 sectors. SPY for context.
- Primary test: mean monthly excess vs equal weight, Newey-West t-stat.
## Known limitations (accepted)
Risk-free = 0; trades at signal close; 9 assets only; GICS 2016/2018 changes; yfinance data.
## Notes during build
- 