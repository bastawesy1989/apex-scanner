"""
APEX SCANNER v2.3 - Local Server
Run: python server.py
Then open apex_scanner.html in browser
"""

from flask import Flask, jsonify, request
import yfinance as yf
import requests as req
from datetime import datetime, timedelta
import os

app = Flask(__name__, static_folder='.', static_url_path='')
FINNHUB_KEY = os.getenv("FINNHUB_API_KEY", "")
FINNHUB = "https://finnhub.io/api/v1"

# ── MULTI-USER ────────────────────────────────────────────────────────────────
USERS = {}
# Passwords come from environment variables, never from the code.
if os.getenv("APEX_ADMIN_PASSWORD"):
    USERS[os.getenv("APEX_ADMIN_PASSWORD")] = {"name": "Admin", "role": "admin", "emoji": "🎯"}
if os.getenv("APEX_VIEWER_PASSWORD"):
    USERS[os.getenv("APEX_VIEWER_PASSWORD")] = {"name": "Viewer", "role": "viewer", "emoji": "👀"}

def cors(r):
    r.headers["Access-Control-Allow-Origin"] = "*"
    r.headers["Access-Control-Allow-Headers"] = "*"
    return r
app.after_request(cors)

@app.route("/auth", methods=["POST"])
def auth():
    data = request.get_json()
    pw = data.get("password","") if data else ""
    user = USERS.get(pw)
    if user:
        return jsonify({"ok": True, "name": user["name"], "role": user["role"], "emoji": user["emoji"]})
    return jsonify({"ok": False}), 401

# ── BARS ─────────────────────────────────────────────────────────────────────
TF_MAP = {
    "1Day":("1d","2y"),
    "1Week":("1wk","5y"),
    "1Hour":("1h","6mo"),
    "4Hour":("1h","6mo"),
    "15Min":("15m","60d"),
    "5Min":("5m","5d"),
}

@app.route("/bars")
def bars():
    symbol = request.args.get("symbol","").upper()
    timeframe = request.args.get("timeframe","1Day")
    limit = int(request.args.get("limit","200"))
    yf_sym = symbol.replace("/","-")
    try:
        interval, period = TF_MAP.get(timeframe,("1d","2y"))
        tk = yf.Ticker(yf_sym)
        df = tk.history(period=period, interval=interval)
        if df is None or df.empty:
            return jsonify({"error":"no data"}), 404
        if timeframe == "4Hour":
            df = df.resample("4h").agg({"Open":"first","High":"max","Low":"min","Close":"last","Volume":"sum"}).dropna()
        df = df.tail(limit)
        return jsonify({
            "symbol": symbol,
            "opens":  [round(float(v),4) for v in df["Open"].tolist()],
            "closes": [round(float(v),4) for v in df["Close"].tolist()],
            "highs":  [round(float(v),4) for v in df["High"].tolist()],
            "lows":   [round(float(v),4) for v in df["Low"].tolist()],
            "volumes":[int(v) for v in df["Volume"].tolist()],
            "times":  [str(t) for t in df.index.tolist()],
        })
    except Exception as e:
        return jsonify({"error":str(e)}), 500

# ── QUOTE ────────────────────────────────────────────────────────────────────
@app.route("/quote")
def quote():
    symbol = request.args.get("symbol","").upper()
    yf_sym = symbol.replace("/","-")
    try:
        tk = yf.Ticker(yf_sym)
        info = tk.info
        return jsonify({
            "name": info.get("longName") or info.get("shortName",""),
            "sector": info.get("sector",""),
            "pe": info.get("trailingPE"),
            "forwardPE": info.get("forwardPE"),
            "eps": info.get("trailingEps"),
            "marketCap": info.get("marketCap"),
            "week52High": info.get("fiftyTwoWeekHigh"),
            "week52Low": info.get("fiftyTwoWeekLow"),
            "shortRatio": info.get("shortRatio"),
            "shortPercent": info.get("shortPercentOfFloat"),
            "avgVolume": info.get("averageVolume"),
            "beta": info.get("beta"),
            "priceToBook": info.get("priceToBook"),
            "revenueGrowth": info.get("revenueGrowth"),
            "pegRatio": info.get("pegRatio"),
            "dividendYield": info.get("dividendYield"),
            "currency": info.get("currency",""),
            "exchange": info.get("exchange",""),
        })
    except Exception as e:
        return jsonify({"error":str(e)}), 500

# ── NEWS ─────────────────────────────────────────────────────────────────────
@app.route("/news")
def news():
    symbol = request.args.get("symbol","").upper()
    try:
        to_d = datetime.now().strftime("%Y-%m-%d")
        from_d = (datetime.now()-timedelta(days=7)).strftime("%Y-%m-%d")
        r = req.get(f"{FINNHUB}/company-news?symbol={symbol}&from={from_d}&to={to_d}&token={FINNHUB_KEY}", timeout=8)
        data = r.json()
        if isinstance(data,list):
            return jsonify([{"headline":i.get("headline",""),"url":i.get("url",""),"source":i.get("source",""),"datetime":i.get("datetime",0)} for i in data[:4]])
        return jsonify([])
    except:
        return jsonify([])

# ── SENTIMENT ─────────────────────────────────────────────────────────────────
@app.route("/stock-sentiment")
def stock_sentiment():
    symbol = request.args.get("symbol","").upper()
    # Strip .L for LSE stocks — most social APIs are US only
    us_sym = symbol.replace(".L","")
    result = {}

    # 1. StockTwits — free, no key needed
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json"
        }
        st = req.get(
            f"https://api.stocktwits.com/api/2/streams/symbol/{us_sym}.json",
            headers=headers, timeout=6
        )
        if st.status_code == 200:
            st_data = st.json()
            if not isinstance(st_data, dict):
                result["stocktwits"] = {"error": "invalid response"}
            else:
                msgs = st_data.get("messages", [])
                sym_info = st_data.get("symbol", {})
                bulls = sum(1 for m in msgs
                           if m.get("entities",{}).get("sentiment",{})
                           and m["entities"]["sentiment"].get("basic") == "Bullish")
                bears = sum(1 for m in msgs
                           if m.get("entities",{}).get("sentiment",{})
                           and m["entities"]["sentiment"].get("basic") == "Bearish")
                total = bulls + bears
                result["stocktwits"] = {
                    "bull_pct": round(bulls/total*100) if total > 0 else None,
                    "bear_pct": round(bears/total*100) if total > 0 else None,
                    "message_count": len(msgs),
                    "watchlist_count": sym_info.get("watchlist_count"),
                    "sample_messages": [
                        {
                            "body": m.get("body","")[:120],
                            "sentiment": m.get("entities",{}).get("sentiment",{}).get("basic",""),
                            "username": m.get("user",{}).get("username",""),
                            "likes": m.get("likes",{}).get("total",0)
                        }
                        for m in msgs[:4]
                    ]
                }
        else:
            result["stocktwits"] = {"error": f"status {st.status_code}"}
    except Exception as e:
        result["stocktwits"] = {"error": str(e)}

    # 2. Analyst ratings + price target via Finnhub
    try:
        rec = req.get(f"{FINNHUB}/stock/recommendation?symbol={us_sym}&token={FINNHUB_KEY}", timeout=6)
        rec_data = rec.json()
        if isinstance(rec_data, list) and rec_data:
            latest = rec_data[0]
            result["analyst"] = {
                "buy": latest.get("buy", 0),
                "hold": latest.get("hold", 0),
                "sell": latest.get("sell", 0),
                "strongBuy": latest.get("strongBuy", 0),
                "strongSell": latest.get("strongSell", 0),
                "period": latest.get("period", ""),
            }
    except:
        result["analyst"] = {}

    # 3. Price target
    try:
        pt = req.get(f"{FINNHUB}/stock/price-target?symbol={us_sym}&token={FINNHUB_KEY}", timeout=6)
        pt_data = pt.json()
        result["priceTarget"] = {
            "high": pt_data.get("targetHigh"),
            "low": pt_data.get("targetLow"),
            "mean": pt_data.get("targetMean"),
            "median": pt_data.get("targetMedian"),
            "analysts": pt_data.get("numberOfAnalysts"),
            "lastUpdated": pt_data.get("lastUpdated",""),
        }
    except:
        result["priceTarget"] = {}

    # 4. Put/Call ratio + short interest via yfinance
    try:
        tk = yf.Ticker(symbol.replace("/","-"))
        info = tk.info
        result["market"] = {
            "shortPercent": info.get("shortPercentOfFloat"),
            "shortRatio": info.get("shortRatio"),
            "heldByInsiders": info.get("heldPercentInsiders"),
            "heldByInstitutions": info.get("heldPercentInstitutions"),
            "impliedVolatility": None,  # would need options chain
        }
        # Options put/call ratio if available
        try:
            exp_dates = tk.options
            if exp_dates:
                chain = tk.option_chain(exp_dates[0])
                calls_vol = chain.calls["volume"].sum() if not chain.calls.empty else 0
                puts_vol = chain.puts["volume"].sum() if not chain.puts.empty else 0
                pc_ratio = round(puts_vol / calls_vol, 2) if calls_vol > 0 else None
                result["market"]["putCallRatio"] = pc_ratio
                result["market"]["callsVolume"] = int(calls_vol)
                result["market"]["putsVolume"] = int(puts_vol)
        except:
            pass
    except:
        result["market"] = {}

    return jsonify(result)



# ── EARNINGS ─────────────────────────────────────────────────────────────────
@app.route("/earnings")
def earnings():
    symbol = request.args.get("symbol","").upper()
    try:
        r = req.get(f"{FINNHUB}/calendar/earnings?symbol={symbol}&token={FINNHUB_KEY}", timeout=8)
        data = r.json()
        today = datetime.now().date()
        upcoming = []
        for e in data.get("earningsCalendar",[]):
            try:
                ed = datetime.strptime(e.get("date",""),"%Y-%m-%d").date()
                if ed >= today:
                    upcoming.append({"date":e.get("date",""),"days_away":(ed-today).days,"epsEstimate":e.get("epsEstimate"),"quarter":e.get("quarter")})
            except: pass
        upcoming.sort(key=lambda x:x["days_away"])
        return jsonify(upcoming[:1])
    except:
        return jsonify([])

# ── INSIDER ───────────────────────────────────────────────────────────────────
@app.route("/insider")
def insider():
    symbol = request.args.get("symbol","").upper()
    try:
        r = req.get(f"{FINNHUB}/stock/insider-transactions?symbol={symbol}&token={FINNHUB_KEY}", timeout=8)
        data = r.json()
        cutoff = datetime.now()-timedelta(days=30)
        recent = []
        for t in data.get("data",[])[:20]:
            try:
                td = datetime.strptime(t.get("transactionDate",""),"%Y-%m-%d")
                if td >= cutoff:
                    recent.append({"name":t.get("name",""),"share":t.get("share",0),"transactionCode":t.get("transactionCode",""),"transactionDate":t.get("transactionDate","")})
            except: pass
        buys = [t for t in recent if t["transactionCode"] in ["P","grant"]]
        sells = [t for t in recent if t["transactionCode"]=="S"]
        return jsonify({"buys":len(buys),"sells":len(sells),"recent":recent[:3]})
    except:
        return jsonify({"buys":0,"sells":0,"recent":[]})

# ── MACRO ─────────────────────────────────────────────────────────────────────
# Schedule-based calendar — replaces Finnhub which returns stale/wrong dates
import calendar as _cal

def _nth_wd(y, m, n, wd):
    from datetime import date, timedelta
    d = date(y, m, 1)
    count = 0
    while d.month == m:
        if d.weekday() == wd:
            count += 1
            if count == n: return d
        d += timedelta(1)
    return None

def _last_wd(y, m, wd):
    from datetime import date, timedelta
    import calendar as c
    last = date(y, m, c.monthrange(y, m)[1])
    while last.weekday() != wd: last -= timedelta(1)
    return last

def _build_macro(today):
    events = []
    for offset in [0, 1]:
        y, m = today.year, today.month + offset
        if m > 12: m -= 12; y += 1
        defs = [
            (_nth_wd(y,m,1,4),  "Non-Farm Payrolls (NFP) 🔴",         "HIGH","US","13:30 ET","Biggest US jobs number — miss/beat = vol spike across all markets."),
            (_nth_wd(y,m,2,2),  "US CPI Inflation 🔴",                 "HIGH","US","13:30 ET","Hot = hawkish Fed, bad for growth. Cool = risk-on rally, good for gold."),
            (_nth_wd(y,m,3,2),  "FOMC Meeting / Minutes 🔴",           "HIGH","US","19:00 ET","Rate decision + press conference. Single biggest macro mover."),
            (_nth_wd(y,m,2,1),  "US PPI (Producer Prices)",            "MED", "US","13:30 ET","Leading CPI indicator. Hot PPI = inflation pressure ahead."),
            (_nth_wd(y,m,4,2),  "US GDP Growth Rate",                  "HIGH","US","13:30 ET","Strong GDP = risk-on. Weak = defensive rotation + gold up."),
            (_last_wd(y,m,4),   "US PCE Inflation (Fed Preferred) 🔴", "HIGH","US","13:30 ET","Fed primary gauge. Drives rate cut/hike expectations."),
            (_nth_wd(y,m,1,3),  "BOE Rate Decision 🇬🇧",              "HIGH","UK","12:00 UK","Affects SGLN/SSLN, GBP pairs and UK equities."),
            (_nth_wd(y,m,3,2),  "UK CPI Inflation 🇬🇧",               "MED", "UK","07:00 UK","Drives BOE rate path, affects GBP and gold."),
        ]
        for i in range(1, 6):
            thu = _nth_wd(y, m, i, 3)
            if thu:
                defs.append((thu, "US Jobless Claims", "MED", "US", "13:30 ET", "Weekly jobs indicator. Spike = recession fear, rate cut hope."))
        for dt, name, impact, country, time_str, note in defs:
            if dt:
                days = (dt - today).days
                if 0 <= days <= 30:
                    events.append({"event": name, "date": str(dt), "days_away": days,
                                   "impact": impact, "country": country,
                                   "time": time_str, "note": note,
                                   "actual": None, "estimate": None, "prev": None})
    events.sort(key=lambda x: (x["days_away"], x["country"] != "US"))
    seen, out = set(), []
    for e in events:
        k = (e["date"], e["event"][:20])
        if k not in seen:
            seen.add(k)
            out.append(e)
    return out[:12]

@app.route("/macro")
def macro():
    try:
        return jsonify(_build_macro(datetime.now().date()))
    except Exception as ex:
        return jsonify([])

# ── SENTIMENT ─────────────────────────────────────────────────────────────────
@app.route("/sentiment")
def sentiment():
    try:
        vix = yf.Ticker("^VIX")
        vix_hist = vix.history(period="5d",interval="1d")
        vix_val = round(float(vix_hist["Close"].iloc[-1]),2) if not vix_hist.empty else None
        fg_val = None
        fg_label = None
        if vix_val:
            if vix_val < 15: fg_val,fg_label = 80,"Extreme Greed"
            elif vix_val < 20: fg_val,fg_label = 65,"Greed"
            elif vix_val < 25: fg_val,fg_label = 50,"Neutral"
            elif vix_val < 30: fg_val,fg_label = 35,"Fear"
            else: fg_val,fg_label = 20,"Extreme Fear"
        spy = yf.Ticker("SPY")
        spy_hist = spy.history(period="1y",interval="1d")
        spy_price = float(spy_hist["Close"].iloc[-1]) if not spy_hist.empty else None
        spy_200 = float(spy_hist["Close"].tail(200).mean()) if len(spy_hist)>=200 else None
        spy_above = spy_price > spy_200 if spy_price and spy_200 else None
        return jsonify({"vix":vix_val,"fg_val":fg_val,"fg_label":fg_label,"spy_above_200":spy_above,"spy_price":spy_price})
    except Exception as e:
        return jsonify({"error":str(e)})

# ── SCOUT — SEC EDGAR 13F + Fundamentals ─────────────────────────────────────
@app.route("/scout")
def scout():
    """Screen for hidden gems: fundamental + smart money signals"""
    symbol = request.args.get("symbol","").upper()
    us_sym = symbol.replace(".L","")
    result = {}
    try:
        tk = yf.Ticker(symbol.replace("/","-"))
        info = tk.info
        # Fundamental data
        market_cap = info.get("marketCap", 0) or 0
        revenue_growth = info.get("revenueGrowth") # YoY
        earnings_growth = info.get("earningsGrowth")
        pe = info.get("trailingPE")
        forward_pe = info.get("forwardPE")
        pb = info.get("priceToBook")
        debt_eq = info.get("debtToEquity")
        cash = info.get("totalCash")
        free_cf = info.get("freeCashflow")
        gross_margins = info.get("grossMargins")
        inst_pct = info.get("heldPercentInstitutions", 0) or 0
        insider_pct = info.get("heldPercentInsiders", 0) or 0
        short_pct = info.get("shortPercentOfFloat", 0) or 0
        week52_high = info.get("fiftyTwoWeekHigh")
        week52_low = info.get("fiftyTwoWeekLow")
        current_price = info.get("currentPrice") or info.get("regularMarketPrice")

        # Size classification
        if market_cap < 50_000_000: size = "Nano"
        elif market_cap < 300_000_000: size = "Micro"
        elif market_cap < 2_000_000_000: size = "Small"
        elif market_cap < 10_000_000_000: size = "Mid"
        else: size = "Large"

        # % off 52w high (how beaten down?)
        pct_off_high = round((current_price - week52_high) / week52_high * 100, 1) if week52_high and current_price else None
        # % above 52w low
        pct_above_low = round((current_price - week52_low) / week52_low * 100, 1) if week52_low and current_price else None

        # Hidden gem score
        gem_score = 0
        gem_reasons = []

        if revenue_growth and revenue_growth > 0.15:
            gem_score += 3; gem_reasons.append(f"Revenue +{round(revenue_growth*100)}% YoY")
        elif revenue_growth and revenue_growth > 0.05:
            gem_score += 1; gem_reasons.append(f"Revenue +{round(revenue_growth*100)}% YoY")

        if pct_off_high and pct_off_high < -30:
            gem_score += 2; gem_reasons.append(f"{pct_off_high}% off 52w high — beaten down")

        if pe and pe < 15 and pe > 0:
            gem_score += 2; gem_reasons.append(f"Low P/E {round(pe,1)}")
        elif forward_pe and forward_pe < 12 and forward_pe > 0:
            gem_score += 2; gem_reasons.append(f"Low forward P/E {round(forward_pe,1)}")

        if pb and pb < 2 and pb > 0:
            gem_score += 1; gem_reasons.append(f"Low P/B {round(pb,2)}")

        if inst_pct > 0.3:
            gem_score += 1; gem_reasons.append(f"Institutions hold {round(inst_pct*100)}%")

        if insider_pct > 0.10:
            gem_score += 2; gem_reasons.append(f"Insiders hold {round(insider_pct*100)}% — skin in game")

        if short_pct > 0.15:
            gem_score += 1; gem_reasons.append(f"High short {round(short_pct*100)}% — squeeze potential")

        if free_cf and free_cf > 0:
            gem_score += 1; gem_reasons.append("Positive free cash flow")

        if size in ["Nano","Micro","Small"]:
            gem_score += 1; gem_reasons.append(f"{size} cap — room to run")

        result = {
            "symbol": symbol,
            "name": info.get("longName",""),
            "sector": info.get("sector",""),
            "industry": info.get("industry",""),
            "marketCap": market_cap,
            "size": size,
            "revenueGrowth": revenue_growth,
            "earningsGrowth": earnings_growth,
            "pe": pe,
            "forwardPe": forward_pe,
            "pb": pb,
            "debtEq": debt_eq,
            "grossMargins": gross_margins,
            "instPct": inst_pct,
            "insiderPct": insider_pct,
            "shortPct": short_pct,
            "pctOffHigh": pct_off_high,
            "pctAboveLow": pct_above_low,
            "week52High": week52_high,
            "week52Low": week52_low,
            "gemScore": gem_score,
            "gemReasons": gem_reasons,
        }
    except Exception as e:
        result["error"] = str(e)

    # 13F data from SEC EDGAR — free, no key needed
    try:
        headers = {"User-Agent": "ApexScanner askar@example.com", "Accept": "application/json"}
        # Search for company filings
        search = req.get(
            f"https://efts.sec.gov/LATEST/search-index?q=%22{us_sym}%22&dateRange=custom&startdt=2025-10-01&forms=13F-HR",
            headers=headers, timeout=8
        )
        if search.status_code == 200:
            data = search.json()
            hits = data.get("hits", {}).get("hits", [])[:3]
            result["sec13f"] = [{
                "filer": h.get("_source", {}).get("display_names", [""])[0] if h.get("_source",{}).get("display_names") else "",
                "date": h.get("_source", {}).get("period_of_report",""),
                "url": f"https://www.sec.gov/Archives/edgar/full-index/{h.get('_source',{}).get('period_of_report','')[:4]}"
            } for h in hits]
        else:
            result["sec13f"] = []
    except:
        result["sec13f"] = []

    return jsonify(result)

@app.route("/batch-scout")
def batch_scout():
    """Quick fundamental screen for a list of symbols"""
    symbols_raw = request.args.get("symbols","")
    symbols = [s.strip().upper() for s in symbols_raw.split(",") if s.strip()][:40]
    results = []
    for symbol in symbols:
        try:
            tk = yf.Ticker(symbol.replace("/","-").replace(".L",".L"))
            info = tk.info
            mc = info.get("marketCap",0) or 0
            rg = info.get("revenueGrowth")
            pe = info.get("trailingPE")
            fpe = info.get("forwardPE")
            pb = info.get("priceToBook")
            inst = info.get("heldPercentInstitutions",0) or 0
            ins = info.get("heldPercentInsiders",0) or 0
            short = info.get("shortPercentOfFloat",0) or 0
            w52h = info.get("fiftyTwoWeekHigh")
            price = info.get("currentPrice") or info.get("regularMarketPrice")
            pct_off = round((price-w52h)/w52h*100,1) if w52h and price else None

            if mc < 50e6: size="Nano"
            elif mc < 300e6: size="Micro"
            elif mc < 2e9: size="Small"
            elif mc < 10e9: size="Mid"
            else: size="Large"

            score = 0
            reasons = []
            if rg and rg>0.15: score+=3; reasons.append(f"Rev +{round(rg*100)}%")
            if pct_off and pct_off<-30: score+=2; reasons.append(f"{pct_off}% off high")
            if pe and 0<pe<15: score+=2; reasons.append(f"P/E {round(pe,1)}")
            elif fpe and 0<fpe<12: score+=2; reasons.append(f"Fwd P/E {round(fpe,1)}")
            if pb and 0<pb<2: score+=1; reasons.append(f"P/B {round(pb,2)}")
            if ins>0.10: score+=2; reasons.append(f"Insider {round(ins*100)}%")
            if short>0.15: score+=1; reasons.append(f"Short {round(short*100)}%")
            if size in ["Nano","Micro","Small"]: score+=1; reasons.append(size)

            results.append({
                "symbol":symbol,"name":info.get("shortName",""),
                "marketCap":mc,"size":size,"sector":info.get("sector",""),
                "revenueGrowth":rg,"pe":pe,"forwardPe":fpe,"pb":pb,
                "instPct":inst,"insiderPct":ins,"shortPct":short,
                "pctOffHigh":pct_off,"gemScore":score,"gemReasons":reasons,
                "price":price
            })
        except:
            pass
    results.sort(key=lambda x: x.get("gemScore",0), reverse=True)
    return jsonify(results)

# ── TRADING 212 PAPER TRADING INTEGRATION ─────────────────────────────────────
import base64

def t212_headers(api_key, api_secret):
    """Build T212 auth headers"""
    creds = base64.b64encode(f"{api_key}:{api_secret}".encode()).decode()
    return {
        "Authorization": f"Basic {creds}",
        "Content-Type": "application/json"
    }

T212_PAPER_BASE = "https://demo.trading212.com/api/v0"
T212_LIVE_BASE  = "https://live.trading212.com/api/v0"

@app.route("/t212/test", methods=["POST"])
def t212_test():
    """Test T212 API connection — tries live first, falls back to paper"""
    data = request.get_json()
    key = data.get("key","")
    secret = data.get("secret","")
    mode = data.get("mode","live")  # default to live (read-only)
    base = T212_LIVE_BASE if mode == "live" else T212_PAPER_BASE
    try:
        r = req.get(f"{base}/equity/account/cash",
                    headers=t212_headers(key, secret), timeout=8)
        if r.status_code == 200:
            cash = r.json()
            return jsonify({"ok": True, "cash": cash, "mode": mode})
        return jsonify({"ok": False, "error": f"HTTP {r.status_code}: {r.text[:100]}"}), 400
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/t212/portfolio", methods=["POST"])
def t212_portfolio():
    """Get open positions with auto-resolved tickers — read only"""
    data = request.get_json()
    key = data.get("key","")
    secret = data.get("secret","")
    mode = data.get("mode","live")
    base = T212_LIVE_BASE if mode == "live" else T212_PAPER_BASE
    try:
        # Get positions + cash in parallel
        pos_r = req.get(f"{base}/equity/portfolio",
                        headers=t212_headers(key, secret), timeout=8)
        cash_r = req.get(f"{base}/equity/account/cash",
                         headers=t212_headers(key, secret), timeout=8)
        positions = pos_r.json() if pos_r.status_code == 200 else []
        cash = cash_r.json() if cash_r.status_code == 200 else {}

        # Get instruments to resolve ticker names
        inst_r = req.get(f"{base}/equity/metadata/instruments",
                         headers=t212_headers(key, secret), timeout=10)
        instruments = {}
        if inst_r.status_code == 200:
            inst_list = inst_r.json()
            if isinstance(inst_list, list):
                for inst in inst_list:
                    t = inst.get("ticker","")
                    instruments[t] = {
                        "name": inst.get("name",""),
                        "shortName": inst.get("shortName",""),
                        "isin": inst.get("isin",""),
                        "currencyCode": inst.get("currencyCode",""),
                        "type": inst.get("type",""),
                    }

        # Enrich positions with instrument names
        enriched = []
        for p in (positions if isinstance(positions, list) else []):
            ticker = p.get("ticker","")
            inst_info = instruments.get(ticker, {})
            p["fullName"] = inst_info.get("name","")
            p["shortName"] = inst_info.get("shortName","")
            p["currencyCode"] = inst_info.get("currencyCode","GBP")
            enriched.append(p)

        return jsonify({"positions": enriched, "cash": cash, "mode": mode})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/t212/buy", methods=["POST"])
def t212_buy():
    """Place a market buy order (paper only for safety)"""
    data = request.get_json()
    key = data.get("key","")
    secret = data.get("secret","")
    mode = data.get("mode","paper")
    ticker = data.get("ticker","")
    quantity = data.get("quantity", 0)
    # SAFETY: Only allow paper trading from Apex
    if mode != "paper":
        return jsonify({"ok": False, "error": "Live trading not enabled in Apex — use paper mode only"}), 403
    base = T212_PAPER_BASE
    try:
        order = {
            "ticker": ticker,
            "quantity": float(quantity),
            "timeValidity": "DAY"
        }
        r = req.post(f"{base}/equity/orders/market",
                     headers=t212_headers(key, secret),
                     json=order, timeout=8)
        if r.status_code in [200, 201]:
            return jsonify({"ok": True, "order": r.json()})
        return jsonify({"ok": False, "error": f"HTTP {r.status_code}: {r.text[:200]}"}), 400
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/t212/instruments", methods=["POST"])
def t212_instruments():
    """Search available instruments"""
    data = request.get_json()
    key = data.get("key","")
    secret = data.get("secret","")
    query = data.get("query","").upper()
    mode = data.get("mode","live")
    base = T212_LIVE_BASE if mode == "live" else T212_PAPER_BASE
    try:
        r = req.get(f"{base}/equity/metadata/instruments",
                    headers=t212_headers(key, secret), timeout=10)
        if r.status_code == 200:
            instruments = r.json()
            # Filter by query
            if query:
                matches = [i for i in instruments
                          if query in i.get("ticker","").upper()
                          or query in i.get("name","").upper()][:10]
                return jsonify(matches)
            return jsonify(instruments[:50])
        return jsonify([])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ── COMPANY INFO (for company cards) ──────────────────────────────────────────
@app.route("/company-info")
def company_info():
    """Get company description + macro sensitivity"""
    symbol = request.args.get("symbol","").upper()
    us_sym = symbol.replace(".L","").replace(".DE","").replace(".PA","").replace(".AS","").replace(".MI","")
    result = {}
    try:
        tk = yf.Ticker(symbol.replace("/","-"))
        info = tk.info
        result["name"] = info.get("longName") or info.get("shortName","")
        result["description"] = info.get("longBusinessSummary","")[:500] if info.get("longBusinessSummary") else ""
        result["sector"] = info.get("sector","")
        result["industry"] = info.get("industry","")
        result["country"] = info.get("country","")
        result["employees"] = info.get("fullTimeEmployees")
        result["website"] = info.get("website","")
        result["marketCap"] = info.get("marketCap")
        result["beta"] = info.get("beta")
        result["revenueGrowth"] = info.get("revenueGrowth")
        result["earningsGrowth"] = info.get("earningsGrowth")
        result["grossMargins"] = info.get("grossMargins")
        result["debtToEquity"] = info.get("debtToEquity")
        result["currentRatio"] = info.get("currentRatio")
        result["freeCashflow"] = info.get("freeCashflow")
        # Macro sensitivity based on sector + beta
        beta = info.get("beta") or 1.0
        sector = info.get("sector","")
        rate_sensitive = sector in ["Technology","Consumer Cyclical","Real Estate"]
        inflation_hedge = sector in ["Energy","Basic Materials","Utilities"]
        spy_corr = "high" if beta > 1.3 else "moderate" if beta > 0.8 else "low"
        result["macroSensitivity"] = {
            "betaVsSpy": round(beta, 2),
            "spyCorrelation": spy_corr,
            "rateCutBeneficiary": rate_sensitive,
            "inflationHedge": inflation_hedge,
            "cpiSensitive": sector in ["Consumer Cyclical","Consumer Defensive"],
            "rateSensitive": rate_sensitive,
            "summary": f"{'Benefits from rate cuts' if rate_sensitive else 'Inflation hedge' if inflation_hedge else 'Moderate macro sensitivity'} · {'Moves {:.1f}x with SPY'.format(beta) if beta else 'SPY correlated'}"
        }
    except Exception as e:
        result["error"] = str(e)

    # Finnhub for recent news
    try:
        to_d = datetime.now().strftime("%Y-%m-%d")
        from_d = (datetime.now()-timedelta(days=5)).strftime("%Y-%m-%d")
        nr = req.get(f"{FINNHUB}/company-news?symbol={us_sym}&from={from_d}&to={to_d}&token={FINNHUB_KEY}", timeout=6)
        news = nr.json()
        if isinstance(news, list):
            result["recentNews"] = [{"headline": n.get("headline","")[:100], "source": n.get("source",""), "url": n.get("url","")} for n in news[:3]]
    except:
        result["recentNews"] = []

    return jsonify(result)

# ── STATIC ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return app.send_static_file("apex_scanner.html")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print("\n"+"="*55)
    print("  APEX SCANNER v2.5.5")
    print(f"  Running on port {port}")
    print("  Users: set APEX_ADMIN_PASSWORD / APEX_VIEWER_PASSWORD in .env")
    print("  T212 Paper Trading: ENABLED")
    print("  Press Ctrl+C to stop")
    print("="*55+"\n")
    app.run(host="0.0.0.0", port=port, debug=False)

