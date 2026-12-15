import requests
import sys

def get_fundamentals(ticker):
    print(f"Fetching fundamentals for {ticker}...")
    result = {}

    # Try yfinance first
    yfinance_success = False
    try:
        import yfinance as yf
        stock = yf.Ticker(ticker)
        info = stock.info
        if info and info.get('sector'):
            result['name'] = info.get('longName', ticker)
            result['sector'] = info.get('sector', 'N/A')
            result['market_cap'] = info.get('marketCap', 'N/A')
            result['pe_ratio'] = info.get('trailingPE', 'N/A')
            result['revenue_growth'] = info.get('revenueGrowth', 'N/A')
            result['earnings_growth'] = info.get('earningsGrowth', 'N/A')
            result['profit_margin'] = info.get('profitMargins', 'N/A')
            result['debt_to_equity'] = info.get('debtToEquity', 'N/A')
            result['short_interest'] = info.get('shortPercentOfFloat', 'N/A')
            result['52w_high'] = info.get('fiftyTwoWeekHigh', 'N/A')
            result['52w_low'] = info.get('fiftyTwoWeekLow', 'N/A')
            result['analyst_target'] = info.get('targetMeanPrice', 'N/A')
            result['recommendation'] = info.get('recommendationKey', 'N/A')
            yfinance_success = True
            print(f"  yfinance ✅")
    except Exception as e:
        print(f"  yfinance failed, switching to Finnhub... ({e})")

    # Fallback to Finnhub
    if not yfinance_success:
        try:
            from config import FINNHUB_KEY

            url = f"https://finnhub.io/api/v1/stock/profile2?symbol={ticker}&token={FINNHUB_KEY}"
            r = requests.get(url).json()
            if isinstance(r, dict):
                result['name'] = r.get('name', ticker)
                result['sector'] = r.get('finnhubIndustry', 'N/A')
                result['market_cap'] = r.get('marketCapitalization', 'N/A')

            url = f"https://finnhub.io/api/v1/stock/metric?symbol={ticker}&metric=all&token={FINNHUB_KEY}"
            r = requests.get(url).json()
            if isinstance(r, dict):
                m = r.get('metric', {})
                result['52w_high'] = m.get('52WeekHigh', 'N/A')
                result['52w_low'] = m.get('52WeekLow', 'N/A')
                result['pe_ratio'] = m.get('peBasicExclExtraTTM', 'N/A')
                result['revenue_growth'] = m.get('revenueGrowthTTMYoy', 'N/A')
                result['profit_margin'] = m.get('netProfitMarginTTM', 'N/A')
                result['short_interest'] = m.get('shortInterestRatio', 'N/A')
                result['analyst_target'] = m.get('targetPrice', 'N/A')
            print(f"  Finnhub ✅")
        except Exception as e:
            print(f"  Finnhub failed too: {e}")

    # Finnhub extras (always try regardless)
    try:
        from config import FINNHUB_KEY

        # Earnings
        url = f"https://finnhub.io/api/v1/stock/earnings?symbol={ticker}&token={FINNHUB_KEY}"
        r = requests.get(url).json()
        if isinstance(r, list) and len(r) > 0:
            latest = r[0]
            result['last_eps_actual'] = latest.get('actual', 'N/A')
            result['last_eps_estimate'] = latest.get('estimate', 'N/A')
            result['earnings_surprise'] = latest.get('surprisePercent', 'N/A')
            result['earnings_date'] = latest.get('period', 'N/A')

        # Insider trades
        url = f"https://finnhub.io/api/v1/stock/insider-transactions?symbol={ticker}&token={FINNHUB_KEY}"
        r = requests.get(url).json()
        if isinstance(r, dict):
            transactions = r.get('data', [])[:5]
            result['insider_trades'] = [
                f"{t.get('transactionDate')} | {t.get('name')} | {t.get('transactionType')} | {t.get('share')} shares"
                for t in transactions
            ]

        # Recent news
        url = f"https://finnhub.io/api/v1/company-news?symbol={ticker}&from=2026-05-01&to=2026-05-24&token={FINNHUB_KEY}"
        r = requests.get(url).json()
        if isinstance(r, list):
            result['recent_news'] = [n.get('headline', '') for n in r[:5]]

        # Analyst recommendations
        url = f"https://finnhub.io/api/v1/stock/recommendation?symbol={ticker}&token={FINNHUB_KEY}"
        r = requests.get(url).json()
        if isinstance(r, list) and len(r) > 0:
            latest = r[0]
            result['strong_buy'] = latest.get('strongBuy', 0)
            result['buy'] = latest.get('buy', 0)
            result['hold'] = latest.get('hold', 0)
            result['sell'] = latest.get('sell', 0)

    except Exception as e:
        print(f"  Finnhub extras error: {e}")

    return result

def format_fundamentals(ticker, data):
    insider_text = "\n  ".join(data.get('insider_trades', [])) or "None recent"
    news_text = "\n  - ".join(data.get('recent_news', [])) or "N/A"

    return f"""
FUNDAMENTALS FOR {ticker}:
- Name: {data.get('name', 'N/A')}
- Sector: {data.get('sector', 'N/A')}
- Market Cap: {data.get('market_cap', 'N/A')}
- P/E Ratio: {data.get('pe_ratio', 'N/A')}
- Revenue Growth: {data.get('revenue_growth', 'N/A')}
- Profit Margin: {data.get('profit_margin', 'N/A')}
- Short Interest: {data.get('short_interest', 'N/A')}
- 52W High: {data.get('52w_high', 'N/A')} | Low: {data.get('52w_low', 'N/A')}
- Analyst Target: {data.get('analyst_target', 'N/A')}
- Recommendation: {data.get('recommendation', 'N/A')}
- Ratings: {data.get('strong_buy', 0)} Strong Buy | {data.get('buy', 0)} Buy | {data.get('hold', 0)} Hold | {data.get('sell', 0)} Sell

EARNINGS:
- Last EPS: {data.get('last_eps_actual', 'N/A')} vs estimate {data.get('last_eps_estimate', 'N/A')}
- Surprise: {data.get('earnings_surprise', 'N/A')}%
- Period: {data.get('earnings_date', 'N/A')}

INSIDER TRADES:
  {insider_text}

RECENT NEWS:
  - {news_text}
"""

if __name__ == "__main__":
    ticker = sys.argv[1] if len(sys.argv) > 1 else "IONQ"
    data = get_fundamentals(ticker)
    print(format_fundamentals(ticker, data))
