# moving_average_crossover_backtest.py
# -----------------------------------
# This script downloads historical stock data from Yahoo Finance
# and backtests multiple short/long moving average crossover strategies.
# For each ticker and moving average (MA) pair, it:
#   - Identifies golden cross (buy) and death cross (sell) points
#   - Simulates trades between these points
#   - Calculates the average ROI (%) and number of trades
# Results are printed as a sorted DataFrame.

import yfinance as yf
import pandas as pd

# List of stock tickers to analyze
tickers = [
    "AAPL", "MSFT", "GOOG", "AMZN", "NVDA", "META", "TSLA", "NFLX", "BRK-B", "JPM",
    "V", "MA", "UNH", "HD", "DIS", "PEP", "KO", "INTC", "ADBE", "ORCL"
]

# Short/long moving average combinations to test
ma_pairs = [(5, 20), (10, 30), (20, 60), (50, 200)]

# List to store backtest results
results = []

# Backtest period
start_date = "2019-01-01"
end_date = "2024-01-01"

for ticker in tickers:
    try:
        # Download historical price data
        df = yf.download(ticker, start=start_date, end=end_date)

        if df.empty:
            continue  # Skip if no data

        for short, long in ma_pairs:
            # Copy the DataFrame to avoid modifying the original
            df_copy = df.copy()

            # Calculate short-term and long-term moving averages
            df_copy["MA_Short"] = df_copy["Close"].rolling(window=short).mean()
            df_copy["MA_Long"] = df_copy["Close"].rolling(window=long).mean()

            # Create a signal column: 1 = buy state, 0 = sell state
            df_copy["Signal"] = 0
            df_copy.loc[df_copy["MA_Short"] > df_copy["MA_Long"], "Signal"] = 1

            # Detect changes in the signal (1 = golden cross, -1 = death cross)
            df_copy["Crossover"] = df_copy["Signal"].diff()

            # Extract golden cross and death cross dates
            golden = df_copy[df_copy["Crossover"] == 1]
            dead = df_copy[df_copy["Crossover"] == -1]

            buy_dates = golden.index
            sell_dates = dead.index

            # Remove sell dates before the first buy date
            if not buy_dates.empty:
                sell_dates = sell_dates[sell_dates > buy_dates[0]]
            else:
                sell_dates = []

            # Match each buy date to the next available sell date
            pairs = []
            for buy_date in buy_dates:
                valid_sells = sell_dates[sell_dates > buy_date]
                if len(valid_sells) == 0:
                    break  # Stop if no sell dates remain
                sell_date = valid_sells[0]
                pairs.append((buy_date, sell_date))
                # Keep only sell dates after the current sell date
                sell_dates = sell_dates[sell_dates > sell_date]

            # Calculate ROI for each trade
            rois = []
            for buy_date, sell_date in pairs:
                buy_price = df_copy.loc[buy_date]["Close"]
                sell_price = df_copy.loc[sell_date]["Close"]
                roi = (sell_price - buy_price) / buy_price * 100
                rois.append(roi)

            # Store results if there were trades
            if rois:
                avg_roi = sum(rois) / len(rois)
                trade_count = len(rois)
                results.append({
                    "Ticker": ticker,
                    "MA_Short": short,
                    "MA_Long": long,
                    "Avg_ROI(%)": round(avg_roi, 2),
                    "Trades": trade_count
                })

    except Exception as e:
        print(f"Error for {ticker}: {e}")

# Convert results to DataFrame and sort
results_df = pd.DataFrame(results)
results_df.sort_values(by=["Ticker", "MA_Short", "MA_Long"], inplace=True)

# Print results
print(results_df)