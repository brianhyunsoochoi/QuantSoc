#!/usr/bin/env python3
"""
Moving Average Crossover CLI
----------------------------
Downloads historical data for a ticker, computes moving-average crossovers
(golden/death crosses), pairs trades, prints per-trade ROI and the average ROI,
and optionally plots price, MAs, and crossover points.

Usage:
  python ma_crossover_cli.py AAPL --option 20_60 --start 2022-01-01 --end 2024-01-01
"""

import argparse
from typing import List, Tuple
import pandas as pd
import matplotlib.pyplot as plt
import yfinance as yf

# Predefined MA pairs exposed via --option
MA_OPTIONS = {
    "10_50": (10, 50),
    "20_60": (20, 60),
    "50_200": (50, 200),
}

def download_data(ticker: str, start: str, end: str) -> pd.DataFrame:
    """Download historical OHLCV data from Yahoo Finance."""
    df = yf.download(ticker, start=start, end=end, progress=False)
    # Ensure ascending index (some sources may return otherwise)
    if not df.index.is_monotonic_increasing:
        df = df.sort_index()
    return df

def compute_ma(df: pd.DataFrame, short: int, long: int) -> pd.DataFrame:
    """Return a copy with short/long moving-average columns added."""
    out = df.copy()
    out["MA_short"] = out["Close"].rolling(window=short).mean()
    out["MA_long"]  = out["Close"].rolling(window=long).mean()
    return out

def compute_signals(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Compute regime signal (1 if MA_short > MA_long else 0),
    then return DataFrames of golden/death cross rows.
    """
    out = df.copy()
    out["Signal"] = 0
    out.loc[out["MA_short"] > out["MA_long"], "Signal"] = 1
    out["Crossover"] = out["Signal"].diff()
    golden = out[out["Crossover"] == 1]
    dead   = out[out["Crossover"] == -1]
    return golden, dead

def pair_trades(
    golden: pd.DataFrame, dead: pd.DataFrame
) -> List[Tuple[pd.Timestamp, pd.Timestamp]]:
    """Pair each buy (golden) with the next available sell (dead)."""
    buy_dates = golden.index
    sell_dates = dead.index
    if len(buy_dates) == 0:
        return []

    # Ignore sell signals before the first buy
    sell_dates = sell_dates[sell_dates > buy_dates[0]]

    pairs: List[Tuple[pd.Timestamp, pd.Timestamp]] = []
    for buy_date in buy_dates:
        valid = sell_dates[sell_dates > buy_date]
        if len(valid) == 0:
            break
        sell_date = valid[0]
        pairs.append((buy_date, sell_date))
        # Only consider sell dates after the one we just paired
        sell_dates = sell_dates[sell_dates > sell_date]
    return pairs

def compute_rois(
    df: pd.DataFrame, pairs: List[Tuple[pd.Timestamp, pd.Timestamp]]
) -> List[Tuple[pd.Timestamp, pd.Timestamp, float]]:
    """Compute ROI (%) for each (buy_date, sell_date) pair."""
    rois = []
    for buy_date, sell_date in pairs:
        buy_price  = float(df.loc[buy_date, "Close"])
        sell_price = float(df.loc[sell_date, "Close"])
        roi = (sell_price - buy_price) / buy_price * 100.0
        rois.append((buy_date, sell_date, roi))
    return rois

def plot_chart(
    df: pd.DataFrame,
    golden: pd.DataFrame,
    dead: pd.DataFrame,
    short: int,
    long: int,
    ticker: str,
) -> None:
    """Plot close price, moving averages, and crossover markers."""
    plt.figure(figsize=(14, 6))
    plt.plot(df["Close"], label="Close", alpha=0.5)
    plt.plot(df["MA_short"], label=f"MA{short}", linestyle="--")
    plt.plot(df["MA_long"],  label=f"MA{long}",  linestyle="--")

    if not golden.empty:
        plt.scatter(golden.index, golden["Close"], marker="^", label="Golden Cross", s=90)
    if not dead.empty:
        plt.scatter(dead.index, dead["Close"], marker="v", label="Death Cross", s=90)

    plt.title(f"Moving Average Crossover Strategy — {ticker}")
    plt.xlabel("Date")
    plt.ylabel("Price")
    plt.legend()
    plt.grid()
    plt.tight_layout()
    plt.show()

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Calculate ROI for moving average crossovers (golden/death crosses)."
    )
    parser.add_argument("ticker", help="Ticker symbol, e.g., AAPL")
    parser.add_argument(
        "--option",
        choices=list(MA_OPTIONS.keys()),
        default="20_60",
        help="Moving average (short_long) combination to use",
    )
    parser.add_argument(
        "--start",
        default="2022-01-01",
        help="Start date (YYYY-MM-DD). Default: 2022-01-01",
    )
    parser.add_argument(
        "--end",
        default="2024-01-01",
        help="End date (YYYY-MM-DD). Default: 2024-01-01",
    )
    parser.add_argument(
        "--no-plot",
        action="store_true",
        help="Disable chart display (useful on headless servers).",
    )
    args = parser.parse_args()

    short, long = MA_OPTIONS[args.option]

    df = download_data(args.ticker, args.start, args.end)
    if df.empty or "Close" not in df.columns:
        print("Failed to download data or 'Close' column missing.")
        return

    df = compute_ma(df, short, long)
    golden, dead = compute_signals(df)
    pairs = pair_trades(golden, dead)
    rois = compute_rois(df, pairs)

    if rois:
        for buy_date, sell_date, roi in rois:
            print("======= ROI =======")
            print("Buy date :", buy_date.date())
            print("Sell date:", sell_date.date())
            print("ROI (%)  :", round(roi, 2))
        avg_roi = sum(r[2] for r in rois) / len(rois)
        print("======= AVG ROI =======")
        print(round(avg_roi, 2))
    else:
        print("\nNo valid crossover trade pairs found in the given period.")

    if not args.no_plot:
        plot_chart(df, golden, dead, short, long, args.ticker)

if __name__ == "__main__":
    main()
