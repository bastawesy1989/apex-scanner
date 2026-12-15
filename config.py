"""
Settings for Apex. Real values live in a local .env file (never committed).
Copy .env.example to .env and fill it in.
"""
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")
FINNHUB_KEY = os.getenv("FINNHUB_API_KEY", "")
API_KEY = os.getenv("ALPACA_API_KEY", "")        # Alpaca
API_SECRET = os.getenv("ALPACA_API_SECRET", "")  # Alpaca
