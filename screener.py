"""
APEX Screener v4
────────────────
Sources:
  1. Yahoo Finance predefined screeners (day gainers, most active, most shorted)
  2. yfinance — short interest per ticker
  3. tradingview-ta — RSI / MACD / EMA / signal scoring

Usage:
  python screener.py                          # full scan
  python screener.py --mode watchlist         # watchlist only
  python screener.py --mode gainers           # Yahoo gainers + watchlist
  python screener.py --tickers AAPL,TSLA,NVDA # custom tickers + watchlist
"""

import sys
import json
import requests
import yfinance as yf
import time
from datetime import datetime

# ── Watchlist ──────────────────────────────────────────────────────────────────
WATCHLIST = [
    "SOUN", "IONQ", "RGTI", "QBTS", "CRML",
    "NVDA", "PLTR", "MRVL", "NBIS", "UUUU", "MP", "NEM",
    "BGMS", "ONDS", "HYMC", "APLD", "SOFI", "NVTS", "F"
]

MAX_SCORE = 10
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

YAHOO_SCREENERS = {
    "day_gainers":  "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds=day_gainers&count=50",
    "most_actives": "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds=most_actives&count=50",
    "most_shorted": "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds=most_shorted_stocks&count=50",
}

# ── 1. Yahoo Finance ───────────────────────────────────────────────────────────
def get_yahoo_candidates(sources=None):
    print("📡 Fetching Yahoo Finance screeners...")
    if sources is None:
        sources = list(YAHOO_SCREENERS.keys())
    seen, tickers = set(), []
    for name in sources:
        url = YAHOO_SCREENERS.get(name)
        if not url:
            continue
        try:
            r = requests.get(url, headers=HEADERS, timeout=10)
            r.raise_for_status()
            quotes = r.json().get("finance", {}).get("result", [{}])[0].get("quotes", [])
            added = 0
            for q in quotes:
                sym = q.get("symbol", "")
                if sym and "." not in sym and sym not in seen:
                    seen.add(sym)
                    tickers.append(sym)
                    added += 1
            print(f"  ✅ {name:<15} +{added} tickers")
        except Exception as e:
            print(f"  ⚠️  {name:<15} error: {e}")
    print(f"  → {len(tickers)} unique Yahoo candidates\n")
    return tickers

# ── 2. Short Interest ──────────────────────────────────────────────────────────
def get_short_pct(ticker):
    try:
        info = yf.Ticker(ticker).info
        if not info:
            return 0.0
        val = info.get("shortPercentOfFloat")
        if val is not None and val > 0:
            return min(round(float(val) * 100, 2), 100.0)
        shares_short = info.get("sharesShort") or 0
        float_shares = info.get("floatShares") or 0
        if shares_short and float_shares:
            return min(round((shares_short / float_shares) * 100, 2), 100.0)
        return 0.0
    except Exception:
        return 0.0

# ── 3. TradingView TA ──────────────────────────────────────────────────────────
def get_tv_score(ticker):
    from tradingview_ta import TA_Handler, Interval
    for i, exchange in enumerate(["NASDAQ", "NYSE", "AMEX", "OTC"]):
        if i > 0:
            time.sleep(0.3)
        try:
            handler = TA_Handler(
                symbol=ticker, screener="america",
                exchange=exchange, interval=Interval.INTERVAL_1_DAY
            )
            analysis  = handler.get_analysis()
            ind       = analysis.indicators
            recommend = analysis.summary.get("RECOMMENDATION", "")
            rsi         = ind.get("RSI", 50) or 50
            macd        = ind.get("MACD.macd", 0) or 0
            macd_signal = ind.get("MACD.signal", 0) or 0
            close       = ind.get("close", 0) or 0
            ema200      = ind.get("EMA200", 0) or 0
            breakdown = {
                "rsi_oversold": 2 if rsi < 40 else 0,
                "macd_bullish": 2 if macd > macd_signal else 0,
                "above_ema200": 1 if (close and ema200 and close > ema200) else 0,
                "strong_buy":   2 if recommend == "STRONG_BUY" else 0,
            }
            return sum(breakdown.values()), breakdown, recommend
        except Exception:
            continue
    return 0, {}, "error"

# ── 4. Score ticker ────────────────────────────────────────────────────────────
def score_ticker(ticker):
    tv_score, breakdown, recommend = get_tv_score(ticker)
    short_pct = get_short_pct(ticker)

    # SI score
    si_score = 3 if short_pct > 20 else 2 if short_pct > 10 else 1 if short_pct > 5 else 0

    # If TV failed completely, score on SI only
    if not breakdown:
        if short_pct == 0:
            return None
        total = si_score
        grade = "B" if total >= 2 else "C"
        return {
            "ticker": ticker, "score": total, "max_score": MAX_SCORE,
            "grade": grade, "style": "watch", "recommend": "N/A",
            "rsi_oversold": False, "macd_bullish": False,
            "above_ema200": False, "strong_buy": False,
            "short_pct": round(short_pct, 1), "watchlist": ticker in WATCHLIST,
        }

    total = tv_score + si_score
    pct   = total / MAX_SCORE
    grade = "A+" if pct >= 0.75 else "A" if pct >= 0.60 else "B+" if pct >= 0.45 else "B" if pct >= 0.30 else "C"

    if short_pct > 15 and breakdown.get("rsi_oversold"):
        style = "squeeze"
    elif breakdown.get("macd_bullish") and breakdown.get("rsi_oversold"):
        style = "reversal"
    elif breakdown.get("strong_buy") and breakdown.get("above_ema200"):
        style = "momentum"
    else:
        style = "watch"

    return {
        "ticker":       ticker,
        "score":        total,
        "max_score":    MAX_SCORE,
        "grade":        grade,
        "style":        style,
        "recommend":    recommend,
        "rsi_oversold": bool(breakdown.get("rsi_oversold")),
        "macd_bullish": bool(breakdown.get("macd_bullish")),
        "above_ema200": bool(breakdown.get("above_ema200")),
        "strong_buy":   bool(breakdown.get("strong_buy")),
        "short_pct":    round(short_pct, 1),
        "watchlist":    ticker in WATCHLIST,
    }

# ── 5. Batch score ─────────────────────────────────────────────────────────────
def score_batch(tickers):
    results, total = [], len(tickers)
    for i, ticker in enumerate(tickers, 1):
        print(f"  [{i:>3}/{total}] {ticker:<8}", end=" ", flush=True)
        result = score_ticker(ticker)
        if result:
            results.append(result)
            wl = "★ " if result["watchlist"] else "  "
            print(f"{wl}{result['grade']:>2}  score={result['score']}/{result['max_score']}  {result['style']:<10}  short={result['short_pct']:>5.1f}%")
        else:
            print("—  (no data)")
        time.sleep(0.2)
    results.sort(key=lambda x: (x["score"], x["watchlist"]), reverse=True)
    return results

# ── 6. Print table ─────────────────────────────────────────────────────────────
def print_table(results, top_n=30):
    icons = {"A+": "🏆", "A": "✅", "B+": "🔵", "B": "🟡", "C": "❌"}
    print(f"\n{'='*70}")
    print(f"  🏆 TOP {top_n} — APEX SCREENER")
    print(f"{'='*70}")
    for grade in ("A+", "A", "B+", "B", "C"):
        group = [r for r in results[:top_n] if r["grade"] == grade]
        if not group:
            continue
        print(f"\n{icons[grade]} Grade {grade}")
        for r in group:
            flags = []
            if r["rsi_oversold"]: flags.append("RSI<40")
            if r["macd_bullish"]: flags.append("MACD↑")
            if r["above_ema200"]: flags.append("EMA200✓")
            if r["strong_buy"]:   flags.append("STRONG BUY")
            if r["short_pct"] > 15: flags.append(f"SI={r['short_pct']}%")
            wl = " ★" if r["watchlist"] else ""
            print(f"  {r['ticker']:<8}{wl:<3} score={r['score']}/{r['max_score']}  {r['style']:<10}  {'  '.join(flags)}")
    print(f"\n  Showing top {min(top_n, len(results))} of {len(results)} scored")

# ── 7. Main ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"\n🚀 APEX Screener — {datetime.now().strftime('%d/%m/%Y %H:%M')}\n")

    # Parse args
    mode = "full"
    if "--mode" in sys.argv:
        mode = sys.argv[sys.argv.index("--mode") + 1]

    custom_tickers = []
    if "--tickers" in sys.argv:
        idx = sys.argv.index("--tickers") + 1
        custom_tickers = [t.strip() for t in sys.argv[idx].split(",") if t.strip()]
        print(f"📌 Custom tickers: {custom_tickers}")

    # Build ticker list
    if custom_tickers:
        all_tickers = list(dict.fromkeys(custom_tickers + WATCHLIST))
        print(f"📋 Scanning {len(all_tickers)} tickers (custom + watchlist)\n")
    elif mode == "custom":
        # Custom mode with no tickers = watchlist only
        all_tickers = list(dict.fromkeys(WATCHLIST))
        print(f"📋 Scanning watchlist — {len(all_tickers)} tickers\n")
    elif mode == "watchlist":
        all_tickers = list(dict.fromkeys(WATCHLIST))
        print(f"📋 Scanning watchlist — {len(all_tickers)} tickers\n")
    elif mode == "gainers":
        yahoo = get_yahoo_candidates(["day_gainers"])
        all_tickers = list(dict.fromkeys(yahoo + WATCHLIST))
        print(f"📋 Scanning {len(all_tickers)} tickers (gainers + watchlist)\n")
    elif mode == "shorted":
        yahoo = get_yahoo_candidates(["most_shorted"])
        all_tickers = list(dict.fromkeys(yahoo + WATCHLIST))
        print(f"📋 Scanning {len(all_tickers)} tickers (shorted + watchlist)\n")
    else:  # full
        yahoo = get_yahoo_candidates()
        all_tickers = list(dict.fromkeys(yahoo + WATCHLIST))
        print(f"📋 Scanning {len(all_tickers)} tickers (full)\n")

    # Run scoring
    results = score_batch(all_tickers)

    # Print table
    print_table(results)

    # Save JSON for dashboard
    with open("screener_results.json", "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n💾 Saved screener_results.json")
    print(f"✅ Done — {len(results)} tickers scored | {datetime.now().strftime('%H:%M:%S')}\n")
