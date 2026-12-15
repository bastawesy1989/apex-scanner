import requests
import json
from datetime import datetime, timedelta

# ─────────────────────────────────────────
# MACRO NEWS — RSS feeds
# ─────────────────────────────────────────
def get_macro_news():
    print(f"  🌍 Fetching macro news...")
    try:
        import xml.etree.ElementTree as ET
        feeds = [
            "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^GSPC&region=US&lang=en-US",
            "https://feeds.reuters.com/reuters/businessNews",
        ]
        items = []
        for feed_url in feeds:
            try:
                headers = {'User-Agent': 'Mozilla/5.0'}
                r = requests.get(feed_url, timeout=8, headers=headers)
                root = ET.fromstring(r.content)
                for item in root.findall('.//item')[:4]:
                    title = item.find('title')
                    if title is not None and title.text:
                        items.append(title.text.strip())
            except:
                continue
        if items:
            print(f"  Macro RSS ✅ ({len(items)} headlines)")
        else:
            print(f"  RSS failed, trying Finnhub general news...")
            from config import FINNHUB_KEY
            url = f"https://finnhub.io/api/v1/news?category=general&token={FINNHUB_KEY}"
            r = requests.get(url, timeout=10).json()
            if isinstance(r, list):
                items = [n.get('headline', '') for n in r[:6] if n.get('headline')]
                print(f"  Finnhub general ✅ ({len(items)} headlines)")
        return items[:8]
    except Exception as e:
        print(f"  Macro news error: {e}")
        return []

# ─────────────────────────────────────────
# INSIDER TRADES — Finnhub
# ─────────────────────────────────────────
# ─────────────────────────────────────────
# SHORT INTEREST — yfinance only
def get_short_interest(ticker):
    print(f"  📉 Fetching short interest for {ticker}...")
    try:
        import yfinance as yf
        info = yf.Ticker(ticker).info
        short_pct = round((info.get('shortPercentOfFloat', 0) or 0) * 100, 2)
        short_ratio = info.get('shortRatio', 0) or 0
        print(f"  Short interest ✅ {short_pct}% float | {short_ratio} days to cover")
        return {
            'short_pct': short_pct,
            'short_shares': info.get('sharesShort', 0),
            'days_to_cover': short_ratio
        }
    except Exception as e:
        print(f"  Short interest error: {e}")
        return {}

# ─────────────────────────────────────────
# ANALYST RATINGS — yfinance version
# ─────────────────────────────────────────
def get_analyst_ratings(ticker):
    """Get analyst ratings from yfinance"""
    print(f"  🎯 Fetching analyst ratings for {ticker}...")
    try:
        import yfinance as yf
        info = yf.Ticker(ticker).info
        
        # yfinance provides these analyst fields
        target_price = info.get('targetMeanPrice', 0)
        num_analysts = info.get('numberOfAnalystOpinions', 0)
        recommendation = info.get('recommendationKey', 'none')  # buy, hold, sell, etc
        
        # Estimate bull % based on recommendation
        bull_pct = {
            'strong buy': 90,
            'buy': 75,
            'hold': 50,
            'sell': 25,
            'strong sell': 10,
            'none': 0
        }.get(recommendation, 0)
        
        print(f"  Analyst ratings ✅ {num_analysts} analysts | Target: ${target_price}")
        return {
            'bull_pct': bull_pct,
            'target_price': target_price,
            'num_analysts': num_analysts,
            'recommendation': recommendation
        }
    except Exception as e:
        print(f"  Analyst ratings error: {e}")
        return {}

# ─────────────────────────────────────────
# INSTITUTIONAL OWNERSHIP — yfinance only
# ─────────────────────────────────────────
def get_institutional_ownership(ticker):
    print(f"  🏦 Fetching institutional ownership for {ticker}...")
    try:
        import yfinance as yf
        stock = yf.Ticker(ticker)
        holders = stock.institutional_holders
        if holders is not None and not holders.empty:
            institutions = []
            for _, row in holders.head(5).iterrows():
                pct_change = float(row.get('pctChange', 0) or 0)
                institutions.append({
                    'name': str(row.get('Holder', 'Unknown')),
                    'shares': int(row.get('Shares', 0) or 0),
                    'value': float(row.get('Value', 0) or 0),
                    'pct_held': float(row.get('pctHeld', 0) or 0),
                    'change': pct_change,
                })
            buyers = [i for i in institutions if i['change'] > 0]
            sellers = [i for i in institutions if i['change'] < 0]
            net = 'Accumulating' if len(buyers) > len(sellers) else 'Distributing' if len(sellers) > len(buyers) else 'Neutral'
            print(f"  Institutional ✅ {len(institutions)} holders | {len(buyers)} buying / {len(sellers)} selling | {net}")
            return {
                'institutions': institutions,
                'buyers': len(buyers),
                'sellers': len(sellers),
                'net': net
            }
        print(f"  Institutional ⚠️ No data")
        return {}
    except Exception as e:
        print(f"  Institutional error: {e}")
        return {}

# ─────────────────────────────────────────
# EARNINGS — next earnings only (yfinance)
# ─────────────────────────────────────────
def get_next_earnings(ticker):
    """Get next earnings date using yfinance"""
    print(f"  📅 Fetching next earnings date for {ticker}...")
    try:
        import yfinance as yf
        ticker_obj = yf.Ticker(ticker)
        info = ticker_obj.info
        
        # yfinance provides earnings date
        earnings_dates = ticker_obj.earnings_dates
        
        if earnings_dates is not None and not earnings_dates.empty:
            next_earnings = earnings_dates.iloc[0]
            earnings_date = str(next_earnings.name.date())
            eps_estimate = next_earnings.get('Surprise(%)', 'N/A')
            print(f"  Next earnings ✅ {earnings_date}")
            return {'next_date': earnings_date, 'eps_estimate': eps_estimate}
        
        print(f"  Next earnings ⚠️ None scheduled")
        return {}
    except Exception as e:
        print(f"  Next earnings error: {e}")
        return {}

# ─────────────────────────────────────────
# TV INDICATORS — Daily + 4H + 1H
# ─────────────────────────────────────────
def get_tv_indicators_for_interval(ticker, interval, interval_name):
    from tradingview_ta import TA_Handler
    exchanges = ["NASDAQ", "NYSE", "AMEX"]
    for ex in exchanges:
        try:
            handler = TA_Handler(
                symbol=ticker.replace('.L', ''),
                screener="america" if '.L' not in ticker else "uk",
                exchange=ex,
                interval=interval
            )
            analysis = handler.get_analysis()
            ind = analysis.indicators
            summary = analysis.summary
            return {
                'recommendation': summary.get('RECOMMENDATION', 'N/A'),
                'buy_signals': summary.get('BUY', 0),
                'sell_signals': summary.get('SELL', 0),
                'neutral_signals': summary.get('NEUTRAL', 0),
                'rsi': round(ind.get('RSI', 0) or 0, 2),
                'stoch_k': round(ind.get('Stoch.K', 0) or 0, 2),
                'stoch_d': round(ind.get('Stoch.D', 0) or 0, 2),
                'cci': round(ind.get('CCI20', 0) or 0, 2),
                'adx': round(ind.get('ADX', 0) or 0, 2),
                'macd': round(ind.get('MACD.macd', 0) or 0, 4),
                'macd_signal': round(ind.get('MACD.signal', 0) or 0, 4),
                'ema20': round(ind.get('EMA20', 0) or 0, 2),
                'ema50': round(ind.get('EMA50', 0) or 0, 2),
                'ema100': round(ind.get('EMA100', 0) or 0, 2),
                'ema200': round(ind.get('EMA200', 0) or 0, 2),
                'bb_upper': round(ind.get('BB.upper', 0) or 0, 2),
                'bb_lower': round(ind.get('BB.lower', 0) or 0, 2),
                'close': round(ind.get('close', 0) or 0, 2),
                'high': round(ind.get('high', 0) or 0, 2),
                'low': round(ind.get('low', 0) or 0, 2),
                'volume': ind.get('volume', 0),
                'pivot_r1': round(ind.get('Pivot.M.Classic.R1', 0) or 0, 2),
                'pivot_s1': round(ind.get('Pivot.M.Classic.S1', 0) or 0, 2),
                'pivot_r2': round(ind.get('Pivot.M.Classic.R2', 0) or 0, 2),
                'pivot_s2': round(ind.get('Pivot.M.Classic.S2', 0) or 0, 2),
            }
        except:
            continue
    return {}

def get_tv_indicators(ticker):
    print(f"  📊 Fetching TV indicators for {ticker}...")
    try:
        from tradingview_ta import Interval
        result = {}
        daily = get_tv_indicators_for_interval(ticker, Interval.INTERVAL_1_DAY, "Daily")
        if daily:
            result['daily'] = daily
            print(f"    Daily ✅ RSI:{daily.get('rsi')} MACD:{'Bull' if daily.get('macd',0) > daily.get('macd_signal',0) else 'Bear'}")
        h4 = get_tv_indicators_for_interval(ticker, Interval.INTERVAL_4_HOURS, "4H")
        if h4:
            result['h4'] = h4
            print(f"    4H    ✅ RSI:{h4.get('rsi')} MACD:{'Bull' if h4.get('macd',0) > h4.get('macd_signal',0) else 'Bear'}")
        h1 = get_tv_indicators_for_interval(ticker, Interval.INTERVAL_1_HOUR, "1H")
        if h1:
            result['h1'] = h1
            print(f"    1H    ✅ RSI:{h1.get('rsi')} MACD:{'Bull' if h1.get('macd',0) > h1.get('macd_signal',0) else 'Bear'}")
        if daily:
            result.update(daily)
        return result
    except Exception as e:
        print(f"  TV indicators error: {e}")
        return {}

# ─────────────────────────────────────────
# ATR — yfinance
# ─────────────────────────────────────────
def get_atr(ticker, period=14):
    try:
        import yfinance as yf
        df = yf.Ticker(ticker).history(period='1mo')
        if len(df) < 2:
            return 0
        atr = round((df['High'] - df['Low']).rolling(period).mean().iloc[-1], 2)
        return atr if atr > 0 else 0
    except:
        return 0

# ─────────────────────────────────────────
# SENTIMENT
# ─────────────────────────────────────────
def detect_sentiment(headlines):
    bullish_words = ['upgrade','beat','growth','buy','bullish','contract','partnership','approval','record','surge','raised','strong','profit','wins','deal']
    bearish_words = ['downgrade','miss','loss','sell','bearish','lawsuit','investigation','decline','warning','cut','weak','fraud','recall','fine','crash']
    text = ' '.join(headlines).lower()
    bull = sum(1 for w in bullish_words if w in text)
    bear = sum(1 for w in bearish_words if w in text)
    if bull > bear + 1: return 'Bullish'
    elif bear > bull + 1: return 'Bearish'
    else: return 'Mixed'

# ─────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────
def get_volume_analysis(ticker):
    """Get volume data and analysis"""
    try:
        import yfinance as yf
        hist = yf.download(ticker, period='60d', progress=False)
        
        if hist is None or hist.empty or len(hist) == 0:
            print(f"  📊 Volume: no data")
            return {}
        
        current_vol = hist['Volume'].iloc[-1]
        avg_vol_20 = hist['Volume'].tail(20).mean()
        avg_vol_50 = hist['Volume'].tail(50).mean()
        
        vol_vs_avg = ((current_vol - avg_vol_20) / avg_vol_20) * 100 if avg_vol_20 > 0 else 0
        
        # Trend: is volume increasing or decreasing?
        vol_trend = "Increasing" if current_vol > avg_vol_20 else "Decreasing"
        
        print(f"  📊 Volume data ✅")
        return {
            'current': float(current_vol),
            'avg_20d': float(avg_vol_20),
            'avg_50d': float(avg_vol_50),
            'vs_avg_pct': float(vol_vs_avg),
            'trend': vol_trend
        }
    except Exception as e:
        print(f"  📊 Volume error: {e}")
        return {}


def get_sector_rs(ticker, sector='XLK'):
    """Get relative strength vs SPY"""
    try:
        import yfinance as yf
        
        # Get 60-day performance
        ticker_hist = yf.download(ticker, period='60d', progress=False)
        spy_hist = yf.download('SPY', period='60d', progress=False)
        
        if ticker_hist is None or ticker_hist.empty or spy_hist is None or spy_hist.empty:
            print(f"  📈 Sector RS: no data")
            return {}
        
        ticker_return = ((ticker_hist['Close'].iloc[-1] - ticker_hist['Close'].iloc[0]) / ticker_hist['Close'].iloc[0]) * 100
        spy_return = ((spy_hist['Close'].iloc[-1] - spy_hist['Close'].iloc[0]) / spy_hist['Close'].iloc[0]) * 100
        
        rs = ticker_return - spy_return
        rs_status = "Outperforming" if rs > 0 else "Underperforming"
        
        print(f"  📈 Sector RS ✅")
        return {
            'ticker_return': float(ticker_return),
            'spy_return': float(spy_return),
            'rs_vs_spy': float(rs),
            'status': rs_status
        }
    except Exception as e:
        print(f"  📈 Sector RS error: {e}")
        return {}


    print(f"\n🔍 Getting all data for {ticker}...")
    indicators = get_tv_indicators(ticker)
    atr = get_atr(ticker)
    if isinstance(indicators, dict):
        indicators['atr_yf'] = atr
    
    # Get volume and RS
    volume_data = get_volume_analysis(ticker)
    rs_data = get_sector_rs(ticker)
    
    return {
        'ticker': ticker,
        'news': [],  # Skip Finnhub news (blocked by network)
        'macro': get_macro_news(),
        'insiders': [],  # Skip Finnhub insiders (blocked by network)
        'earnings': get_next_earnings(ticker),  # Use yfinance only
        'next_earnings': get_next_earnings(ticker),
        'short': get_short_interest(ticker),  # yfinance version
        'analysts': {},  # Skip Finnhub analysts (blocked by network)
        'institutional': get_institutional_ownership(ticker),  # yfinance
        'indicators': indicators,
        'volume': volume_data,
        'relative_strength': rs_data,
    }

# ─────────────────────────────────────────
# MAIN DATA COLLECTION
# ─────────────────────────────────────────
def get_all_data(ticker):
    """Fetch ALL data for a ticker - called by run.py"""
    print(f"\n🔍 Getting all data for {ticker}...")
    indicators = get_tv_indicators(ticker)
    atr = get_atr(ticker)
    if isinstance(indicators, dict):
        indicators['atr_yf'] = atr
    
    # Get volume and RS
    volume_data = get_volume_analysis(ticker)
    rs_data = get_sector_rs(ticker)
    
    return {
        'ticker': ticker,
        'news': [],  # Skip Finnhub news (blocked by network)
        'macro': [],  # Will be added separately
        'insiders': [],  # Skip Finnhub insiders (blocked by network)
        'earnings': get_next_earnings(ticker),  # yfinance version
        'next_earnings': get_next_earnings(ticker),  # yfinance version
        'short': get_short_interest(ticker),  # yfinance version
        'analysts': get_analyst_ratings(ticker),  # yfinance version
        'institutional': get_institutional_ownership(ticker),  # yfinance
        'indicators': indicators,
        'volume': volume_data,
        'relative_strength': rs_data,
    }

# ─────────────────────────────────────────
# FORMAT FOR CLAUDE
# ─────────────────────────────────────────
def format_for_claude(ticker, data):
    tv = data.get('indicators', {})
    daily = tv.get('daily', tv)
    h4 = tv.get('h4', {})
    h1 = tv.get('h1', {})
    atr = tv.get('atr_yf', tv.get('atr', 0))
    news = data.get('news', [])
    macro = data.get('macro', [])
    insiders = data.get('insiders', [])
    earnings = data.get('earnings', {})
    next_earnings = data.get('next_earnings', {})
    short = data.get('short', {})
    analysts = data.get('analysts', {})
    institutional = data.get('institutional', {})
    
    # Get volume and RS data
    volume = data.get('volume', {})
    rs = data.get('relative_strength', {})

    sentiment = detect_sentiment([n['title'] for n in news] + macro)
    news_text = "\n".join([f"  [{n['date']}] {n['title']} ({n['source']})" for n in news[:6]])
    macro_text = "\n".join([f"  - {m}" for m in macro[:6]])
    buys = [i for i in insiders if 'P' in i.get('type','') or 'Buy' in i.get('type','')]
    sells = [i for i in insiders if 'S' in i.get('type','') or 'Sale' in i.get('type','')]
    insider_text = ""
    for i in insiders[:5]:
        val = f"${i['value']:,.0f}" if i.get('value') else "N/A"
        type_label = i['type'] if i['type'] not in ['N/A', 'None', None] else 'type unavailable'
        insider_text += f"  {i['date']} | {i['name']} | {type_label} | {i['shares']} shares | {val}\n"
    inst_list = institutional.get('institutions', [])
    inst_text = "\n".join([
        f"  {i['name']} | {i['pct_held']*100:.1f}% held | {'🟢 +' if i['change']>0 else '🔴 '}{i['change']*100:.2f}% change"
        for i in inst_list[:5]
    ])
    mtf_text = ""
    if h4:
        mtf_text += f"\n4H: RSI:{h4.get('rsi')} | MACD:{'🟢Bull' if h4.get('macd',0)>h4.get('macd_signal',0) else '🔴Bear'} | EMA20:{h4.get('ema20')} EMA50:{h4.get('ema50')} EMA200:{h4.get('ema200')} | Signal:{h4.get('recommendation')} ({h4.get('buy_signals')}B/{h4.get('sell_signals')}S)"
    if h1:
        mtf_text += f"\n1H: RSI:{h1.get('rsi')} | MACD:{'🟢Bull' if h1.get('macd',0)>h1.get('macd_signal',0) else '🔴Bear'} | EMA20:{h1.get('ema20')} EMA50:{h1.get('ema50')} EMA200:{h1.get('ema200')} | Signal:{h1.get('recommendation')} ({h1.get('buy_signals')}B/{h1.get('sell_signals')}S)"

    short_flag = '🚨 HIGH — squeeze potential!' if float(short.get('short_pct',0) or 0) > 15 else '⚠️ Moderate' if float(short.get('short_pct',0) or 0) > 8 else '✅ Low'

    return f"""
REAL-TIME DATA FOR {ticker}:

━━━ 📰 STOCK NEWS (Finnhub) — Sentiment: {sentiment} ━━━
{news_text if news_text else '  No recent news found'}

━━━ 🌍 MACRO NEWS (RSS) ━━━
{macro_text if macro_text else '  No macro news fetched'}

━━━ 👤 INSIDER ACTIVITY ━━━
Recent: {len(buys)} buys | {len(sells)} sells
{insider_text if insider_text else '  No recent transactions'}

━━━ 🏦 INSTITUTIONAL OWNERSHIP (13F) ━━━
Net: {institutional.get('net','N/A')} | {institutional.get('buyers',0)} buying / {institutional.get('sellers',0)} selling
{inst_text if inst_text else '  No institutional data'}

━━━ 📅 EARNINGS ━━━
  Last: {earnings.get('actual_eps','N/A')} vs est {earnings.get('estimate_eps','N/A')} | Surprise: {earnings.get('surprise_pct','N/A')}% | Period: {earnings.get('last_date','N/A')}
  Next: {next_earnings.get('next_date','Not scheduled')} | EPS est: {next_earnings.get('eps_estimate','N/A')}

━━━ 📉 SHORT INTEREST ━━━
  {short.get('short_pct','N/A')}% float | {short.get('days_to_cover','N/A')} days to cover | {short_flag}

━━━ 📊 VOLUME ANALYSIS ━━━
  {f"Current: {volume.get('current', 0):,.0f}" if volume else "Volume data unavailable"} | {f"20D Avg: {volume.get('avg_20d', 0):,.0f}" if volume else ""} | {f"50D Avg: {volume.get('avg_50d', 0):,.0f}" if volume else ""}
  {f"vs Avg: {volume.get('vs_avg_pct', 0):+.1f}% | Trend: {volume.get('trend', 'N/A')}" if volume else ""}

━━━ 📈 SECTOR RELATIVE STRENGTH (vs SPY) ━━━
  {f"{ticker} Return (60D): {rs.get('ticker_return', 0):+.2f}%" if rs else "RS data unavailable"} | {f"SPY Return: {rs.get('spy_return', 0):+.2f}%" if rs else ""}
  {f"RS: {rs.get('rs_vs_spy', 0):+.2f}% | Status: {rs.get('status', 'N/A')}" if rs else ""}

━━━ 🎯 ANALYST RATINGS ━━━
  {analysts.get('bull_pct','N/A')}% bullish | SB:{analysts.get('strong_buy',0)} B:{analysts.get('buy',0)} H:{analysts.get('hold',0)} S:{analysts.get('sell',0)} | Period:{analysts.get('period','N/A')}

━━━ 📊 TECHNICAL INDICATORS ━━━
Daily: RSI:{daily.get('rsi')} | MACD:{'🟢Bull' if daily.get('macd',0)>daily.get('macd_signal',0) else '🔴Bear'} | ADX:{daily.get('adx')} | CCI:{daily.get('cci')}
  EMAs: 20:{daily.get('ema20')} 50:{daily.get('ema50')} 100:{daily.get('ema100')} 200:{daily.get('ema200')}
  BB: Upper:{daily.get('bb_upper')} Lower:{daily.get('bb_lower')}
  Pivots: R2:{daily.get('pivot_r2')} R1:{daily.get('pivot_r1')} S1:{daily.get('pivot_s1')} S2:{daily.get('pivot_s2')}
  Signal: {daily.get('recommendation')} ({daily.get('buy_signals')} Buy / {daily.get('sell_signals')} Sell / {daily.get('neutral_signals')} Neutral)
{mtf_text}

ATR(14): ${atr} — SL buffer: ${round(float(atr)*1.5, 2) if atr else 'N/A'}
"""

if __name__ == "__main__":
    import sys
    ticker = sys.argv[1] if len(sys.argv) > 1 else "IONQ"
    data = get_all_data(ticker)
    print(format_for_claude(ticker, data))