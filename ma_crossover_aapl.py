"""
ma_crossover_aapl.py
------------------------------------------
Backtest a simple Moving Average Crossover strategy on AAPL:
- MA20 (short) vs MA60 (long)
- Identify golden/death crosses
- Pair buy/sell trades
- Calculate ROI per trade and average ROI
- Save data to Excel
- Plot price, MAs, and crossover points
"""

import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt

# ------------------------------------------------
# 1. Download historical price data
# ------------------------------------------------
df = yf.download("AAPL", start="2022-01-01", end="2024-01-01")

# ------------------------------------------------
# 2. Calculate moving averages
# ------------------------------------------------
df["MA20"] = df["Close"].rolling(window=20).mean()
df["MA60"] = df["Close"].rolling(window=60).mean()

# ------------------------------------------------
# 3. Create trading signals (1 = bullish, 0 = bearish)
# ------------------------------------------------
df["Signal"] = 0
df.loc[df["MA20"] > df["MA60"], "Signal"] = 1
df["Crossover"] = df["Signal"].diff()

# Golden Cross = 1, Death Cross = -1
golden = df[df["Crossover"] == 1]
dead = df[df["Crossover"] == -1]

# ------------------------------------------------
# 4. Match buy/sell dates into trade pairs
# ------------------------------------------------
buy_dates = golden.index
sell_dates = dead.index

# Remove sells before the first buy
if not buy_dates.empty:
    sell_dates = sell_dates[sell_dates > buy_dates[0]]

pairs = []
for buy_date in buy_dates:
    valid_sells = sell_dates[sell_dates > buy_date]
    if len(valid_sells) == 0:
        break
    sell_date = valid_sells[0]
    pairs.append((buy_date, sell_date))
    sell_dates = sell_dates[sell_dates > sell_date]

# ------------------------------------------------
# 5. Calculate ROI for each trade
# ------------------------------------------------
rois = []
for buy_date, sell_date in pairs:
    buy_price = df.loc[buy_date, "Close"]
    sell_price = df.loc[sell_date, "Close"]
    roi = (sell_price - buy_price) / buy_price * 100
    rois.append(roi)

    print("======= ROI =======")
    print("Buy date :", buy_date.date())
    print("Buy price:", buy_price)
    print("Sell date:", sell_date.date())
    print("Sell price:", sell_price)
    print("ROI (%)  :", round(roi, 2))

# ------------------------------------------------
# 6. Average ROI & optional save to Excel
# ------------------------------------------------
if rois:
    avg_roi = sum(rois) / len(rois)
    print("======= AVG ROI =======")
    print(round(avg_roi, 2))
    df.to_excel("test_data.xlsx")
else:
    print("\nNo valid trades found.")

# ------------------------------------------------
# 7. Plot price, MAs, and crossover points
# ------------------------------------------------
plt.figure(figsize=(14, 6))
plt.plot(df["Close"], label="Close Price", alpha=0.5)
plt.plot(df["MA20"], label="MA20", linestyle="--")
plt.plot(df["MA60"], label="MA60", linestyle="--")

plt.scatter(golden.index, golden["Close"], marker="^", color="green", label="Golden Cross", s=100)
plt.scatter(dead.index, dead["Close"], marker="v", color="red", label="Death Cross", s=100)

plt.title("Moving Average Crossover Strategy - AAPL")
plt.xlabel("Date")
plt.ylabel("Price (USD)")
plt.legend()
plt.grid()
plt.tight_layout()
plt.show()
