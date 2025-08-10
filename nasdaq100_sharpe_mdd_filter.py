"""
---------------------------------------------------------
Filter Nasdaq-100 components by Sharpe Ratio & MDD
Criteria:
    Sharpe ≥ 0.7   AND   MDD ≥ –30 %
Period analysed: last 5 calendar years
---------------------------------------------------------
"""

import pandas as pd
import numpy as np
import yfinance as yf
import datetime as dt

# --------------------------------------------------------
# 1. Get the current Nasdaq-100 components from Wikipedia
# --------------------------------------------------------
url = "https://en.wikipedia.org/wiki/Nasdaq-100"
tables = pd.read_html(url, match="Ticker")[0]
tickers = tables["Ticker"].tolist()

# Adjust tickers for Yahoo Finance formatting (e.g., BRK.B → BRK-B)
tickers = [t.replace(".", "-") for t in tickers]

print(f"Nasdaq-100 tickers pulled: {len(tickers)}")

# --------------------------------------------------------
# 2. Download 5 years of monthly adjusted close prices
# --------------------------------------------------------
end = dt.date.today()
start = end - dt.timedelta(days=5*365)

prices = yf.download(
    tickers,
    start=start,
    end=end,
    interval="1mo",
    group_by="ticker",
    auto_adjust=True,
    progress=False
)

# Create DataFrame with clean adjusted close prices
px = pd.DataFrame(
    {t: prices[t]["Close"] for t in tickers if t in prices.columns.levels[0]}
).dropna(axis=1)  # Drop tickers with incomplete data

# --------------------------------------------------------
# 3. Calculate 12-month rolling Sharpe ratio & MDD
# --------------------------------------------------------
# Monthly returns
returns = px.pct_change().dropna()

# Rolling 12-month Sharpe ratio (annualized)
sharpe = (returns.rolling(12).mean() /
          returns.rolling(12).std()) * np.sqrt(12)

# Get the most recent Sharpe ratio
sharpe_last = sharpe.iloc[-1]

# Maximum drawdown (MDD) for the full period
mdd = {}
for t in px.columns:
    cum = (1 + returns[t]).cumprod()   # Cumulative return
    peak = cum.cummax()                # Running maximum
    drawdown = (cum - peak) / peak     # Drawdown series
    mdd[t] = drawdown.min()            # Most negative drawdown value

# Combine into summary DataFrame
summary = pd.DataFrame({
    "Sharpe": sharpe_last,
    "MDD": pd.Series(mdd)
}).dropna()

# --------------------------------------------------------
# 4. Filter by quality criteria: Sharpe ≥ 0.7 & MDD ≥ –30 %
# --------------------------------------------------------
qualified = summary[
    (summary["Sharpe"] >= 0.7) &
    (summary["MDD"] >= -0.30)
]

# Sort by Sharpe ratio
qualified = qualified.sort_values("Sharpe", ascending=False)

print("\n=== Nasdaq-100 stocks with Sharpe ≥ 0.7 and MDD ≥ -30 % ===")
print(qualified.round(2))

# --------------------------------------------------------
# 5. Optional: Save results to CSV
# --------------------------------------------------------
# qualified.to_csv("nasdaq100_quality_screen.csv", index=True)
