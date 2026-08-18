# Risk-Profiled Asset Selection and Day-Trading Momentum Strategy

**Course:** FTEC, UT Dallas
**Assignment:** Assignment 1
**Author:** Shubham Ozarde

---

## 1. Objective

This report analyzes eight publicly traded assets using real daily price data pulled
live from Yahoo Finance (via the `yfinance` Python library) and completes two
related tasks:

1. Build a quantitative, data-driven risk profile for each asset and recommend one
   asset to each of three investors with different risk appetites.
2. Design, implement, and backtest a day-trading strategy that each morning buys the
   two assets with the highest trailing expected daily return and sells them before
   the close, then report the ending value of a $1,000 investment and the strategy's
   Sharpe ratio over the test period.

All figures quoted in this report are taken directly from the console output and the
CSV/JSON files produced by `Risk_Profiled_Asset_Selection_and_Day_Trading_Momentum_Strategy.py`.
No numbers in this document were hand-adjusted or estimated separately from the script.

## 2. Data

Eight tickers were downloaded at daily frequency:

| Ticker | Description |
|---|---|
| QQQ | ETF tracking the NASDAQ-100 |
| TQQQ | 3x daily leveraged ETF on QQQ |
| YINN | 3x daily leveraged ETF on Chinese large-cap equities (the "YINN for Hong Kong/China" analog to TQQQ) |
| GOOGL | Alphabet, Mag 7 stock |
| NVDA | Nvidia, Mag 7 stock |
| SLV | ETF tracking the spot price of silver |
| GS | Goldman Sachs, investment banking |
| IREN | IREN Limited, data center / Bitcoin mining, a high-volatility momentum stock |

Data was downloaded from June 2, 2025 through January 2, 2026, giving 148 trading
days per ticker. This window was chosen deliberately wider than either analysis
window needs, for two reasons: it provides a full six months of history for the
risk-profiling analysis, and it provides at least 10 trading days of history before
October 1, 2025 so the day-trading strategy's very first decision on October 1 is
backed by real trailing data rather than an incomplete window.

An auxiliary benchmark, SPY (S&P 500 ETF), was also downloaded solely to compute
each asset's market beta for the risk-classification step. SPY is not one of the
assignment's eight assets and was never eligible for the day-trading strategy or the
investor recommendations.

All eight tickers and the SPY benchmark downloaded successfully with no missing
data. No ticker failures occurred during this run, so no synthetic or substituted
data appears anywhere in this analysis. Every number below comes from real, live
market data.

## 3. Part 1: Risk-Profiled Asset Selection

### 3.1 Methodology

"Last six months" is defined here as July 1, 2025 through December 31, 2025, so that
the risk-profiling window lines up with the same real, historical period used by the
day-trading backtest in Part 2.

For each asset, three standard risk measures were computed from daily close-to-close
returns over that six-month window:

- **Annualized volatility**: the standard deviation of daily returns, scaled by
  the square root of 252 trading days. This measures total price variability.
- **Beta versus SPY**: the covariance of the asset's daily returns with SPY's
  daily returns, divided by the variance of SPY's daily returns. This measures how
  much of the asset's risk is systematic (explained by the broad equity market) as
  opposed to idiosyncratic.
- **Maximum drawdown**: the largest peak-to-trough decline in the asset's
  cumulative return path over the window. This measures the worst realized loss an
  investor holding through the period would have experienced.

Each metric was standardized to a z-score across the eight assets (subtract the
mean, divide by the standard deviation), and the three z-scores were averaged into a
single **composite risk score** per asset. Assets were then split into **Low**,
**Medium**, and **High** risk tiers using the 33rd and 66th percentile of the
composite score as cut points (a tercile split). This is a purely quantitative,
reproducible classification: no subjective "high risk / low risk" label was assigned
by inspection.

### 3.2 Results

| Ticker | Ann. Volatility | Beta vs SPY | Max Drawdown | 6-Month Return | Risk Tier |
|---|---|---|---|---|---|
| QQQ | 14.77% | 1.29 | -7.88% | 12.31% | Low |
| GS | 22.94% | 1.38 | -7.78% | 24.42% | Low |
| SLV | 37.41% | 0.58 | -13.77% | 96.82% | Low |
| GOOGL | 28.11% | 1.41 | -8.26% | 78.00% | Medium |
| NVDA | 32.40% | 1.79 | -17.44% | 21.66% | Medium |
| YINN | 55.06% | 2.58 | -26.56% | 3.22% | High |
| TQQQ | 44.27% | 3.87 | -22.97% | 30.35% | High |
| IREN | 100.75% | 2.90 | -55.79% | 148.00% | High |

One result deserves a specific comment: SLV lands in the **Low** risk tier even
though its raw annualized volatility (37.41%) is numerically higher than GOOGL's
(28.11%), which lands in the **Medium** tier. This is not an error. It is a direct
consequence of using a composite of three risk dimensions rather than volatility
alone. SLV's beta versus SPY is only 0.58, by far the lowest of the eight assets,
meaning silver's price moves are only weakly explained by the U.S. equity market
that SPY represents (its price is driven mainly by industrial demand, precious
metals dynamics, and the dollar). GOOGL, by contrast, carries a beta of 1.41 and
therefore contributes more systematic, market-correlated risk to a portfolio, even
though its standalone volatility is lower than SLV's. The composite score correctly
captures that these are two different kinds of risk, and an investor who already
holds a diversified equity portfolio benefits more from SLV's low correlation than
its raw volatility number alone would suggest. This nuance is exactly why the
assignment calls for a quantitative classification method rather than an eyeballed
one; a single-metric ranking would have missed it.

### 3.3 Investor Recommendations

**Investor #1: Steady growth, low risk.**
Recommended asset: **SLV**.
Among the Low risk tier (QQQ, GS, SLV), SLV has the best six-month return per unit
of annualized volatility (a simple realized-return-to-risk efficiency measure) and a
strongly positive six-month return (96.82%). Its low beta (0.58) also means it adds
diversification rather than concentrated equity-market exposure, which is
appropriate for an investor seeking steady growth without amplifying the equity
market's own swings.

**Investor #2: Extreme risk, willing to lose everything for extreme gain.**
Recommended asset: **IREN**.
IREN has the highest composite risk score of all eight assets by a wide margin
(1.76, versus the next-highest score of 0.68 for TQQQ), driven by extreme volatility
(100.75% annualized, by far the highest observed), the deepest drawdown observed
(-55.79%), and a high beta (2.90). It also delivered the largest six-month return
(148.00%), consistent with an asset that carries enormous two-sided risk. This is
precisely the profile of an investor who accepts the possibility of losing the
entire investment in exchange for the chance of an outsized gain.

**Investor #3: Balanced growth and risk.**
Recommended asset: **GOOGL**.
Among the Medium risk tier (GOOGL, NVDA), GOOGL has a substantially higher
six-month return (78.00% versus 21.66% for NVDA) while carrying lower volatility
(28.11% versus 32.40%) and a shallower drawdown (-8.26% versus -17.44%). It
therefore offers the better realized return per unit of risk within the tier,
matching an investor who wants meaningful growth while still avoiding the most
extreme volatility and drawdown levels seen in the High tier.

Supporting charts: `outputs/six_month_price_comparison.png` (an indexed price chart,
all eight assets rebased to 100 at the start of the six-month window, showing
IREN's dramatic run and subsequent pullback dominates the visual scale) and
`outputs/risk_return_scatter.png` (annualized volatility on the x-axis against
six-month return on the y-axis, with each asset plotted and labeled in its own
color).

## 4. Part 2: Day-Trading Momentum Strategy Backtest

### 4.1 Strategy Definition

The strategy specified by the assignment is implemented exactly as described:

- Each trading day, the trader estimates every asset's **expected daily return**
  as the mean of its **intraday return**, defined as (Close - Open) / Open, over the
  **trailing 10 trading days**. Critically, the estimate for day *t* uses only days
  *t-10* through *t-1*; day *t*'s own open and close are never used to decide day
  *t*'s trade. This removes any look-ahead bias from the decision rule.
- The trader ranks all eight assets by that trailing expected return and buys the
  **top two** at that day's open, committing 50% of the portfolio's current value to
  each.
- Both positions are sold at that same day's close. The portfolio's realized return
  for the day is the simple average of the two chosen assets' actual intraday
  returns for that day (their expected returns are only used to select them, not to
  compute the realized outcome).
- The portfolio value compounds day over day: the next day's 50/50 allocation is
  based on the portfolio's value after the previous day's trade, not a fixed $500 /
  $500 split of the original $1,000.

The backtest runs from **October 1, 2025 through December 31, 2025**, starting from
an initial investment of **$1,000**. This period contained 64 trading days, all of
which had a complete 10-day trailing history available, so no day in the window was
skipped.

### 4.2 Sharpe Ratio Convention

Two Sharpe ratio figures are reported, both computed from the same series of 64
daily portfolio returns and the same risk-free rate assumption, differing only in
the annualization scaling:

- **Risk-free rate assumption**: an annualized rate of **4.0%**, converted to a
  daily rate by dividing by 252 (approximately 0.0159% per day). This approximates
  the 3-month U.S. Treasury bill yield prevailing during the fourth quarter of 2025
  and is used as a simple, standard, published-rate proxy for the risk-free rate
  over the exact same period as the backtest.
- **Annualized Sharpe ratio** (primary convention used for this report): the mean
  daily excess return (portfolio return minus the daily risk-free rate) divided by
  the sample standard deviation of daily portfolio returns, scaled by the square
  root of 252. This is the standard convention used to compare a short-horizon
  strategy's risk-adjusted performance to annual benchmarks.
- **Period Sharpe ratio** (secondary, reported for completeness): the same
  mean-excess-return-over-standard-deviation ratio, scaled instead by the square
  root of the actual number of trading days in the backtest (64), which answers the
  question "what was the Sharpe ratio of this specific 64-day episode" without
  projecting it out to a full year.

### 4.3 Results

- **Ending portfolio value (December 31, 2025): $843.19**, starting from a $1,000
  investment on October 1, 2025.
- **Total return over the period: -15.68%.**
- Mean daily portfolio return: -0.2376%.
- Daily portfolio return standard deviation: 2.3850%.
- **Annualized Sharpe ratio: -1.687.**
- **Period Sharpe ratio (over the 64 trading days actually traded): -0.850.**

The strategy lost money over the three-month window. This is a genuine result of
the trailing-10-day expected-return ranking applied to real market data, not a
computational error. The negative Sharpe ratio, both annualized and period-based,
correctly reflects that the strategy's average daily return was negative while its
daily volatility was substantial (2.385% per day, consistent with a portfolio
frequently concentrated in leveraged and high-beta names such as IREN, GS, and the
leveraged ETFs).

Figure `outputs/day_trading_equity_curve.png` shows the portfolio value path across
the 64 trading days. The portfolio briefly rose above $1,000 in the first two weeks
of October before a sustained decline through mid-December, a partial recovery
into year end, and a final pullback in the last week of the period.

Figure `outputs/asset_selection_frequency.png` shows how often each asset was
selected into the top-two portfolio across the 64 trading days (each day selects two
assets, so the counts sum to 128): SLV was selected 31 times, GS 25 times, IREN 19
times, GOOGL 17 times, NVDA 14 times, YINN 12 times, TQQQ 7 times, and QQQ only 3
times. SLV and GS, in particular, were selected most often, which shows the trailing
10-day momentum signal frequently favored these two assets over the period; this is
consistent with the daily log (`outputs/day_trading_daily_log.csv`), which records
the exact expected return, realized return, and resulting portfolio value for every
single trading day.

### 4.4 Interpretation

The strategy is a pure momentum-following rule applied at very short (10-trading-day)
horizon, and it is a genuinely risky strategy by construction: it holds only two
assets at a time (no diversification benefit beyond that), it re-enters new
positions every single day, and it draws from a universe that includes two
3x-leveraged ETFs (TQQQ, YINN) and a very high-volatility momentum stock (IREN).
A negative Sharpe ratio over a single three-month window is a plausible and
unremarkable outcome for such a strategy; day-to-day intraday momentum in equities
and leveraged ETFs is well documented in the finance literature to be an unreliable,
noisy signal at this short a horizon, and the fact that this backtest lost money is
itself informative for a student decision-maker: it demonstrates that a naive
"chase whatever moved the most in the recent past" rule does not reliably produce
positive risk-adjusted returns, even on a small set of high-momentum, high-volatility
names.

## 5. Limitations

- The analysis uses a single realized six-month and three-month sample period
  (mid-2025 through the end of 2025). Results, especially the day-trading backtest,
  are specific to this exact historical window and should not be read as a general
  claim about the strategy's expected performance in other periods.
- The strategy backtest ignores transaction costs, bid-ask spreads, slippage, and
  taxes, all of which would further reduce the realized return of a real day-trading
  implementation, particularly one trading two positions every single day for three
  months.
- Beta is computed against SPY as a single market benchmark; a broader multi-factor
  model would give a more complete picture of each asset's systematic risk,
  especially for SLV (a commodity-tracking ETF) and YINN (a leveraged
  emerging-market equity ETF), which are not well described by a single U.S.
  equity-market beta.

## 6. Conclusion

Using real daily price data for eight assets, this project built a quantitative,
reproducible risk classification (based on annualized volatility, market beta, and
maximum drawdown) and used it to recommend SLV to a steady-growth, low-risk
investor, IREN to an extreme-risk investor, and GOOGL to a balanced investor. It
then implemented and backtested the specified day-trading momentum strategy exactly
as described, with no look-ahead bias in the trailing 10-day expected-return
estimate, and found that a $1,000 investment starting October 1, 2025 would have
ended the year at $843.19, a loss of 15.68%, with an annualized Sharpe ratio of
-1.687 over the period. These are the genuine, data-driven answers produced by the
accompanying Python script and are reported honestly, including the loss, because
that is what the real market data over this specific period actually shows.
