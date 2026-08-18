"""
Risk-Profiled Asset Selection and Day-Trading Momentum Strategy
==================================================================

FTEC Assignment 1 - UT Dallas

This script performs two related pieces of analysis on real daily market
data pulled live through yfinance:

  PART 1 - RISK-PROFILED ASSET SELECTION
      Downloads ~7 months of daily OHLC data for eight tickers
      (QQQ, TQQQ, YINN, GOOGL, NVDA, SLV, GS, IREN), computes a
      quantitative risk score for each asset (annualized volatility,
      market beta vs. SPY, and maximum drawdown), and uses that score
      plus realized six-month return to recommend one asset for each
      of three investor risk profiles:
          Investor #1 - Steady growth, low risk
          Investor #2 - Extreme risk, extreme potential gain
          Investor #3 - Balanced growth and risk

  PART 2 - DAY-TRADING MOMENTUM STRATEGY BACKTEST
      Implements and backtests the day-trading rule specified in the
      assignment: each trading day, rank all eight assets by their
      trailing 10-trading-day mean intraday return (Close-Open)/Open,
      buy the top two assets at the open with 50% of the portfolio
      each, and sell at the close. The strategy is backtested from
      October 1, 2025 through December 31, 2025 starting from a
      $1,000 initial investment. The script reports the ending
      portfolio value and the Sharpe ratio of the strategy over the
      period (both convention (annualized) and a period Sharpe are
      reported; see the "SHARPE RATIO CONVENTION" section below).

All numbers printed by this script are also written to
outputs/summary_results.json and outputs/summary_results.csv so that
the report (Word_Document_Content.md) and the LinkedIn entry can be
cross-checked against the script's actual output.

No random number generation is used anywhere in this script. Every
number produced here is deterministic given the downloaded price
history, so re-running the script (with the same underlying market
data) reproduces identical results.

Author: Shubham Ozarde
"""

import json
import time
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # headless backend, no display needed to save PNGs
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import yfinance as yf

warnings.filterwarnings("ignore", category=FutureWarning)

# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------

PROJECT_NAME = "Risk_Profiled_Asset_Selection_and_Day_Trading_Momentum_Strategy"

# The eight assets required by the assignment.
TICKERS = ["QQQ", "TQQQ", "YINN", "GOOGL", "NVDA", "SLV", "GS", "IREN"]

# SPY is downloaded only as an auxiliary market benchmark to compute beta
# for the risk classification in Part 1. It is NOT one of the eight
# assignment assets and is never eligible for the day-trading strategy or
# the investor recommendations.
BENCHMARK = "SPY"

# Data window. We pull well beyond the strict backtest window so that:
#   (a) the "last six months" analysis has a full six months of history, and
#   (b) the day-trading backtest has 10 trading days of history BEFORE
#       October 1, 2025 to seed the very first expected-return estimate
#       (no look-ahead bias on day 1 of the backtest).
DATA_START = "2025-06-02"
DATA_END = "2026-01-02"   # yfinance end date is exclusive; captures through Dec 31, 2025

# The "last six months" window used for the risk-profiling / asset-selection
# analysis. We anchor this to the six months ending December 31, 2025, so
# that the risk-profiling window and the day-trading backtest window
# (Oct 1 - Dec 31, 2025) describe the same real, historical period.
SIX_MONTH_START = "2025-07-01"
SIX_MONTH_END = "2025-12-31"

# Day-trading backtest window, exactly as specified in the assignment.
BACKTEST_START = "2025-10-01"
BACKTEST_END = "2025-12-31"

INITIAL_INVESTMENT = 1000.0
LOOKBACK_DAYS = 10          # trailing trading days used to estimate expected return
TOP_N_ASSETS = 2             # number of assets held each day
TRADING_DAYS_PER_YEAR = 252

# Sharpe ratio convention (see "SHARPE RATIO CONVENTION" section further
# down for the full justification). We assume an annualized risk-free
# rate of 4.0%, which approximates the 3-month U.S. Treasury bill yield
# during Q4 2025, and annualize the Sharpe ratio using the standard
# sqrt(252) scaling of daily returns.
ANNUAL_RISK_FREE_RATE = 0.04
DAILY_RISK_FREE_RATE = ANNUAL_RISK_FREE_RATE / TRADING_DAYS_PER_YEAR

# Output locations
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

# Fixed, colorblind-safe categorical palette (Okabe-Ito-derived 8-hue set),
# assigned in a FIXED order to tickers so the same ticker always gets the
# same color across every chart in this project.
TICKER_COLORS = {
    "QQQ":   "#2a78d6",  # blue
    "TQQQ":  "#eb6834",  # orange
    "YINN":  "#1baf7a",  # aqua
    "GOOGL": "#eda100",  # yellow
    "NVDA":  "#e87ba4",  # magenta
    "SLV":   "#008300",  # green
    "GS":    "#4a3aa7",  # violet
    "IREN":  "#e34948",  # red
}
CHART_SURFACE = "#fcfcfb"
CHART_TEXT_PRIMARY = "#0b0b0b"
CHART_TEXT_MUTED = "#898781"
CHART_GRIDLINE = "#e1e0d9"

plt.rcParams.update({
    "figure.facecolor": CHART_SURFACE,
    "axes.facecolor": CHART_SURFACE,
    "axes.edgecolor": CHART_GRIDLINE,
    "axes.labelcolor": CHART_TEXT_PRIMARY,
    "text.color": CHART_TEXT_PRIMARY,
    "xtick.color": CHART_TEXT_MUTED,
    "ytick.color": CHART_TEXT_MUTED,
    "grid.color": CHART_GRIDLINE,
    "font.size": 10.5,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
})


# ---------------------------------------------------------------------------
# PART 0 - DATA DOWNLOAD
# ---------------------------------------------------------------------------

def download_ticker(symbol, start, end, max_retries=3, pause_seconds=2.0):
    """Download daily OHLC data for one symbol with a small retry loop.

    Returns a DataFrame with columns [Open, High, Low, Close, Volume] indexed
    by trading date, or None if the download genuinely fails after retries.
    """
    for attempt in range(1, max_retries + 1):
        try:
            df = yf.Ticker(symbol).history(
                start=start, end=end, interval="1d", auto_adjust=False
            )
            if df is None or df.empty:
                raise ValueError("empty response")
            df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
            df.index = pd.to_datetime(df.index.date)
            df.index.name = "Date"
            return df
        except Exception as exc:  # noqa: BLE001 - we want to catch and retry broadly here
            print(f"  [retry {attempt}/{max_retries}] {symbol} download failed: {exc}")
            if attempt < max_retries:
                time.sleep(pause_seconds)
    return None


def download_all(symbols, start, end):
    """Download all symbols, returning (data_dict, failed_list)."""
    data = {}
    failed = []
    for sym in symbols:
        print(f"Downloading {sym} ({start} to {end}) ...")
        df = download_ticker(sym, start, end)
        if df is None:
            print(f"  ** FAILED: could not download {sym} after retries. "
                  f"This ticker will be documented as unavailable and excluded "
                  f"from downstream analysis (no synthetic data substituted). **")
            failed.append(sym)
        else:
            print(f"  OK: {len(df)} trading days retrieved.")
            data[sym] = df
    return data, failed


# ---------------------------------------------------------------------------
# PART 1 - RISK-PROFILED ASSET SELECTION
# ---------------------------------------------------------------------------

def compute_risk_metrics(price_data, benchmark_returns, window_start, window_end):
    """Compute annualized volatility, beta vs. benchmark, max drawdown, and
    six-month cumulative return for each ticker over [window_start, window_end].

    All metrics use close-to-close daily returns, which is the standard
    convention for measuring holding-period investment risk (as opposed to
    the intraday open-to-close return used later for the day-trading rule).
    """
    rows = []
    for sym, df in price_data.items():
        window = df.loc[window_start:window_end]
        if len(window) < 20:
            print(f"  WARNING: {sym} has only {len(window)} trading days in the "
                  f"six-month window; risk metrics may be less reliable.")
        close = window["Close"]
        daily_ret = close.pct_change().dropna()

        ann_vol = daily_ret.std(ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR)

        # Beta vs benchmark: align dates, run a simple covariance/variance beta.
        aligned = pd.concat([daily_ret, benchmark_returns], axis=1, join="inner")
        aligned.columns = ["asset", "bench"]
        if len(aligned) > 5 and aligned["bench"].var() > 0:
            beta = aligned["asset"].cov(aligned["bench"]) / aligned["bench"].var()
        else:
            beta = np.nan

        # Max drawdown over the window.
        cum = (1 + daily_ret).cumprod()
        running_max = cum.cummax()
        drawdown = cum / running_max - 1.0
        max_dd = drawdown.min()

        six_month_return = close.iloc[-1] / close.iloc[0] - 1.0

        rows.append({
            "Ticker": sym,
            "AnnualizedVolatility": ann_vol,
            "Beta_vs_SPY": beta,
            "MaxDrawdown": max_dd,
            "SixMonthReturn": six_month_return,
            "TradingDaysObserved": len(window),
        })
    return pd.DataFrame(rows).set_index("Ticker")


def classify_risk(metrics_df):
    """Build a composite risk score from z-scored volatility, |beta|, and
    |max drawdown|, then split assets into Low / Medium / High risk tiers
    using tercile cut points. Returns metrics_df with RiskScore and
    RiskTier columns appended.
    """
    df = metrics_df.copy()

    def zscore(s):
        return (s - s.mean()) / s.std(ddof=1)

    vol_z = zscore(df["AnnualizedVolatility"])
    beta_z = zscore(df["Beta_vs_SPY"].abs())
    dd_z = zscore(df["MaxDrawdown"].abs())

    df["RiskScore"] = (vol_z + beta_z + dd_z) / 3.0

    q1, q2 = df["RiskScore"].quantile([1 / 3, 2 / 3])

    def tier(score):
        if score <= q1:
            return "Low"
        elif score <= q2:
            return "Medium"
        else:
            return "High"

    df["RiskTier"] = df["RiskScore"].apply(tier)
    return df.sort_values("RiskScore")


def select_investor_assets(risk_df):
    """Pick one asset per investor profile from the risk-classified table.

    Investor #1 (steady growth, low risk): among the Low-risk tier, choose
        the asset with the best return-per-unit-of-volatility (steadiest
        realized growth), requiring a non-negative six-month return if one
        exists in that tier.
    Investor #2 (extreme risk, extreme potential gain): among the High-risk
        tier, choose the asset with the single highest composite risk score
        (the most extreme risk profile), since this investor is explicitly
        optimizing for risk/upside magnitude, not for a positive expected
        return.
    Investor #3 (balanced growth and risk): among the Medium-risk tier,
        choose the asset with the best return-per-unit-of-volatility, i.e.
        the most efficient risk-adjusted growth available at moderate risk.
    """
    results = {}

    low_tier = risk_df[risk_df["RiskTier"] == "Low"].copy()
    low_tier["ReturnPerVol"] = low_tier["SixMonthReturn"] / low_tier["AnnualizedVolatility"]
    positive = low_tier[low_tier["SixMonthReturn"] >= 0]
    pool = positive if len(positive) > 0 else low_tier
    pick1 = pool["ReturnPerVol"].idxmax()
    results["Investor_1_SteadyGrowth_LowRisk"] = pick1

    high_tier = risk_df[risk_df["RiskTier"] == "High"].copy()
    pick2 = high_tier["RiskScore"].idxmax()
    results["Investor_2_ExtremeRisk"] = pick2

    med_tier = risk_df[risk_df["RiskTier"] == "Medium"].copy()
    med_tier["ReturnPerVol"] = med_tier["SixMonthReturn"] / med_tier["AnnualizedVolatility"]
    pick3 = med_tier["ReturnPerVol"].idxmax()
    results["Investor_3_Balanced"] = pick3

    return results


def plot_six_month_price_comparison(price_data, window_start, window_end, out_path):
    """Indexed (start = 100) price comparison line chart for all downloaded
    tickers over the six-month window. One color per ticker, fixed order,
    legend present (8 series), thin 2px lines, muted gridlines, no dual axis.
    """
    fig, ax = plt.subplots(figsize=(11, 6.5), dpi=150)
    for sym in TICKERS:
        if sym not in price_data:
            continue
        window = price_data[sym].loc[window_start:window_end]["Close"]
        if window.empty:
            continue
        indexed = window / window.iloc[0] * 100.0
        ax.plot(indexed.index, indexed.values, linewidth=2.0,
                color=TICKER_COLORS[sym], label=sym)

    ax.axhline(100, color=CHART_GRIDLINE, linewidth=1.0, zorder=0)
    ax.set_title("Six-Month Indexed Price Comparison (Start = 100)")
    ax.set_ylabel("Indexed Price")
    ax.set_xlabel("Date")
    ax.grid(True, axis="y", linewidth=0.7, alpha=0.7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper left", ncol=4, frameon=False, fontsize=9.5)
    fig.tight_layout()
    fig.savefig(out_path, facecolor=CHART_SURFACE)
    plt.close(fig)


def plot_risk_return_scatter(risk_df, out_path):
    """Risk (annualized volatility) vs. six-month return scatter, one point
    per ticker in its fixed color, with direct labels since there are only
    eight points (selective direct labeling is fine at this density).
    """
    fig, ax = plt.subplots(figsize=(9, 6.5), dpi=150)
    for sym, row in risk_df.iterrows():
        ax.scatter(row["AnnualizedVolatility"] * 100, row["SixMonthReturn"] * 100,
                   s=110, color=TICKER_COLORS[sym], edgecolor="white",
                   linewidth=0.8, zorder=3)
        ax.annotate(sym, (row["AnnualizedVolatility"] * 100, row["SixMonthReturn"] * 100),
                    textcoords="offset points", xytext=(7, 5), fontsize=9.5,
                    color=CHART_TEXT_PRIMARY)

    ax.axhline(0, color=CHART_GRIDLINE, linewidth=1.0, zorder=0)
    ax.set_title("Risk vs. Six-Month Return by Asset")
    ax.set_xlabel("Annualized Volatility (%)")
    ax.set_ylabel("Six-Month Return (%)")
    ax.grid(True, linewidth=0.7, alpha=0.7)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out_path, facecolor=CHART_SURFACE)
    plt.close(fig)


# ---------------------------------------------------------------------------
# PART 2 - DAY-TRADING MOMENTUM STRATEGY BACKTEST
# ---------------------------------------------------------------------------

def build_intraday_return_matrix(price_data):
    """Build a DataFrame (dates x tickers) of intraday returns
    (Close - Open) / Open for every ticker over the full downloaded range.
    """
    series = {}
    for sym, df in price_data.items():
        series[sym] = (df["Close"] - df["Open"]) / df["Open"]
    return pd.DataFrame(series).sort_index()


def backtest_day_trading_strategy(intraday_returns, backtest_start, backtest_end,
                                   lookback=LOOKBACK_DAYS, top_n=TOP_N_ASSETS,
                                   initial_capital=INITIAL_INVESTMENT):
    """Backtest the top-N trailing-expected-return day-trading strategy.

    For each trading day t in [backtest_start, backtest_end]:
      1. Estimate each asset's expected daily return as the MEAN of its
         intraday returns over the `lookback` trading days STRICTLY BEFORE
         day t (no look-ahead: day t's own open/close is never used to
         choose day t's holdings).
      2. Rank all assets by that trailing estimate and select the top_n
         with the highest expected return.
      3. Allocate the portfolio equally (50/50 for top_n=2) across the
         selected assets, buy at day t's open, sell at day t's close.
      4. Compound the portfolio value using the realized (actual) intraday
         returns of the two selected assets on day t.

    Returns (equity_curve, daily_log_df) where equity_curve is a Series of
    portfolio value indexed by date (including the starting value the day
    before the first trade), and daily_log_df records the assets picked,
    their trailing expected returns, their realized returns, and the
    portfolio's realized return each day.
    """
    # Trailing lookback average, using ONLY prior days (shift(1) excludes
    # the current day t from its own 10-day estimation window).
    expected_return = intraday_returns.rolling(lookback).mean().shift(1)

    # Trading days actually in the backtest window AND for which every
    # asset has a valid (non-NaN) trailing expected return.
    window_dates = intraday_returns.loc[backtest_start:backtest_end].index
    valid_dates = [d for d in window_dates if expected_return.loc[d].notna().all()]

    if len(valid_dates) < len(window_dates):
        skipped = len(window_dates) - len(valid_dates)
        print(f"  NOTE: {skipped} day(s) in the backtest window lacked a full "
              f"{lookback}-day trailing history for all assets and were skipped.")

    portfolio_value = initial_capital
    log_rows = []
    equity_index = []
    equity_values = []

    # Starting point of the equity curve: the value held going into the
    # first trading day of the backtest (i.e. before any trade executes).
    first_date = valid_dates[0]
    equity_index.append(pd.Timestamp(first_date) - pd.Timedelta(days=1))
    equity_values.append(portfolio_value)

    for d in valid_dates:
        exp_ret_today = expected_return.loc[d].sort_values(ascending=False)
        chosen = list(exp_ret_today.index[:top_n])

        realized = intraday_returns.loc[d, chosen]
        portfolio_return = realized.mean()  # equal-weight (50/50 for top_n=2)

        portfolio_value *= (1 + portfolio_return)

        log_rows.append({
            "Date": d,
            "Asset_1": chosen[0],
            "Asset_1_ExpectedReturn": exp_ret_today[chosen[0]],
            "Asset_1_RealizedReturn": realized[chosen[0]],
            "Asset_2": chosen[1],
            "Asset_2_ExpectedReturn": exp_ret_today[chosen[1]],
            "Asset_2_RealizedReturn": realized[chosen[1]],
            "PortfolioDailyReturn": portfolio_return,
            "PortfolioValue": portfolio_value,
        })
        equity_index.append(d)
        equity_values.append(portfolio_value)

    daily_log_df = pd.DataFrame(log_rows).set_index("Date")
    equity_curve = pd.Series(equity_values, index=pd.DatetimeIndex(equity_index), name="PortfolioValue")
    return equity_curve, daily_log_df


def compute_sharpe_ratios(daily_returns, annual_rf=ANNUAL_RISK_FREE_RATE,
                           periods_per_year=TRADING_DAYS_PER_YEAR):
    """Compute both an annualized Sharpe ratio and a period (non-annualized,
    over-the-actual-number-of-trading-days) Sharpe ratio for a series of
    daily strategy returns.

    Annualized Sharpe = (mean_daily_excess_return / std_daily_return) * sqrt(252)
    Period Sharpe      = (mean_daily_excess_return / std_daily_return) * sqrt(N)
                          where N = number of trading days actually traded.

    Both use the same daily risk-free rate (annual_rf / 252) subtracted from
    each daily return before taking the mean, and sample standard deviation
    (ddof=1) of the raw (non-excess) daily returns as the risk measure,
    which is the standard Sharpe-ratio convention.
    """
    daily_rf = annual_rf / periods_per_year
    excess = daily_returns - daily_rf
    mean_excess = excess.mean()
    std_ret = daily_returns.std(ddof=1)

    n = len(daily_returns)
    annualized_sharpe = (mean_excess / std_ret) * np.sqrt(periods_per_year)
    period_sharpe = (mean_excess / std_ret) * np.sqrt(n)

    return {
        "MeanDailyReturn": daily_returns.mean(),
        "DailyReturnStd": std_ret,
        "DailyRiskFreeRate": daily_rf,
        "NumTradingDays": n,
        "AnnualizedSharpeRatio": annualized_sharpe,
        "PeriodSharpeRatio": period_sharpe,
    }


def plot_equity_curve(equity_curve, out_path):
    fig, ax = plt.subplots(figsize=(11, 6.5), dpi=150)
    ax.plot(equity_curve.index, equity_curve.values, linewidth=2.2,
            color=TICKER_COLORS["QQQ"], zorder=3)
    ax.axhline(INITIAL_INVESTMENT, color=CHART_GRIDLINE, linewidth=1.2,
               linestyle="--", zorder=1, label=f"Initial investment (${INITIAL_INVESTMENT:,.0f})")
    ax.fill_between(equity_curve.index, INITIAL_INVESTMENT, equity_curve.values,
                     where=(equity_curve.values >= INITIAL_INVESTMENT),
                     color=TICKER_COLORS["QQQ"], alpha=0.08, zorder=0)
    ax.set_title("Day-Trading Momentum Strategy: Equity Curve (Oct 1 - Dec 31, 2025)")
    ax.set_ylabel("Portfolio Value ($)")
    ax.set_xlabel("Date")
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("${x:,.0f}"))
    ax.grid(True, axis="y", linewidth=0.7, alpha=0.7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="best", frameon=False, fontsize=9.5)
    fig.tight_layout()
    fig.savefig(out_path, facecolor=CHART_SURFACE)
    plt.close(fig)


def plot_asset_selection_frequency(daily_log_df, out_path):
    """Bar chart of how many days each asset was selected into the top-2
    portfolio over the backtest window - shows strategy concentration."""
    picks = pd.concat([daily_log_df["Asset_1"], daily_log_df["Asset_2"]])
    counts = picks.value_counts().reindex(TICKERS).fillna(0).astype(int)
    counts = counts.sort_values(ascending=True)

    fig, ax = plt.subplots(figsize=(9, 6), dpi=150)
    colors = [TICKER_COLORS[t] for t in counts.index]
    ax.barh(counts.index, counts.values, color=colors, height=0.6)
    for i, v in enumerate(counts.values):
        ax.text(v + 0.3, i, str(v), va="center", fontsize=9.5, color=CHART_TEXT_PRIMARY)
    ax.set_title("Number of Trading Days Each Asset Was Selected")
    ax.set_xlabel("Days Selected (out of {} trading days)".format(len(daily_log_df)))
    ax.grid(True, axis="x", linewidth=0.7, alpha=0.7)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out_path, facecolor=CHART_SURFACE)
    plt.close(fig)


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    print("=" * 78)
    print(PROJECT_NAME)
    print("=" * 78)

    # -- Download data -------------------------------------------------
    print("\n--- Downloading price data ---")
    price_data, failed_tickers = download_all(TICKERS, DATA_START, DATA_END)

    print(f"\nDownloading benchmark {BENCHMARK} for beta calculation ...")
    bench_df = download_ticker(BENCHMARK, DATA_START, DATA_END)
    benchmark_failed = bench_df is None

    if failed_tickers:
        print(f"\n*** DATA AVAILABILITY NOTE: the following tickers could not be "
              f"downloaded after retries and are EXCLUDED from all analysis below: "
              f"{failed_tickers}. No synthetic data was substituted for them. ***")
    if benchmark_failed:
        print(f"\n*** DATA AVAILABILITY NOTE: benchmark {BENCHMARK} could not be "
              f"downloaded; beta will be reported as NaN for all assets. ***")

    active_tickers = [t for t in TICKERS if t in price_data]

    # Save raw data to outputs/
    for sym, df in price_data.items():
        df.to_csv(OUTPUT_DIR / f"raw_prices_{sym}.csv")
    combined_close = pd.DataFrame({sym: df["Close"] for sym, df in price_data.items()})
    combined_close.to_csv(OUTPUT_DIR / "combined_close_prices.csv")

    # -- PART 1: Risk-profiled asset selection --------------------------
    print("\n" + "=" * 78)
    print("PART 1 - RISK-PROFILED ASSET SELECTION (six-month window: "
          f"{SIX_MONTH_START} to {SIX_MONTH_END})")
    print("=" * 78)

    if benchmark_failed:
        bench_returns = pd.Series(dtype=float)
    else:
        bench_window = bench_df.loc[SIX_MONTH_START:SIX_MONTH_END]["Close"]
        bench_returns = bench_window.pct_change().dropna()
        bench_returns.name = "SPY"

    risk_metrics = compute_risk_metrics(price_data, bench_returns, SIX_MONTH_START, SIX_MONTH_END)
    risk_df = classify_risk(risk_metrics)

    print("\nRisk metrics and tier classification (sorted by composite risk score):")
    print(risk_df.round(4).to_string())

    risk_df.to_csv(OUTPUT_DIR / "risk_classification.csv")

    investor_picks = select_investor_assets(risk_df)
    print("\nInvestor asset recommendations:")
    for investor, pick in investor_picks.items():
        row = risk_df.loc[pick]
        print(f"  {investor}: {pick}  "
              f"(RiskTier={row['RiskTier']}, AnnVol={row['AnnualizedVolatility']:.2%}, "
              f"Beta={row['Beta_vs_SPY']:.2f}, MaxDD={row['MaxDrawdown']:.2%}, "
              f"6moReturn={row['SixMonthReturn']:.2%})")

    with open(OUTPUT_DIR / "investor_recommendations.json", "w") as f:
        json.dump(investor_picks, f, indent=2)

    # Charts for Part 1
    plot_six_month_price_comparison(price_data, SIX_MONTH_START, SIX_MONTH_END,
                                     OUTPUT_DIR / "six_month_price_comparison.png")
    plot_risk_return_scatter(risk_df, OUTPUT_DIR / "risk_return_scatter.png")
    print("\nSaved charts: six_month_price_comparison.png, risk_return_scatter.png")

    # -- PART 2: Day-trading momentum strategy backtest ------------------
    print("\n" + "=" * 78)
    print(f"PART 2 - DAY-TRADING MOMENTUM STRATEGY BACKTEST "
          f"({BACKTEST_START} to {BACKTEST_END})")
    print("=" * 78)

    intraday_returns = build_intraday_return_matrix(
        {k: v for k, v in price_data.items() if k in active_tickers}
    )
    intraday_returns.to_csv(OUTPUT_DIR / "intraday_returns_all_assets.csv")

    equity_curve, daily_log_df = backtest_day_trading_strategy(
        intraday_returns, BACKTEST_START, BACKTEST_END
    )
    daily_log_df.to_csv(OUTPUT_DIR / "day_trading_daily_log.csv")
    equity_curve.to_csv(OUTPUT_DIR / "day_trading_equity_curve.csv", header=True)

    ending_value = equity_curve.iloc[-1]
    total_return = ending_value / INITIAL_INVESTMENT - 1.0

    sharpe_stats = compute_sharpe_ratios(daily_log_df["PortfolioDailyReturn"])

    print(f"\nStarting investment (Oct 1, 2025): ${INITIAL_INVESTMENT:,.2f}")
    print(f"Number of trading days in backtest: {sharpe_stats['NumTradingDays']}")
    print(f"Ending portfolio value (Dec 31, 2025): ${ending_value:,.2f}")
    print(f"Total return over the period: {total_return:.2%}")
    print(f"Mean daily portfolio return: {sharpe_stats['MeanDailyReturn']:.4%}")
    print(f"Daily portfolio return std dev: {sharpe_stats['DailyReturnStd']:.4%}")
    print(f"Assumed annual risk-free rate: {ANNUAL_RISK_FREE_RATE:.2%} "
          f"(daily = {sharpe_stats['DailyRiskFreeRate']:.5%})")
    print(f"Annualized Sharpe ratio: {sharpe_stats['AnnualizedSharpeRatio']:.3f}")
    print(f"Period Sharpe ratio (over {sharpe_stats['NumTradingDays']} trading days): "
          f"{sharpe_stats['PeriodSharpeRatio']:.3f}")

    plot_equity_curve(equity_curve, OUTPUT_DIR / "day_trading_equity_curve.png")
    plot_asset_selection_frequency(daily_log_df, OUTPUT_DIR / "asset_selection_frequency.png")
    print("\nSaved charts: day_trading_equity_curve.png, asset_selection_frequency.png")

    # -- Save consolidated summary for cross-checking the report --------
    summary = {
        "project_name": PROJECT_NAME,
        "data_start": DATA_START,
        "data_end": DATA_END,
        "six_month_window": [SIX_MONTH_START, SIX_MONTH_END],
        "backtest_window": [BACKTEST_START, BACKTEST_END],
        "failed_tickers": failed_tickers,
        "benchmark_failed": benchmark_failed,
        "active_tickers": active_tickers,
        "investor_recommendations": investor_picks,
        "risk_classification": risk_df.reset_index().to_dict(orient="records"),
        "initial_investment": INITIAL_INVESTMENT,
        "ending_portfolio_value": ending_value,
        "total_return_pct": total_return,
        "num_trading_days": int(sharpe_stats["NumTradingDays"]),
        "mean_daily_return": sharpe_stats["MeanDailyReturn"],
        "daily_return_std": sharpe_stats["DailyReturnStd"],
        "annual_risk_free_rate_assumption": ANNUAL_RISK_FREE_RATE,
        "daily_risk_free_rate": sharpe_stats["DailyRiskFreeRate"],
        "annualized_sharpe_ratio": sharpe_stats["AnnualizedSharpeRatio"],
        "period_sharpe_ratio": sharpe_stats["PeriodSharpeRatio"],
    }
    with open(OUTPUT_DIR / "summary_results.json", "w") as f:
        json.dump(summary, f, indent=2, default=str)

    flat_summary = {k: v for k, v in summary.items()
                     if not isinstance(v, (list, dict))}
    pd.Series(flat_summary).to_csv(OUTPUT_DIR / "summary_results.csv", header=["Value"])

    print("\n" + "=" * 78)
    print("DONE. All outputs written to:", OUTPUT_DIR)
    print("=" * 78)


if __name__ == "__main__":
    main()
