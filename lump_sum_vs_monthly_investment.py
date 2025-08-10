# lump_sum_vs_monthly_investment.py
# ------------------------------------------------------------
# This script compares two investment strategies:
#   1. Lump sum investment (all capital invested at the start)
#   2. Equal monthly investments (Dollar-Cost Averaging)
# 
# It:
#   - Downloads monthly adjusted close prices from Yahoo Finance
#   - Calculates the final portfolio value for each strategy
#   - Plots profit/loss per stock for both strategies
#   - (Optional) Saves results to CSV
# ------------------------------------------------------------

import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt

# ----------------------
# Settings
# ----------------------
start_date = "2020-06-30"
end_date = "2025-06-24"
tickers = [
    "AAPL", "MSFT", "AMZN", "GOOGL", "META", "BRK-B", "V", "JNJ", "WMT", "PG",
    "MA", "UNH", "NVDA", "HD", "INTC", "VZ", "T", "PFE", "KO", "PEP"
]
initial_total = 20000  # Total capital to invest

# ----------------------
# Download data (monthly adjusted close prices)
# ----------------------
data = yf.download(
    tickers, start=start_date, end=end_date, interval="1mo",
    group_by="ticker", auto_adjust=True
)

# Extract closing prices for each ticker
price_data = pd.DataFrame()
for ticker in tickers:
    try:
        price_data[ticker] = data[ticker]["Close"]
    except:
        print(f"⚠️ No data for {ticker}")

# Remove tickers with missing data
price_data = price_data.dropna(axis=1)

# ----------------------
# Investment allocation
# ----------------------
# Monthly investment amount per stock
monthly_investment = initial_total / len(price_data.columns) / (len(price_data.index) - 1)

lump_sum_returns = {}           # Final value for lump sum
monthly_investment_returns = {} # Final value for monthly investing

# ----------------------
# Calculate returns for each ticker
# ----------------------
for ticker in price_data.columns:
    first_price = price_data[ticker].iloc[0]
    last_price = price_data[ticker].iloc[-1]

    # Lump Sum: Buy all shares at the first month's price
    shares_lump = (initial_total / len(price_data.columns)) / first_price
    lump_value = shares_lump * last_price
    lump_sum_returns[ticker] = lump_value

    # Monthly Investment: Buy shares every month (starting from month 2)
    total_shares = sum([monthly_investment / p for p in price_data[ticker].iloc[1:]])
    monthly_value = total_shares * last_price
    monthly_investment_returns[ticker] = monthly_value

# ----------------------
# Organize results
# ----------------------
results = pd.DataFrame({
    "Lump Sum": lump_sum_returns,
    "Monthly Investment": monthly_investment_returns
})
results.loc["Total"] = results.sum()  # Add total row

# ----------------------
# Profit/Loss calculation per stock (based on $1,000 invested)
# ----------------------
pnl_df = results.drop("Total") - 1000  # PnL relative to $1000 invested

# ----------------------
# Visualization
# ----------------------
pnl_df.plot(kind="bar", figsize=(14, 6), title="Profit / Loss per Stock (vs $1000 invested)")
plt.axhline(0, color="black", linestyle="--", linewidth=1)  # Horizontal reference line at 0
plt.ylabel("Profit / Loss ($)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

# ----------------------
# (Optional) Save results to CSV
# ----------------------
# results.to_csv("investment_results.csv")
