# LinkedIn Project Portfolio Entry

## Title

Risk-Profiled Asset Selection and Day-Trading Momentum Strategy

## Description

Investors with different risk appetites need different assets, and short-horizon
trading rules need to be tested honestly against real data before anyone trusts them
with real money. I built an end-to-end quantitative analysis in Python that pulls
live daily price data for eight assets (QQQ, TQQQ, YINN, GOOGL, NVDA, SLV, GS, and
IREN) and answers both questions with real numbers instead of guesses.

On the risk side, I designed a composite risk score from three standard measures,
annualized volatility, market beta versus the S&P 500, and maximum drawdown, and
used it to classify each asset into a Low, Medium, or High risk tier without any
subjective judgment calls. That classification pointed to SLV for a steady-growth,
low-risk investor, IREN for an investor chasing extreme, high-variance gains, and
GOOGL for an investor seeking a balance of the two.

On the trading side, I implemented and backtested a day-trading rule end to end:
every morning, rank all eight assets by their trailing 10-day average intraday
return, buy the top two at the open with 50% of the portfolio in each, and sell
before the close. Backtested from October 1 to December 31, 2025 on real market
data, a $1,000 starting investment ended the period at $843.19, a 15.68% loss, with
an annualized Sharpe ratio of -1.687. Rather than dress that up, I treated the loss
as the finding: a short-horizon momentum rule applied to a small, leveraged-ETF-heavy
universe does not reliably produce positive risk-adjusted returns, and reporting
that honestly is more useful than a backtest engineered to look good.

The project also produces the full audit trail: every ticker's raw OHLC data, a
day-by-day trading log with the exact assets picked and their expected and realized
returns, and every chart shown in the writeup, so every number in the final report
traces back to a specific line of output from the script.

## Skills

Python, pandas, NumPy, matplotlib, yfinance, Quantitative Finance, Risk Management,
Portfolio Theory, Algorithmic Trading, Backtesting, Statistical Analysis, Sharpe
Ratio, Volatility Modeling, Financial Data Analysis, Time Series Analysis

## Media Recommendations

- **`outputs/six_month_price_comparison.png`**: an indexed line chart of all eight
  assets over the six-month window, rebased to 100 at the start. Strong opening
  visual since it immediately shows the dramatic dispersion in outcomes across the
  eight assets, including IREN's rise and pullback.
- **`outputs/day_trading_equity_curve.png`**: the $1,000 to $843.19 equity curve
  of the day-trading strategy across the full backtest. This is the single most
  important chart for the post, since it makes the honest result (a realized loss)
  immediately visible rather than buried in a table.
- **`outputs/risk_return_scatter.png`**: the risk-versus-return scatter plot
  supporting the three investor recommendations, good for a carousel slide that
  explains the risk classification logic visually.
- **`outputs/asset_selection_frequency.png`**: a bar chart of how often each asset
  was selected into the strategy's top two, useful for a slide on which assets
  actually drove the strategy's behavior day to day.
- A short screen recording or screenshot of the script's console output (the
  printed risk classification table and the final Sharpe ratio and portfolio value
  lines) works well as a "proof of work" image showing the analysis ran end to end
  on live data.
