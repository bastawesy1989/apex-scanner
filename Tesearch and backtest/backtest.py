import pandas as pd
import numpy as np
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from datetime import datetime
from config import API_KEY, API_SECRET

client = StockHistoricalDataClient(API_KEY, API_SECRET)

def get_data(symbol, start, end):
    request = StockBarsRequest(
        symbol_or_symbols=[symbol],
        timeframe=TimeFrame.Hour,
        start=start,
        end=end
    )
    bars = client.get_stock_bars(request)
    return bars.df.reset_index()

def detect_triangles(df, window=50, tolerance=0.02):
    triangles = []
    for i in range(window, len(df)):
        chunk = df.iloc[i-window:i]
        highs = chunk['high'].values
        lows = chunk['low'].values
        high_slope = np.polyfit(range(len(highs)), highs, 1)[0]
        low_slope = np.polyfit(range(len(lows)), lows, 1)[0]
        low_std = np.std(lows) / np.mean(lows)
        if high_slope < -0.01 and abs(low_slope) < 0.005 and low_std < tolerance:
            triangles.append({
                'index': i,
                'timestamp': df.iloc[i]['timestamp'],
                'price': df.iloc[i]['close'],
                'support': np.mean(lows)
            })
    return pd.DataFrame(triangles)

def backtest_triangles(df, triangles, forward_candles=20, risk_pct=0.02):
    results = []
    for _, tri in triangles.iterrows():
        idx = int(tri['index'])
        entry = tri['price']
        support = tri['support']
        sl = support * (1 - risk_pct)
        tp = entry + (entry - sl) * 2  # 2:1 R:R

        if idx + forward_candles >= len(df):
            continue

        future = df.iloc[idx:idx + forward_candles]
        hit_tp = any(future['high'] >= tp)
        hit_sl = any(future['low'] <= sl)

        if hit_tp and hit_sl:
            tp_time = future[future['high'] >= tp].index[0]
            sl_time = future[future['low'] <= sl].index[0]
            outcome = 'WIN' if tp_time < sl_time else 'LOSS'
        elif hit_tp:
            outcome = 'WIN'
        elif hit_sl:
            outcome = 'LOSS'
        else:
            outcome = 'OPEN'

        results.append({
            'timestamp': tri['timestamp'],
            'entry': round(entry, 2),
            'sl': round(sl, 2),
            'tp': round(tp, 2),
            'outcome': outcome
        })

    return pd.DataFrame(results)

# Run it
print("Fetching AAPL data 2023...")
df = get_data("AAPL", datetime(2021, 1, 1), datetime(2024, 6, 1))
print(f"Got {len(df)} candles")

triangles = detect_triangles(df)
print(f"Found {len(triangles)} triangles")

results = backtest_triangles(df, triangles)
print("\n--- RESULTS ---")
print(results)

wins = len(results[results['outcome'] == 'WIN'])
losses = len(results[results['outcome'] == 'LOSS'])
total = wins + losses
winrate = round(wins/total*100, 1) if total > 0 else 0

print(f"\nWin Rate: {winrate}%")
print(f"Wins: {wins} | Losses: {losses}")
