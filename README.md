# Risk-Profiled Asset Selection and Day-Trading Momentum Strategy

FTEC Assignment 1. A quantitative analysis of eight assets (QQQ, TQQQ, YINN,
GOOGL, NVDA, SLV, GS, IREN) that (1) builds a data-driven risk classification and
recommends one asset to each of three investor risk profiles, and (2) backtests a
day-trading momentum strategy on real market data.

## Folder Contents

- `Risk_Profiled_Asset_Selection_and_Day_Trading_Momentum_Strategy.py`: the single
  script that downloads the data, runs both parts of the analysis, prints all
  results, and saves every CSV and chart into `outputs/`.
- `Word_Document_Content.md`: the full academic report content (methodology,
  results, and discussion), ready to paste into Word.
- `LinkedIn_Project_Portfolio_Entry.md`: a portfolio-ready LinkedIn project entry
  (title, description, skills, media recommendations).
- `outputs/`: every CSV and PNG the script generates, described below.

## Requirements

- Python 3.10 or newer
- Packages: `yfinance`, `pandas`, `numpy`, `matplotlib`

Install with:

```
pip install yfinance pandas numpy matplotlib
```

## How to Run

From this folder:

```
python Risk_Profiled_Asset_Selection_and_Day_Trading_Momentum_Strategy.py
```

The script requires a live internet connection because it downloads real daily
price data from Yahoo Finance via `yfinance` at run time. It takes under a minute
to run. All results print to the console and are also written to `outputs/`. The
script uses no random number generation anywhere, so re-running it against the same
downloaded price history reproduces identical numbers every time; this was verified
by running the script twice and confirming the printed results matched exactly.

## Outputs Generated

- `raw_prices_<TICKER>.csv`: raw daily OHLCV data for each of the eight assets.
- `combined_close_prices.csv`: close prices for all eight assets, one file.
- `intraday_returns_all_assets.csv`: daily (Close - Open) / Open for every asset
  over the full downloaded date range, the input to the day-trading strategy.
- `risk_classification.csv`: annualized volatility, beta vs. SPY, max drawdown,
  six-month return, composite risk score, and risk tier for each asset.
- `investor_recommendations.json`: the asset recommended to each of the three
  investor profiles.
- `day_trading_daily_log.csv`: a day-by-day record of the two assets selected by
  the strategy, their trailing expected returns, their realized returns, and the
  resulting portfolio value, for every trading day in the backtest.
- `day_trading_equity_curve.csv`: the portfolio value time series.
- `summary_results.json` / `summary_results.csv`: every headline number produced
  by the script in one place, used to cross-check the report and LinkedIn entry.
- `six_month_price_comparison.png`: indexed six-month price chart for all eight
  assets.
- `risk_return_scatter.png`: risk vs. six-month return scatter plot.
- `day_trading_equity_curve.png`: the strategy's equity curve chart.
- `asset_selection_frequency.png`: how often each asset was picked by the strategy.

## Results Summary

**Risk-profiled investor recommendations** (six-month window, July 1 to December
31, 2025, quantitative risk score based on annualized volatility, beta vs. SPY, and
maximum drawdown):

| Investor | Recommended Asset | Risk Tier |
|---|---|---|
| #1: Steady growth, low risk | SLV | Low |
| #2: Extreme risk, extreme potential gain | IREN | High |
| #3: Balanced growth and risk | GOOGL | Medium |

**Day-trading momentum strategy backtest** (October 1 to December 31, 2025, top-2
assets by trailing 10-day expected intraday return, 50/50 allocation, buy at open,
sell at close, $1,000 starting investment):

- Ending portfolio value: **$843.19**
- Total return: **-15.68%**
- Annualized Sharpe ratio: **-1.687** (4.0% annual risk-free rate assumption)
- Period Sharpe ratio (over the 64 trading days actually traded): **-0.850**

The strategy lost money over this specific real-world period. This is reported as
the genuine result of the backtest, not adjusted or hidden, and is discussed in
`Word_Document_Content.md`.

## Data Availability Note

All eight required tickers (QQQ, TQQQ, YINN, GOOGL, NVDA, SLV, GS, IREN) and the
auxiliary SPY benchmark used for beta calculation downloaded successfully on every
run, with no retries needed. No ticker failed to download and no synthetic or
substituted data was used anywhere in this project.
