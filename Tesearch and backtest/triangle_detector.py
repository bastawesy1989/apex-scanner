import os
import pandas as pd
import numpy as np
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from datetime import datetime

API_KEY = os.getenv("ALPACA_API_KEY", "")
API_SECRET = os.getenv("ALPACA_API_SECRET", "")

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
        
        # Check for lower highs (descending resistance)
        high_slope = np.polyfit(range(len(highs)), highs, 1)[0]
        
        # Check for flat lows (horizontal support)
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

# Test it
print("Fetching data...")
df = get_data("AAPL", datetime(2023, 1, 1), datetime(2024, 1, 1))
print(f"Got {len(df)} candles")

print("Detecting triangles...")
triangles = detect_triangles(df)
print(f"Found {len(triangles)} descending triangles")
print(triangles.head(10))
