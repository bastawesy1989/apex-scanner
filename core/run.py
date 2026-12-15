import os
import sys
import time
import json
import base64
import threading
from datetime import datetime

# Add /root/core to Python path for macro_events and other core modules
sys.path.insert(0, '/root/core')

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from anthropic import Anthropic
from fundamentals import get_fundamentals, format_fundamentals
from data_sources import get_all_data, format_for_claude
from config import ANTHROPIC_KEY

client = Anthropic(api_key=ANTHROPIC_KEY)

TICKERS = [
    "SGLN", "SOUN", "ONDS", "CRML", "BGMS", "KEEL", "QTTB", "SERV",
    "POET", "EQX", "SOFI", "NVTS", "CDE", "RGTI", "QBTS", "USAR",
    "ALGM", "APLD", "HYMC", "MP", "GM", "NEM", "PLTR", "MRVL", "NBIS",
    "NVDA", "GOOG", "MSFT", "AMD", "STX", "RMAP", "PHSP", "SSLN",
    "IONQ", "UUUU"
]

TIMEFRAMES = {"15m": "15", "1h": "60", "4h": "240", "1D": "D"}
OUTPUT_DIR = "screenshots"
RESULTS_DIR = "results"

# Stop event for cancellation
stop_event = threading.Event()

def get_driver():
    from webdriver_manager.chrome import ChromeDriverManager
    from selenium.webdriver.chrome.service import Service
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--no-first-run")
    options.add_argument("--disable-background-networking")
    options.add_argument("--disable-default-apps")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)
def load_cookies(driver):
    driver.get("https://www.tradingview.com")
    time.sleep(2)
    with open("tv_cookies.json", "r") as f:
        cookies = json.load(f)
    for cookie in cookies:
        try:
            driver.add_cookie(cookie)
        except:
            pass
    driver.refresh()
    time.sleep(3)

def take_screenshots(tickers):
    if stop_event.is_set():
        return
    print("\n📸 STEP 1: Taking screenshots...")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for f in os.listdir(OUTPUT_DIR):
        if f.endswith('.png'):
            os.remove(os.path.join(OUTPUT_DIR, f))
    print("  Old screenshots cleared ✅")
    driver = get_driver()
    load_cookies(driver)
    total = len(tickers) * len(TIMEFRAMES)
    count = 0
    for ticker in tickers:
        if stop_event.is_set():
            print("⛔ Scan cancelled!")
            break
        for tf_name, tf_value in TIMEFRAMES.items():
            if stop_event.is_set():
                break
            url = f"https://www.tradingview.com/chart/?symbol={ticker}&interval={tf_value}"
            driver.get(url)
            time.sleep(4)
            driver.save_screenshot(f"{OUTPUT_DIR}/{ticker}_{tf_name}.png")
            count += 1
            print(f"  [{count}/{total}] {ticker} {tf_name} ✅")
    driver.quit()
    print("📸 Screenshots done!\n")

def encode_image(path):
    with open(path, "rb") as f:
        return base64.standard_b64encode(f.read()).decode("utf-8")

def detect_divergence(tv_data_daily, tv_data_4h):
    """Detect RSI and MACD divergence between timeframes"""
    signals = []
    
    try:
        # RSI divergence hints
        rsi_daily = tv_data_daily.get('rsi', 50)
        rsi_4h = tv_data_4h.get('rsi', 50)
        
        if rsi_daily > 70 and rsi_4h < 60:
            signals.append("⚠️ Potential bearish RSI divergence — Daily overbought but 4H cooling")
        elif rsi_daily < 30 and rsi_4h > 40:
            signals.append("🚀 Potential bullish RSI divergence — Daily oversold but 4H recovering")
            
        # MACD divergence hints
        macd_daily = tv_data_daily.get('macd', 0)
        macd_4h = tv_data_4h.get('macd', 0)
        macd_sig_daily = tv_data_daily.get('macd_signal', 0)
        macd_sig_4h = tv_data_4h.get('macd_signal', 0)
        
        if macd_daily > macd_sig_daily and macd_4h < macd_sig_4h:
            signals.append("⚠️ MACD divergence — Daily bullish but 4H turning bearish")
        elif macd_daily < macd_sig_daily and macd_4h > macd_sig_4h:
            signals.append("🚀 MACD divergence — 4H turning bullish despite Daily weakness")
            
        # Stochastic
        stoch_daily = tv_data_daily.get('stoch_k', 50)
        stoch_4h = tv_data_4h.get('stoch_k', 50)
        
        if stoch_daily > 80 and stoch_4h < 50:
            signals.append("⚠️ Stochastic divergence — Daily overbought, 4H neutral")
        elif stoch_daily < 20 and stoch_4h > 50:
            signals.append("🚀 Stochastic divergence — Daily oversold, 4H recovering")
            
        # BB squeeze detection
        bb_upper = tv_data_daily.get('bb_upper', 0)
        bb_lower = tv_data_daily.get('bb_lower', 0)
        close = tv_data_daily.get('close', 0)
        if bb_upper and bb_lower and close:
            bb_width = ((bb_upper - bb_lower) / close) * 100
            if bb_width < 5:
                signals.append("⚡ BB Squeeze detected — explosive move incoming!")
                
    except:
        pass
        
    return signals

def analyse_ticker(ticker):
    if stop_event.is_set():
        return None
        
    print(f"\n{'='*50}")
    print(f"🧠 Analysing {ticker}...")
    
    # Get fundamentals
    fund_data = get_fundamentals(ticker)
    fund_text = format_fundamentals(ticker, fund_data)
    
    # Get real-time data (news + TV indicators + SEC)
    rt_data = get_all_data(ticker)
    rt_text = format_for_claude(ticker, rt_data)
    
    # Get 4H indicators for divergence
    try:
        from tradingview_ta import TA_Handler, Interval
        handler_4h = TA_Handler(
            symbol=ticker.replace('.L', ''),
            screener="america",
            exchange="NASDAQ",
            interval=Interval.INTERVAL_4_HOURS
        )
        analysis_4h = handler_4h.get_analysis()
        tv_4h = {
            'rsi': analysis_4h.indicators.get('RSI', 50),
            'macd': analysis_4h.indicators.get('MACD.macd', 0),
            'macd_signal': analysis_4h.indicators.get('MACD.signal', 0),
            'stoch_k': analysis_4h.indicators.get('Stoch.K', 50),
        }
    except:
        tv_4h = {}
    
    # Detect divergence
    divergence_signals = detect_divergence(rt_data.get('indicators', {}), tv_4h)
    divergence_text = "\n".join(divergence_signals) if divergence_signals else "No divergence detected"

    # Build image content
    content = []
    images_found = 0
    for tf in ["15m", "1h", "4h", "1D"]:
        path = f"{OUTPUT_DIR}/{ticker}_{tf}.png"
        if os.path.exists(path):
            content.append({"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": encode_image(path)}})
            content.append({"type": "text", "text": f"This is the {tf} timeframe for {ticker}"})
            images_found += 1

    if images_found == 0:
        return None

    content.append({"type": "text", "text": f"""You are an expert trader analysing {ticker}.

FUNDAMENTAL DATA:
{fund_text}

REAL-TIME MARKET DATA:
{rt_text}

DIVERGENCE ANALYSIS:
{divergence_text}

Chart colours: ORANGE=21EMA, RED=50EMA, PURPLE=100EMA, BLUE=200EMA, YELLOW=AVWAPs (CRITICAL), GREEN/RED zones=Volumatic S/R, Adaptive Trend=diagonal trendlines, SMC=CHoCH/BOS labels, Liquidity Profile=right side bars.

Using ALL the data above (fundamentals + real-time indicators + news + SEC filings + divergence signals + chart screenshots), provide a COMPLETE analysis.

Write like an experienced trader explaining to a friend — conversational, direct, actionable.

Output ONLY valid JSON, no markdown, no extra text:

{{
  "ticker": "{ticker}",
  "bias": "Bullish|Bearish|Neutral",
  "technical_grade": "A+|A|B+|B|C",
  "fundamental_grade": "Strong|Neutral|Weak",
  "overall_grade": "A+|A|B+|B|C",
  "summary": "2-3 sentences — what you see, why it matters, what to watch",
  "why": "One sentence — WHY this is or isnt a good setup",
  "divergence": "Any divergence detected? What does it mean?",
  "entry": "$X",
  "sl": "$X",
  "tp1": "$X",
  "tp2": "$X",
  "rr": "X:1",
  "entry_reason": "Why this entry level",
  "sl_reason": "Why this SL level — reference ATR/pivots",
  "atr_note": "Position sizing note based on volatility",
  "early_warning": "Coiling, trendline forming, breakout imminent?",
  "patterns": ["pattern1", "pattern2"],
  "key_resistance": "$X",
  "key_support": "$X",
  "pivot_r1": "$X",
  "pivot_s1": "$X",
  "avwap_confluence": "$X",
  "ema_stack": "Bullish|Bearish|Mixed",
  "volume_state": "Expanding|Contracting|Neutral",
  "elliott_wave": "Brief EW count",
  "rsi_state": "Overbought|Oversold|Neutral",
  "macd_state": "Bullish cross|Bearish cross|Neutral",
  "bb_state": "Squeeze|Upper band|Lower band|Mid",
  "macro_sensitivity": "How sensitive to CPI/FOMC/rates",
  "news_sentiment": "Bullish|Bearish|Mixed",
  "sec_insider": "Any notable insider activity from filings",
  "short_squeeze_potential": "High|Medium|Low",
  "dont_chase": true,
  "wait_for": "What to wait for before entering"
}}"""
    })

    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=2000,
        messages=[{"role": "user", "content": content}]
    )
    
    # Handle web search tool responses — extract text blocks only
    text = ""
    for block in response.content:
        if hasattr(block, 'text'):
            text += block.text
    text = text.strip()
    try:
        if text.startswith('```'):
            text = text.split('```')[1]
            if text.startswith('json'):
                text = text[4:]
        result = json.loads(text.strip())
        result['short_pct'] = rt_data.get('short', {}).get('short_pct', 0)
        result['days_to_cover'] = rt_data.get('short', {}).get('days_to_cover', 0)
        result['analyst_bull_pct'] = rt_data.get('analysts', {}).get('bull_pct', 0)
        result['next_earnings_date'] = rt_data.get('next_earnings', {}).get('next_date', 'N/A')
        result['next_earnings_eps'] = rt_data.get('next_earnings', {}).get('eps_estimate', 'N/A')
        return result
    except:
        return {"ticker": ticker, "bias": "Neutral", "overall_grade": "B", "summary": text, "error": True}

def save_results(ticker, data):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    data['last_scanned'] = datetime.now().isoformat()
    with open(f"{RESULTS_DIR}/{ticker}_analysis.json", "w") as f:
        json.dump(data, f, indent=2)

if __name__ == "__main__":
    start = datetime.now()
    print(f"\n🚀 APEX v4 — Starting full run at {start.strftime('%H:%M:%S')}")
    print("Press Ctrl+C to cancel at any time\n")
    
    force = '--force' in sys.argv
    args = [a for a in sys.argv[1:] if a != '--force']
    tickers = [t.upper() for t in args] if args else TICKERS

    if force:
        print("⚡ --force mode: skipping rescan checks\n")

    try:
        take_screenshots(tickers)

        os.makedirs(RESULTS_DIR, exist_ok=True)
        grades = {"A+": [], "A": [], "B+": [], "B": [], "C": []}

        print("🧠 STEP 2: Analysing tickers...")
        for ticker in tickers:
            if stop_event.is_set():
                break

            # Check if ticker needs rescanning based on grade
            result_file = f"{RESULTS_DIR}/{ticker}_analysis.json"
            if not force and os.path.exists(result_file):
                with open(result_file) as f:
                    old = json.load(f)
                grade = old.get('overall_grade', 'B')
                last_scanned = old.get('last_scanned', '')
                if last_scanned:
                    days_ago = (datetime.now() - datetime.fromisoformat(last_scanned)).days
                    limits = {'A+': 1, 'A': 1, 'B+': 2, 'B': 3, 'C': 7}
                    if days_ago < limits.get(grade, 1):
                        print(f"  ⏭️ Skipping {ticker} — {grade} grade, scanned {days_ago}d ago")
                        continue

            result = analyse_ticker(ticker)
            if result:
                save_results(ticker, result)
                grade = result.get('overall_grade', 'B')
                if grade in grades:
                    grades[grade].append(ticker)
                print(f"  ✅ {ticker} — {grade} — {result.get('bias', 'N/A')}")
                
    except KeyboardInterrupt:
        print("\n⛔ Scan cancelled by user!")
        stop_event.set()
    
    end = datetime.now()
    duration = (end - start).seconds // 60
    print(f"\n{'='*60}")
    print(f"✅ APEX v4 COMPLETE — {duration} mins")
    print(f"{'='*60}")
    print(f"🏆 A+: {grades['A+']}")
    print(f"✅ A:  {grades['A']}")
    print(f"🔵 B+: {grades['B+']}")
    print(f"🟡 B:  {grades['B']}")
    print(f"❌ C:  {grades['C']}")
