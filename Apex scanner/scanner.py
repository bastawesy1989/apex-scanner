from flask import Flask, render_template_string, jsonify
from datetime import datetime

app = Flask(__name__)

# Mock data for UI testing
MOCK_STOCKS = [
    {
        "ticker": "BGMS", "market": "US", "style": "turnaround",
        "score": 13, "max_score": 15, "grade": "A+",
        "circles": {
            "insider_buying": 3, "revenue_growth": 3, "short_interest": 2,
            "earnings_beat": 2, "sector_momentum": 1, "news_sentiment": 1,
            "volume_surge": 1, "analyst_activity": 0
        },
        "price": 2.45, "change_pct": -67.3, "week52_high": 7.50,
        "macro_warning": "CPI in 3 days — rate sensitive",
        "sector": "Healthcare", "market_cap": "120M"
    },
    {
        "ticker": "HYMC", "market": "US", "style": "squeeze",
        "score": 11, "max_score": 15, "grade": "A",
        "circles": {
            "insider_buying": 1, "revenue_growth": 2, "short_interest": 3,
            "earnings_beat": 1, "sector_momentum": 2, "news_sentiment": 1,
            "volume_surge": 1, "analyst_activity": 0
        },
        "price": 1.82, "change_pct": -71.2, "week52_high": 6.30,
        "macro_warning": None,
        "sector": "Mining", "market_cap": "85M"
    },
    {
        "ticker": "SOUN", "market": "US", "style": "momentum",
        "score": 10, "max_score": 15, "grade": "A",
        "circles": {
            "insider_buying": 2, "revenue_growth": 3, "short_interest": 1,
            "earnings_beat": 2, "sector_momentum": 2, "news_sentiment": 0,
            "volume_surge": 0, "analyst_activity": 0
        },
        "price": 8.45, "change_pct": -52.1, "week52_high": 17.60,
        "macro_warning": None,
        "sector": "Technology", "market_cap": "2.1B"
    },
    {
        "ticker": "SGLN", "market": "UK", "style": "macro",
        "score": 9, "max_score": 15, "grade": "B+",
        "circles": {
            "insider_buying": 0, "revenue_growth": 0, "short_interest": 1,
            "earnings_beat": 0, "sector_momentum": 3, "news_sentiment": 2,
            "volume_surge": 2, "analyst_activity": 1
        },
        "price": 6523, "change_pct": -14.2, "week52_high": 7612,
        "macro_warning": "FOMC in 5 days — gold sensitive to rates",
        "sector": "Commodities", "market_cap": "N/A"
    },
    {
        "ticker": "ONDS", "market": "US", "style": "turnaround",
        "score": 8, "max_score": 15, "grade": "B+",
        "circles": {
            "insider_buying": 2, "revenue_growth": 2, "short_interest": 1,
            "earnings_beat": 1, "sector_momentum": 1, "news_sentiment": 1,
            "volume_surge": 0, "analyst_activity": 0
        },
        "price": 1.23, "change_pct": -78.4, "week52_high": 5.67,
        "macro_warning": None,
        "sector": "Technology", "market_cap": "95M"
    },
    {
        "ticker": "POET", "market": "US", "style": "momentum",
        "score": 7, "max_score": 15, "grade": "B+",
        "circles": {
            "insider_buying": 1, "revenue_growth": 2, "short_interest": 1,
            "earnings_beat": 1, "sector_momentum": 2, "news_sentiment": 0,
            "volume_surge": 0, "analyst_activity": 0
        },
        "price": 3.21, "change_pct": -58.9, "week52_high": 7.82,
        "macro_warning": None,
        "sector": "Technology", "market_cap": "340M"
    },
    {
        "ticker": "CRML", "market": "US", "style": "squeeze",
        "score": 6, "max_score": 15, "grade": "B",
        "circles": {
            "insider_buying": 0, "revenue_growth": 1, "short_interest": 3,
            "earnings_beat": 0, "sector_momentum": 1, "news_sentiment": 1,
            "volume_surge": 0, "analyst_activity": 0
        },
        "price": 4.67, "change_pct": -43.2, "week52_high": 8.21,
        "macro_warning": None,
        "sector": "Healthcare", "market_cap": "210M"
    },
    {
        "ticker": "UUUU", "market": "US", "style": "macro",
        "score": 5, "max_score": 15, "grade": "B",
        "circles": {
            "insider_buying": 1, "revenue_growth": 1, "short_interest": 1,
            "earnings_beat": 0, "sector_momentum": 2, "news_sentiment": 0,
            "volume_surge": 0, "analyst_activity": 0
        },
        "price": 5.43, "change_pct": -41.8, "week52_high": 9.34,
        "macro_warning": "Rate sensitive — uranium/energy sector",
        "sector": "Energy", "market_cap": "580M"
    },
    {
        "ticker": "RMAP", "market": "US", "style": "turnaround",
        "score": 3, "max_score": 15, "grade": "C",
        "circles": {
            "insider_buying": 0, "revenue_growth": 1, "short_interest": 1,
            "earnings_beat": 0, "sector_momentum": 0, "news_sentiment": 1,
            "volume_surge": 0, "analyst_activity": 0
        },
        "price": 0.87, "change_pct": -82.1, "week52_high": 4.85,
        "macro_warning": None,
        "sector": "Technology", "market_cap": "45M"
    }
]

CRITERIA_LABELS = {
    "insider_buying": "Insider Buying",
    "revenue_growth": "Revenue Growth",
    "short_interest": "Short Interest",
    "earnings_beat": "Earnings Beat",
    "sector_momentum": "Sector Momentum",
    "news_sentiment": "News Sentiment",
    "volume_surge": "Volume Surge",
    "analyst_activity": "Analyst Activity"
}

HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Apex v4 — Scanner</title>
<link href="https://fonts.googleapis.com/css2?family=Nunito:wght@300;400;500;600;700;800&family=Space+Mono:wght@400;700&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
:root{--blue:#185fa5;--green:#2d7d46;--amber:#ba7517;--red:#a32d2d;--purple:#6b21a8;--bg:#f5f4f0;--card:#fff;--border:#e0ddd4;--text:#1a1a1a;--muted:#888780;--subtle:#f8f7f4}
body{font-family:"Nunito",sans-serif;background:var(--bg);color:var(--text);min-height:100vh;padding:1.5rem;font-size:14px;line-height:1.6}
.wrap{max-width:1400px;margin:0 auto}

/* MACRO BAR */
.macro-bar{background:var(--card);border:0.5px solid var(--border);border-radius:10px;padding:0.75rem 1.25rem;margin-bottom:1rem;display:flex;gap:1rem;flex-wrap:wrap;align-items:center}
.macro-title{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:0.08em;margin-right:4px}
.macro-ev{display:flex;align-items:center;gap:5px;font-size:11px;padding:3px 8px;border-radius:4px;border:0.5px solid transparent;cursor:pointer}
.macro-ev.today{background:#fcebeb;border-color:#f09595;color:var(--red);font-weight:700}
.macro-ev.soon{background:#faeeda;border-color:#ef9f27;color:#854f0b}
.macro-ev.upcoming{background:var(--subtle);color:var(--muted)}

/* TOPBAR */
.topbar{display:flex;align-items:flex-start;justify-content:space-between;margin-bottom:1rem;flex-wrap:wrap;gap:1rem}
.logo{font-size:22px;font-weight:800;letter-spacing:0.05em}
.logo span{color:var(--blue)}
.logo-sub{font-size:11px;color:var(--muted);margin-top:3px}
.topbar-right{display:flex;gap:8px;align-items:center}
.rescan-btn{background:var(--blue);color:#fff;border:none;border-radius:6px;padding:8px 16px;font-size:12px;cursor:pointer;font-family:"Nunito",sans-serif;font-weight:700}

/* MAIN TABS */
.main-tabs{display:flex;gap:2px;background:var(--subtle);border-radius:8px;padding:3px;margin-bottom:1rem}
.main-tab{flex:1;padding:8px 4px;font-family:"Nunito",sans-serif;font-size:11px;font-weight:700;cursor:pointer;border-radius:5px;border:none;background:transparent;color:var(--muted);text-align:center;transition:all 0.15s}
.main-tab.active{background:var(--card);color:var(--text);border:0.5px solid var(--border);box-shadow:0 1px 4px rgba(0,0,0,0.08)}

/* MARKET TABS */
.market-tabs{display:flex;gap:6px;margin-bottom:1rem}
.market-tab{font-family:"Nunito",sans-serif;font-size:12px;font-weight:700;padding:7px 16px;border-radius:6px;border:0.5px solid var(--border);background:var(--card);color:var(--muted);cursor:pointer;transition:all 0.15s}
.market-tab.active{background:var(--blue);color:#fff;border-color:var(--blue)}

/* STYLE TABS */
.style-tabs{display:flex;gap:6px;margin-bottom:1.25rem;flex-wrap:wrap}
.style-tab{font-family:"Nunito",sans-serif;font-size:11px;font-weight:700;padding:6px 14px;border-radius:20px;border:0.5px solid var(--border);background:var(--card);color:var(--muted);cursor:pointer;transition:all 0.15s}
.style-tab.active{background:var(--text);color:#fff;border-color:var(--text)}
.style-tab.squeeze.active{background:#7c3aed;border-color:#7c3aed}
.style-tab.momentum.active{background:var(--blue);border-color:var(--blue)}
.style-tab.turnaround.active{background:var(--green);border-color:var(--green)}
.style-tab.macro.active{background:var(--amber);border-color:var(--amber)}

/* STATS ROW */
.stats-row{display:flex;gap:8px;margin-bottom:1.25rem;flex-wrap:wrap}
.stat-pill{background:var(--card);border:0.5px solid var(--border);border-radius:8px;padding:8px 14px;display:flex;align-items:center;gap:8px}
.stat-pill-val{font-size:18px;font-weight:800}
.stat-pill-label{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:0.06em}

/* SECTION */
.section{margin-bottom:1rem;border:0.5px solid var(--border);border-radius:12px;overflow:hidden;background:var(--card)}
.section-header{display:flex;align-items:center;justify-content:space-between;padding:10px 16px;cursor:pointer;user-select:none;transition:background 0.15s}
.section-header:hover{background:var(--subtle)}
.section-header-left{display:flex;align-items:center;gap:10px}
.section-grade{font-size:16px;font-weight:800;font-family:monospace}
.section-title{font-size:12px;font-weight:700;color:var(--muted);text-transform:uppercase;letter-spacing:0.08em}
.section-count{font-size:11px;color:var(--muted);background:var(--subtle);padding:2px 8px;border-radius:10px}
.section-arrow{font-size:12px;color:var(--muted);transition:transform 0.2s}
.section-arrow.open{transform:rotate(90deg)}
.section-body{display:none;padding:12px;border-top:0.5px solid var(--border)}
.section-body.open{display:block}
.cards-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:10px}

/* CARD */
.card{background:var(--card);border:0.5px solid var(--border);border-radius:12px;padding:1rem;position:relative;overflow:hidden;transition:box-shadow 0.15s,transform 0.1s;cursor:pointer}
.card:hover{box-shadow:0 6px 24px rgba(0,0,0,0.1);transform:translateY(-1px)}
.card-accent{position:absolute;top:0;left:0;width:4px;height:100%}

.card-top{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px;padding-left:8px}
.card-sym{font-size:16px;font-weight:800;font-family:"Space Mono",monospace}
.card-meta{font-size:10px;color:var(--muted);margin-top:2px}
.card-right{text-align:right}
.card-grade{font-size:24px;font-weight:800;font-family:monospace}
.card-change{font-size:10px;margin-top:2px;font-weight:700}

/* CIRCLES */
.scorecard{padding-left:8px;margin-bottom:12px}
.score-row{display:flex;align-items:center;justify-content:space-between;padding:3px 0;border-bottom:0.5px solid #f5f4f0}
.score-row:last-child{border-bottom:none}
.score-label{font-size:11px;color:var(--muted)}
.score-circles{display:flex;gap:4px}
.circle{width:10px;height:10px;border-radius:50%;border:1.5px solid #d0cdc4}
.circle.filled{background:#2d7d46;border-color:#2d7d46}
.circle.filled.amber{background:#ba7517;border-color:#ba7517}
.circle.filled.red{background:#a32d2d;border-color:#a32d2d}

/* PROGRESS BAR */
.score-bar{padding-left:8px;margin-bottom:10px}
.score-bar-label{display:flex;justify-content:space-between;font-size:10px;color:var(--muted);margin-bottom:4px}
.bar-outer{height:4px;background:#e0ddd4;border-radius:2px;overflow:hidden}
.bar-inner{height:100%;border-radius:2px;transition:width 0.5s ease}

/* MACRO WARNING */
.macro-warning{background:#faeeda;border:0.5px solid #ef9f27;border-radius:6px;padding:5px 8px;font-size:10px;color:#854f0b;margin:0 8px 10px 8px}

/* ACTION BUTTONS */
.card-actions{display:flex;gap:6px;padding-left:8px;flex-wrap:wrap}
.btn{font-family:"Nunito",sans-serif;font-size:11px;font-weight:700;padding:5px 10px;border-radius:6px;border:0.5px solid var(--border);cursor:pointer;transition:all 0.15s}
.btn-analyse{background:var(--blue);color:#fff;border-color:var(--blue)}
.btn-analyse:hover{opacity:0.9}
.btn-watch{background:var(--subtle);color:var(--text)}
.btn-watch:hover{border-color:var(--blue);color:var(--blue)}
.btn-alert{background:var(--subtle);color:var(--text)}
.btn-alert:hover{border-color:var(--amber);color:var(--amber)}

/* LOADING */
.loading-overlay{display:none;position:absolute;top:0;left:0;right:0;bottom:0;background:rgba(255,255,255,0.95);border-radius:12px;align-items:center;justify-content:center;flex-direction:column;gap:8px;z-index:10}
.loading-overlay.show{display:flex}
.loading-text{font-size:12px;color:var(--muted);font-weight:600}
.loading-spinner{width:24px;height:24px;border:2px solid var(--border);border-top-color:var(--blue);border-radius:50%;animation:spin 0.8s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}

/* MODAL */
.modal-overlay{display:none;position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.5);z-index:100;align-items:center;justify-content:center}
.modal-overlay.open{display:flex}
.modal{background:var(--card);border-radius:16px;width:100%;max-width:680px;max-height:92vh;overflow-y:auto;box-shadow:0 24px 60px rgba(0,0,0,0.25)}
.modal-header{display:flex;align-items:flex-start;justify-content:space-between;padding:1.25rem 1.5rem 0.85rem;border-bottom:0.5px solid var(--border);position:sticky;top:0;background:var(--card);z-index:10;border-radius:16px 16px 0 0}
.modal-close{background:var(--subtle);border:none;border-radius:50%;width:28px;height:28px;cursor:pointer;font-size:14px}
.modal-body{padding:1.25rem 1.5rem}
.modal-section{margin-bottom:1.25rem}
.modal-section-title{font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:0.1em;color:var(--muted);margin-bottom:8px}
.modal-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.modal-item{background:var(--subtle);border-radius:8px;padding:10px}
.modal-item-label{font-size:9px;color:var(--muted);text-transform:uppercase;letter-spacing:0.06em;margin-bottom:3px}
.modal-item-val{font-size:14px;font-weight:700}
.analysis-text{font-size:13px;line-height:1.6;color:#333}
.no-results{text-align:center;color:var(--muted);padding:40px;font-size:14px}
</style>
</head>
<body>
<div class="wrap">

  <!-- MACRO BAR -->
  <div class="macro-bar">
    <span class="macro-title">Macro</span>
    <div class="macro-ev today">🔴 CPI TODAY · 13:30 ET</div>
    <div class="macro-ev soon">🟡 FOMC · 5 days</div>
    <div class="macro-ev soon">🟡 PCE · 8 days</div>
    <div class="macro-ev upcoming">⚪ NFP · 12 days</div>
    <div style="margin-left:auto;display:flex;gap:12px;font-size:11px">
      <span>VIX <b style="color:#2d7d46">18.2</b></span>
      <span>Fear/Greed <b style="color:#ba7517">72 Greed</b></span>
    </div>
  </div>

  <!-- TOPBAR -->
  <div class="topbar">
    <div>
      <div class="logo">APEX <span>v4</span></div>
      <div class="logo-sub">AI Trading Terminal · Last scan: today 06:00</div>
    </div>
    <div class="topbar-right">
      <button class="rescan-btn" onclick="rescan()">🔄 Rescan Now</button>
    </div>
  </div>

  <!-- MAIN TABS -->
  <div class="main-tabs">
    <button class="main-tab" onclick="switchMain('morning')">🌅 Morning Report</button>
    <button class="main-tab active" onclick="switchMain('scanner')">🔍 Scanner</button>
    <button class="main-tab" onclick="switchMain('macro')">📅 Macro Calendar</button>
    <button class="main-tab" onclick="switchMain('watchlist')">👁️ Watchlist</button>
    <button class="main-tab" onclick="switchMain('alerts')">🔔 Alerts</button>
  </div>

  <!-- SCANNER CONTENT -->
  <div id="scanner-content">
    <!-- MARKET TABS -->
    <div class="market-tabs">
      <button class="market-tab active" onclick="setMarket('all',this)">🌍 All</button>
      <button class="market-tab" onclick="setMarket('US',this)">🇺🇸 US</button>
      <button class="market-tab" onclick="setMarket('UK',this)">🇬🇧 UK</button>
      <button class="market-tab" onclick="setMarket('EU',this)">🇪🇺 EU</button>
    </div>

    <!-- STYLE TABS -->
    <div class="style-tabs">
      <button class="style-tab active" onclick="setStyle('all',this)">⭐ All Styles</button>
      <button class="style-tab squeeze" onclick="setStyle('squeeze',this)">🚀 Squeeze</button>
      <button class="style-tab momentum" onclick="setStyle('momentum',this)">📈 Momentum</button>
      <button class="style-tab turnaround" onclick="setStyle('turnaround',this)">🔄 Turnaround</button>
      <button class="style-tab macro" onclick="setStyle('macro',this)">🌍 Macro</button>
    </div>

    <!-- STATS ROW -->
    <div class="stats-row" id="stats-row"></div>

    <!-- GRADE SECTIONS -->
    <div id="sections"></div>
  </div>

</div>

<!-- MODAL -->
<div class="modal-overlay" id="modal-overlay" onclick="closeModal(event)">
  <div class="modal">
    <div class="modal-header">
      <div>
        <div style="font-size:18px;font-weight:800;font-family:'Space Mono',monospace" id="modal-ticker"></div>
        <div style="font-size:12px;color:var(--muted);margin-top:2px" id="modal-subtitle"></div>
      </div>
      <button class="modal-close" onclick="closeModal()">✕</button>
    </div>
    <div class="modal-body" id="modal-body"></div>
  </div>
</div>

<script>
let allStocks = [];
let activeMarket = 'all';
let activeStyle = 'all';
let analysedStocks = {};

async function loadStocks() {
  const res = await fetch('/api/stocks');
  const data = await res.json();
  allStocks = data.stocks;
  render();
}

function setMarket(market, btn) {
  activeMarket = market;
  document.querySelectorAll('.market-tab').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  render();
}

function setStyle(style, btn) {
  activeStyle = style;
  document.querySelectorAll('.style-tab').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  render();
}

function switchMain(tab) {
  document.querySelectorAll('.main-tab').forEach(b => b.classList.remove('active'));
  event.target.classList.add('active');
}

function getFiltered() {
  return allStocks.filter(s => {
    if(activeMarket !== 'all' && s.market !== activeMarket) return false;
    if(activeStyle !== 'all' && s.style !== activeStyle) return false;
    return true;
  });
}

function render() {
  const stocks = getFiltered();
  const grades = ['A+', 'A', 'B+', 'B', 'C'];
  const gradeColors = {'A+':'#185fa5','A':'#2d7d46','B+':'#7c3aed','B':'#ba7517','C':'#a32d2d'};
  const gradeAccents = {'A+':'#185fa5','A':'#2d7d46','B+':'#7c3aed','B':'#ba7517','C':'#a32d2d'};

  // Stats
  const counts = {};
  grades.forEach(g => counts[g] = stocks.filter(s => s.grade === g).length);
  document.getElementById('stats-row').innerHTML = grades.map(g => `
    <div class="stat-pill">
      <div class="stat-pill-val" style="color:${gradeColors[g]}">${counts[g]}</div>
      <div class="stat-pill-label">${g} grade</div>
    </div>
  `).join('') + `
    <div class="stat-pill">
      <div class="stat-pill-val">${stocks.length}</div>
      <div class="stat-pill-label">Total found</div>
    </div>
  `;

  // Sections
  document.getElementById('sections').innerHTML = grades.map((grade, idx) => {
    const gradeStocks = stocks.filter(s => s.grade === grade);
    if(!gradeStocks.length) return '';
    const isOpen = idx < 2; // A+ and A open by default
    return `
      <div class="section">
        <div class="section-header" onclick="toggleSection(this)">
          <div class="section-header-left">
            <span class="section-grade" style="color:${gradeColors[grade]}">${grade}</span>
            <span class="section-title">Setups</span>
            <span class="section-count">${gradeStocks.length} stocks</span>
          </div>
          <span class="section-arrow ${isOpen?'open':''}">▶</span>
        </div>
        <div class="section-body ${isOpen?'open':''}">
          <div class="cards-grid">
            ${gradeStocks.map(s => renderCard(s, gradeAccents[grade])).join('')}
          </div>
        </div>
      </div>
    `;
  }).join('');
}

function toggleSection(header) {
  const body = header.nextElementSibling;
  const arrow = header.querySelector('.section-arrow');
  body.classList.toggle('open');
  arrow.classList.toggle('open');
}

function renderCircles(val) {
  return [1,2,3].map(i => `<div class="circle ${i<=val?'filled':''}"></div>`).join('');
}

function renderCard(s, accentColor) {
  const pct = Math.round((s.score / s.max_score) * 100);
  const barColor = pct >= 80 ? '#185fa5' : pct >= 60 ? '#2d7d46' : pct >= 40 ? '#ba7517' : '#a32d2d';
  const styleEmoji = {squeeze:'🚀',momentum:'📈',turnaround:'🔄',macro:'🌍'}[s.style] || '⭐';
  const marketFlag = {US:'🇺🇸',UK:'🇬🇧',EU:'🇪🇺'}[s.market] || '';
  const changeColor = s.change_pct < 0 ? '#a32d2d' : '#2d7d46';

  const analysed = analysedStocks[s.ticker];

  return `
    <div class="card" id="card-${s.ticker}">
      <div class="card-accent" style="background:${accentColor}"></div>
      
      <div class="card-top">
        <div>
          <div class="card-sym">${s.ticker}</div>
          <div class="card-meta">${marketFlag} ${s.market} · ${styleEmoji} ${s.style} · ${s.sector}</div>
        </div>
        <div class="card-right">
          <div class="card-grade" style="color:${accentColor}">${s.grade}</div>
          <div class="card-change" style="color:${changeColor}">${s.change_pct}% from high</div>
        </div>
      </div>

      <div class="scorecard">
        ${Object.entries(s.circles).map(([key, val]) => `
          <div class="score-row">
            <span class="score-label">${criteriaLabel(key)}</span>
            <div class="score-circles">${renderCircles(val)}</div>
          </div>
        `).join('')}
      </div>

      <div class="score-bar">
        <div class="score-bar-label">
          <span>Score ${s.score}/${s.max_score}</span>
          <span>${pct}%</span>
        </div>
        <div class="bar-outer">
          <div class="bar-inner" style="width:${pct}%;background:${barColor}"></div>
        </div>
      </div>

      ${s.macro_warning ? `<div class="macro-warning">⚠️ ${s.macro_warning}</div>` : ''}

      ${analysed ? `
        <div style="background:#eaf3de;border-radius:8px;padding:8px;margin:0 0 10px 8px;font-size:11px;color:#2d7d46;font-weight:600">
          ✅ Analysed · Entry ${analysed.entry} · ${analysed.grade}
        </div>
      ` : ''}

      <div class="card-actions">
        <button class="btn btn-analyse" onclick="analyseStock('${s.ticker}',event)">
          📊 Analyse
        </button>
        <button class="btn btn-watch" onclick="addWatch('${s.ticker}',event)">➕ Watch</button>
        <button class="btn btn-alert" onclick="addAlert('${s.ticker}',event)">🔔 Alert</button>
      </div>

      <div class="loading-overlay" id="loading-${s.ticker}">
        <div class="loading-spinner"></div>
        <div class="loading-text" id="loading-text-${s.ticker}">Taking screenshots...</div>
      </div>
    </div>
  `;
}

function criteriaLabel(key) {
  const labels = {
    insider_buying:'Insider Buying', revenue_growth:'Revenue Growth',
    short_interest:'Short Interest', earnings_beat:'Earnings Beat',
    sector_momentum:'Sector Momentum', news_sentiment:'News Sentiment',
    volume_surge:'Volume Surge', analyst_activity:'Analyst Activity'
  };
  return labels[key] || key;
}

async function analyseStock(ticker, e) {
  e.stopPropagation();
  const loading = document.getElementById('loading-'+ticker);
  const loadingText = document.getElementById('loading-text-'+ticker);
  loading.classList.add('show');

  const steps = [
    '📸 Taking screenshots...',
    '💰 Fetching fundamentals...',
    '🧠 Claude is analysing...',
    '✅ Almost done...'
  ];

  let step = 0;
  const interval = setInterval(() => {
    if(step < steps.length) {
      loadingText.textContent = steps[step++];
    }
  }, 4000);

  try {
    const res = await fetch('/api/analyse', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ticker})
    });
    const data = await res.json();
    clearInterval(interval);
    loading.classList.remove('show');
    
    if(data.success) {
      analysedStocks[ticker] = data.result;
      openAnalysisModal(ticker, data.result);
      render();
    } else {
      alert('Analysis failed: ' + (data.error || 'Unknown error'));
    }
  } catch(err) {
    clearInterval(interval);
    loading.classList.remove('show');
    alert('Error: ' + err.message);
  }
}

function addWatch(ticker, e) {
  e.stopPropagation();
  alert('Added ' + ticker + ' to watchlist! (Coming soon)');
}

function addAlert(ticker, e) {
  e.stopPropagation();
  alert('Alert for ' + ticker + ' (Coming soon)');
}

function openAnalysisModal(ticker, data) {
  document.getElementById('modal-ticker').textContent = ticker;
  document.getElementById('modal-subtitle').textContent = 
    `${data.overall_grade} grade · ${data.bias} · ${data.fundamental_grade} fundamentals`;
  
  document.getElementById('modal-body').innerHTML = `
    <div class="modal-section">
      <div class="modal-section-title">📊 Summary</div>
      <div class="analysis-text">${data.summary || 'N/A'}</div>
    </div>
    <div class="modal-section">
      <div class="modal-section-title">💡 Why this setup</div>
      <div class="analysis-text">${data.why || 'N/A'}</div>
    </div>
    ${data.wait_for ? `
    <div class="modal-section">
      <div class="modal-section-title">⏳ Wait for</div>
      <div class="analysis-text">${data.wait_for}</div>
    </div>` : ''}
    <div class="modal-section">
      <div class="modal-section-title">📍 Trade Plan</div>
      <div class="modal-grid">
        <div class="modal-item">
          <div class="modal-item-label">Entry</div>
          <div class="modal-item-val" style="color:var(--blue)">${data.entry||'-'}</div>
          <div style="font-size:10px;color:var(--muted);margin-top:3px">${data.entry_reason||''}</div>
        </div>
        <div class="modal-item">
          <div class="modal-item-label">Stop Loss</div>
          <div class="modal-item-val" style="color:var(--red)">${data.sl||'-'}</div>
          <div style="font-size:10px;color:var(--muted);margin-top:3px">${data.sl_reason||''}</div>
        </div>
        <div class="modal-item">
          <div class="modal-item-label">TP1</div>
          <div class="modal-item-val" style="color:var(--green)">${data.tp1||'-'}</div>
        </div>
        <div class="modal-item">
          <div class="modal-item-label">TP2</div>
          <div class="modal-item-val" style="color:var(--green)">${data.tp2||'-'}</div>
        </div>
        <div class="modal-item">
          <div class="modal-item-label">R:R</div>
          <div class="modal-item-val" style="color:var(--amber)">${data.rr||'-'}</div>
        </div>
        <div class="modal-item">
          <div class="modal-item-label">AVWAP Confluence</div>
          <div class="modal-item-val">${data.avwap_confluence||'-'}</div>
        </div>
      </div>
    </div>
    <div class="modal-section">
      <div class="modal-section-title">🌍 Macro Sensitivity</div>
      <div class="analysis-text">${data.macro_sensitivity||'N/A'}</div>
    </div>
    <div class="modal-section">
      <div class="modal-section-title">📈 Technical</div>
      <div class="modal-grid">
        <div class="modal-item">
          <div class="modal-item-label">EMA Stack</div>
          <div class="modal-item-val">${data.ema_stack||'N/A'}</div>
        </div>
        <div class="modal-item">
          <div class="modal-item-label">Volume</div>
          <div class="modal-item-val">${data.volume_state||'N/A'}</div>
        </div>
        <div class="modal-item">
          <div class="modal-item-label">Elliott Wave</div>
          <div class="modal-item-val" style="font-size:11px">${data.elliott_wave||'N/A'}</div>
        </div>
        <div class="modal-item">
          <div class="modal-item-label">Patterns</div>
          <div class="modal-item-val" style="font-size:11px">${(data.patterns||[]).join(', ')||'N/A'}</div>
        </div>
      </div>
    </div>
    ${data.early_warning ? `
    <div class="modal-section">
      <div class="modal-section-title">⚡ Early Warning</div>
      <div style="background:#faeeda;border-radius:8px;padding:10px;font-size:13px;color:#854f0b">${data.early_warning}</div>
    </div>` : ''}
  `;
  
  document.getElementById('modal-overlay').classList.add('open');
}

function closeModal(e) {
  if(!e || e.target === document.getElementById('modal-overlay')) {
    document.getElementById('modal-overlay').classList.remove('open');
  }
}

function rescan() {
  alert('Rescanning... (will run full pipeline)');
}

loadStocks();
</script>
</body>
</html>'''

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/api/stocks')
def get_stocks():
    return jsonify({'stocks': MOCK_STOCKS, 'total': len(MOCK_STOCKS)})

@app.route('/api/analyse', methods=['POST'])
def analyse():
    from flask import request
    import subprocess
    import json
    import os
    
    ticker = request.json.get('ticker', '').upper()
    
    try:
        # Run the actual analysis pipeline
        result = subprocess.run(
            ['python3', 'run.py', ticker],
            capture_output=True, text=True, timeout=120
        )
        
        # Read the result
        result_path = f'results/{ticker}_analysis.json'
        if os.path.exists(result_path):
            with open(result_path) as f:
                data = json.load(f)
            return jsonify({'success': True, 'result': data})
        else:
            return jsonify({'success': False, 'error': 'Analysis file not found'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    app.run(debug=True, port=5051)
