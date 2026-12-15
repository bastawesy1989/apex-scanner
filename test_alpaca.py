import os
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from datetime import datetime

API_KEY = os.getenv("ALPACA_API_KEY", "")
API_SECRET = os.getenv("ALPACA_API_SECRET", "")

client = StockHistoricalDataClient(API_KEY, API_SECRET)

request = StockBarsRequest(
    symbol_or_symbols=["AAPL"],
    timeframe=TimeFrame.Hour,
    start=datetime(2024, 1, 1),
    end=datetime(2024, 1, 31)
)

bars = client.get_stock_bars(request)
print(bars.df.head(10))
