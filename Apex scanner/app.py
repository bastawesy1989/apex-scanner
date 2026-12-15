from flask import Flask, render_template_string, jsonify
import os
import json
from datetime import datetime

app = Flask(__name__)
RESULTS_DIR = "results"

HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Apex v4 — Morning Report</title>
<link href="https://fonts.googleapis.com/css2?family=Nunito:wght@300;400;500;600;700;800&family=Space+Mono:wght@400;700&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
:root{--blue:#185fa5;--green:#2d7d46;--amber:#ba7517;--red:#a32d2d;--purple:#6b21a8;--bg:#f5f4f0;--card:#fff;--border:#e0ddd4;--text:#1a1a1a;--muted:#888780;--subtle:#f8f7f4}
body{font-family:"Nunito",sans-serif;background:var(--bg);color:var(--text);min-height:100vh;padding:1.5rem;font-size:14px;line-height:1.6}
.wrap{max-width:1400px;margin:0 auto}

/* TOPBAR */
.topbar{display:flex;align-items:flex-start;justify-content:space-between;margin-bottom:1rem;flex-wrap:wrap;gap:1rem}
.logo{font-size:22px;font-weight:800;letter-spacing:0.05em}
.logo span{color:var(--blue)}
.logo-sub{font-size:11px;color:var(--muted);margin-top:3px}
.run-btn{background:var(--blue);color:#fff;border:none;border-radius:6px;padding:8px 16px;font-size:12px;cursor:pointer;font-family:"Nunito",sans-serif;font-weight:700}
.run-btn:hover{opacity:0.9}

/* STATS */
.stats-grid{display:grid;grid-template-columns:repeat(6,1fr);gap:6px;margin-bottom:1rem}
.stat-card{border-radius:8px;padding:0.75rem;border:0.5px solid;text-align:center}
.stat-label{font-size:9px;text-transform:uppercase;letter-spacing:0.08em;margin-bottom:4px;color:var(--muted)}
.stat-val{font-size:20px;font-weight:700}

/* FILTERS */
.filter-bar{display:flex;gap:6px;flex-wrap:wrap;align-items:center;background:var(--card);border:0.5px solid var(--border);border-radius:10px;padding:8px 12px;margin-bottom:0.85rem}
.filter-btn{font-family:"Nunito",sans-serif;font-size:11px;font-weight:600;padding:5px 12px;border-radius:5px;border:0.5px solid var(--border);background:var(--subtle);color:var(--muted);cursor:pointer}
.filter-btn.active{background:var(--blue);color:#fff;border-color:var(--blue)}

/* CARDS */
.cards-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px;margin-bottom:1rem}
.card{background:var(--card);border:0.5px solid var(--border);border-radius:12px;padding:1rem;cursor:pointer;transition:box-shadow 0.15s,transform 0.1s;position:relative;overflow:hidden}
.card:hover{box-shadow:0 6px 24px rgba(0,0,0,0.1);transform:translateY(-1px)}
.card-accent{position:absolute;top:0;left:0;width:4px;height:100%}
.accent-aplus{background:var(--blue)}
.accent-a{background:var(--green)}
.accent-bplus{background:#7c3aed}
.accent-b{background:var(--amber)}
.accent-c{background:var(--red)}

.card-top{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:8px;padding-left:8px}
.card-sym{font-size:16px;font-weight:700;font-family:"Space Mono",monospace}
.card-grade{font-size:22px;font-weight:700;font-family:monospace;line-height:1}
.grade-badge{font-size:8px;font-weight:700;padding:2px 6px;border-radius:3px;text-align:center;margin-top:3px;letter-spacing:0.06em;text-transform:uppercase}
.badge-aplus{background:#e6f1fb;color:var(--blue)}
.badge-a{background:#eaf3de;color:var(--green)}
.badge-bplus{background:#ede9fe;color:#7c3aed}
.badge-b{background:#faeeda;color:var(--amber)}
.badge-c{background:#fce8e8;color:var(--red)}

.card-bias{display:flex;gap:4px;margin-bottom:8px;padding-left:8px}
.bias-pill{font-size:10px;font-weight:700;padding:2px 8px;border-radius:10px;letter-spacing:0.04em}
.bias-bull{background:#eaf3de;color:var(--green)}
.bias-bear{background:#fce8e8;color:var(--red)}
.bias-neut{background:var(--subtle);color:var(--muted)}

.card-summary{font-size:12px;color:#444;line-height:1.5;margin-bottom:10px;padding-left:8px}

.trade-levels{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;margin-bottom:8px;padding-left:8px}
.level-box{background:var(--subtle);border-radius:6px;padding:5px;text-align:center}
.level-label{font-size:9px;color:var(--muted);text-transform:uppercase;letter-spacing:0.05em}
.level-val{font-size:12px;font-weight:700;margin-top:1px}
.lv-entry{color:var(--blue)}
.lv-sl{color:var(--red)}
.lv-tp{color:var(--green)}
.lv-rr{color:var(--amber)}

.early-warning{background:#faeeda;border:0.5px solid #ef9f27;border-radius:6px;padding:6px 8px;font-size:11px;color:#854f0b;margin-bottom:8px;padding-left:8px;margin-left:8px}

.card-tags{display:flex;gap:4px;flex-wrap:wrap;padding-left:8px}
.tag{font-size:10px;padding:2px 7px;border-radius:4px;background:var(--subtle);color:var(--muted);border:0.5px solid var(--border)}

.card-footer{font-size:9px;color:var(--muted);display:flex;align-items:center;justify-content:space-between;padding-top:6px;margin-top:8px;border-top:0.5px solid #f0ede6;padding-left:8px}

/* MODAL */
.modal-overlay{display:none;position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.5);z-index:100;align-items:center;justify-content:center}
.modal-overlay.open{display:flex}
.modal{background:var(--card);border-radius:16px;width:100%;max-width:680px;max-height:92vh;overflow-y:auto;box-shadow:0 24px 60px rgba(0,0,0,0.25)}
.modal-header{display:flex;align-items:flex-start;justify-content:space-between;padding:1.25rem 1.5rem 0.85rem;border-bottom:0.5px solid var(--border);position:sticky;top:0;background:var(--card);z-index:10;border-radius:16px 16px 0 0}
.modal-close{background:var(--subtle);border:none;border-radius:50%;width:28px;height:28px;cursor:pointer;font-size:14px;display:flex;align-items:center;justify-content:center}
.modal-body{padding:1.25rem 1.5rem}
.modal-section{margin-bottom:1.25rem}
.modal-section-title{font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:0.1em;color:var(--muted);margin-bottom:8px}
.modal-text{font-size:13px;line-height:1.6;color:#333}
.modal-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:1rem}
.modal-item{background:var(--subtle);border-radius:8px;padding:10px}
.modal-item-label{font-size:9px;color:var(--muted);text-transform:uppercase;letter-spacing:0.06em;margin-bottom:3px}
.modal-item-val{font-size:13px;font-weight:600}
.no-results{text-align:center;color:var(--muted);padding:60px;font-size:16px}
</style>
</head>
<body>
<div class="wrap">
  <div class="topbar">
    <div>
      <div class="logo">APEX <span>v4</span></div>
      <div class="logo-sub" id="last-run">Loading...</div>
    </div>
    <button class="run-btn" onclick="window.location.reload()">🔄 Refresh</button>
  </div>

  <div class="stats-grid" id="stats-grid"></div>

  <div class="filter-bar">
    <span style="font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:0.08em;margin-right:4px">Grade</span>
    <button class="filter-btn active" onclick="setFilter('grade','all',this)">All</button>
    <button class="filter-btn" onclick="setFilter('grade','A+',this)">A+</button>
    <button class="filter-btn" onclick="setFilter('grade','A',this)">A</button>
    <button class="filter-btn" onclick="setFilter('grade','B+',this)">B+</button>
    <button class="filter-btn" onclick="setFilter('grade','B',this)">B</button>
    <button class="filter-btn" onclick="setFilter('grade','C',this)">C</button>
    <span style="font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:0.08em;margin-left:8px;margin-right:4px">Bias</span>
    <button class="filter-btn" onclick="setFilter('bias','Bullish',this)">📈 Bullish</button>
    <button class="filter-btn" onclick="setFilter('bias','Bearish',this)">📉 Bearish</button>
    <button class="filter-btn" onclick="setFilter('bias','squeeze',this)">🚀 Squeeze</button>
  </div>

  <div class="cards-grid" id="cards-grid"></div>
</div>

<div class="modal-overlay" id="modal-overlay" onclick="closeModal(event)">
  <div class="modal">
    <div class="modal-header">
      <div>
        <div style="font-size:18px;font-weight:700;font-family:'Space Mono',monospace" id="modal-ticker"></div>
        <div style="font-size:12px;color:var(--muted);margin-top:2px" id="modal-subtitle"></div>
      </div>
      <button class="modal-close" onclick="closeModal()">✕</button>
    </div>
    <div class="modal-body" id="modal-body"></div>
  </div>
</div>

<script>
let allCards = [];
let filters = {grade: 'all', bias: 'all'};

async function loadCards() {
  const res = await fetch('/api/results');
  const data = await res.json();
  allCards = data.cards;
  document.getElementById('last-run').textContent = `Last run: ${data.last_run} — ${data.total} tickers`;

  // Stats
  const g = {Aplus:0, A:0, Bplus:0, B:0, C:0, squeeze:0};
  allCards.forEach(c => {
    if(c.overall_grade==='A+') g.Aplus++;
    else if(c.overall_grade==='A') g.A++;
    else if(c.overall_grade==='B+') g.Bplus++;
    else if(c.overall_grade==='B') g.B++;
    else if(c.overall_grade==='C') g.C++;
    if(c.short_squeeze_potential==='High') g.squeeze++;
  });

  document.getElementById('stats-grid').innerHTML = `
    <div class="stat-card" style="border-color:#185fa5;background:#e6f1fb"><div class="stat-label">A+ Setups</div><div class="stat-val" style="color:#185fa5">${g.Aplus}</div></div>
    <div class="stat-card" style="border-color:#2d7d46;background:#eaf3de"><div class="stat-label">A Setups</div><div class="stat-val" style="color:#2d7d46">${g.A}</div></div>
    <div class="stat-card" style="border-color:#7c3aed;background:#ede9fe"><div class="stat-label">B+ Setups</div><div class="stat-val" style="color:#7c3aed">${g.Bplus}</div></div>
    <div class="stat-card" style="border-color:#ba7517;background:#faeeda"><div class="stat-label">B Setups</div><div class="stat-val" style="color:#ba7517">${g.B}</div></div>
    <div class="stat-card" style="border-color:#a32d2d;background:#fce8e8"><div class="stat-label">C Setups</div><div class="stat-val" style="color:#a32d2d">${g.C}</div></div>
    <div class="stat-card" style="border-color:#6b21a8;background:#f3e8ff"><div class="stat-label">🚀 Squeeze</div><div class="stat-val" style="color:#6b21a8">${g.squeeze}</div></div>
  `;

  renderCards();
}

function setFilter(type, val, btn) {
  filters[type] = val;
  btn.closest('.filter-bar').querySelectorAll('.filter-btn').forEach(b => {
    if(b.textContent.includes(val) || (val==='all' && b.textContent==='All')) b.classList.add('active');
    else if(b.getAttribute('onclick').includes(`'${type}'`)) b.classList.remove('active');
  });
  if(type==='bias' && val!=='all') filters.grade='all';
  renderCards();
}

function renderCards() {
  let cards = allCards;
  if(filters.grade !== 'all') cards = cards.filter(c => c.overall_grade === filters.grade);
  if(filters.bias === 'Bullish') cards = cards.filter(c => c.bias === 'Bullish');
  if(filters.bias === 'Bearish') cards = cards.filter(c => c.bias === 'Bearish');
  if(filters.bias === 'squeeze') cards = cards.filter(c => c.short_squeeze_potential === 'High');

  const grid = document.getElementById('cards-grid');
  if(!cards.length) { grid.innerHTML = '<div class="no-results">No results match your filters</div>'; return; }

  grid.innerHTML = cards.map(c => {
    const gradeKey = c.overall_grade === 'A+' ? 'aplus' : c.overall_grade === 'B+' ? 'bplus' : c.overall_grade?.toLowerCase() || 'b';
    const accentKey = c.overall_grade === 'A+' ? 'aplus' : c.overall_grade === 'B+' ? 'bplus' : c.overall_grade?.toLowerCase() || 'b';
    const biasKey = c.bias === 'Bullish' ? 'bull' : c.bias === 'Bearish' ? 'bear' : 'neut';
    const patterns = (c.patterns || []).slice(0,4);
    
    return `<div class="card" onclick="openModal('${c.ticker}')">
      <div class="card-accent accent-${accentKey}"></div>
      <div class="card-top">
        <div>
          <div class="card-sym">${c.ticker}</div>
          <div style="font-size:10px;color:var(--muted);margin-top:2px">${c.fundamental_grade || ''} fundamentals</div>
        </div>
        <div style="text-align:right">
          <div class="card-grade" style="color:${c.overall_grade==='A+'?'#185fa5':c.overall_grade==='A'?'#2d7d46':c.overall_grade==='B+'?'#7c3aed':c.overall_grade==='B'?'#ba7517':'#a32d2d'}">${c.overall_grade || 'B'}</div>
          <div class="grade-badge badge-${gradeKey}">${c.overall_grade || 'B'} grade</div>
        </div>
      </div>
      <div class="card-bias">
        <span class="bias-pill bias-${biasKey}">${c.bias || 'Neutral'}</span>
        ${c.short_squeeze_potential==='High'?'<span class="bias-pill" style="background:#f3e8ff;color:#6b21a8">🚀 Squeeze</span>':''}
        ${c.dont_chase?'<span class="bias-pill" style="background:#fce8e8;color:#a32d2d">⚠️ Dont Chase</span>':''}
      </div>
      <div class="card-summary">${c.summary || ''}</div>
      ${c.early_warning?`<div class="early-warning">⚡ ${c.early_warning}</div>`:''}
      <div class="trade-levels">
        <div class="level-box"><div class="level-label">Entry</div><div class="level-val lv-entry">${c.entry||'-'}</div></div>
        <div class="level-box"><div class="level-label">SL</div><div class="level-val lv-sl">${c.sl||'-'}</div></div>
        <div class="level-box"><div class="level-label">TP1</div><div class="level-val lv-tp">${c.tp1||'-'}</div></div>
        <div class="level-box"><div class="level-label">R:R</div><div class="level-val lv-rr">${c.rr||'-'}</div></div>
      </div>
      <div class="card-tags">${patterns.map(p=>`<span class="tag">${p}</span>`).join('')}</div>
      <div class="card-footer">
        <span>Vol: ${c.volume_state||'N/A'} · EMA: ${c.ema_stack||'N/A'}</span>
        <span>${c.news_sentiment||''} news</span>
      </div>
    </div>`;
  }).join('');
}

function openModal(ticker) {
  const c = allCards.find(x => x.ticker === ticker);
  if(!c) return;
  document.getElementById('modal-ticker').textContent = ticker;
  document.getElementById('modal-subtitle').textContent = `${c.overall_grade} grade · ${c.bias} · ${c.fundamental_grade} fundamentals`;
  document.getElementById('modal-body').innerHTML = `
    <div class="modal-section">
      <div class="modal-section-title">📊 Summary</div>
      <div class="modal-text">${c.summary || ''}</div>
    </div>
    <div class="modal-section">
      <div class="modal-section-title">💡 Why this setup</div>
      <div class="modal-text">${c.why || ''}</div>
    </div>
    ${c.wait_for?`<div class="modal-section"><div class="modal-section-title">⏳ Wait for</div><div class="modal-text">${c.wait_for}</div></div>`:''}
    <div class="modal-section">
      <div class="modal-section-title">📍 Trade Plan</div>
      <div class="modal-grid">
        <div class="modal-item"><div class="modal-item-label">Entry</div><div class="modal-item-val" style="color:var(--blue)">${c.entry||'-'}</div><div style="font-size:10px;color:var(--muted);margin-top:2px">${c.entry_reason||''}</div></div>
        <div class="modal-item"><div class="modal-item-label">Stop Loss</div><div class="modal-item-val" style="color:var(--red)">${c.sl||'-'}</div><div style="font-size:10px;color:var(--muted);margin-top:2px">${c.sl_reason||''}</div></div>
        <div class="modal-item"><div class="modal-item-label">TP1</div><div class="modal-item-val" style="color:var(--green)">${c.tp1||'-'}</div></div>
        <div class="modal-item"><div class="modal-item-label">TP2</div><div class="modal-item-val" style="color:var(--green)">${c.tp2||'-'}</div></div>
        <div class="modal-item"><div class="modal-item-label">R:R</div><div class="modal-item-val" style="color:var(--amber)">${c.rr||'-'}</div></div>
        <div class="modal-item"><div class="modal-item-label">AVWAP Confluence</div><div class="modal-item-val">${c.avwap_confluence||'-'}</div></div>
      </div>
    </div>
    <div class="modal-section">
      <div class="modal-section-title">🌍 Macro & Fundamentals</div>
      <div class="modal-text" style="margin-bottom:8px">${c.macro_sensitivity||''}</div>
      <div class="modal-grid">
        <div class="modal-item"><div class="modal-item-label">Short Squeeze</div><div class="modal-item-val">${c.short_squeeze_potential||'N/A'}</div></div>
        <div class="modal-item"><div class="modal-item-label">News Sentiment</div><div class="modal-item-val">${c.news_sentiment||'N/A'}</div></div>
        <div class="modal-item"><div class="modal-item-label">Key Resistance</div><div class="modal-item-val">${c.key_resistance||'N/A'}</div></div>
        <div class="modal-item"><div class="modal-item-label">Key Support</div><div class="modal-item-val">${c.key_support||'N/A'}</div></div>
      </div>
    </div>
    <div class="modal-section">
      <div class="modal-section-title">📈 Technical</div>
      <div class="modal-grid">
        <div class="modal-item"><div class="modal-item-label">EMA Stack</div><div class="modal-item-val">${c.ema_stack||'N/A'}</div></div>
        <div class="modal-item"><div class="modal-item-label">Volume</div><div class="modal-item-val">${c.volume_state||'N/A'}</div></div>
        <div class="modal-item"><div class="modal-item-label">Elliott Wave</div><div class="modal-item-val">${c.elliott_wave||'N/A'}</div></div>
        <div class="modal-item"><div class="modal-item-label">Patterns</div><div class="modal-item-val" style="font-size:11px">${(c.patterns||[]).join(', ')||'N/A'}</div></div>
      </div>
    </div>
  `;
  document.getElementById('modal-overlay').classList.add('open');
}

function closeModal(e) {
  if(!e || e.target === document.getElementById('modal-overlay')) {
    document.getElementById('modal-overlay').classList.remove('open');
  }
}

loadCards();
</script>
</body>
</html>'''

def get_results():
    cards = []
    last_run = 'Never'
    if os.path.exists(RESULTS_DIR):
        files = sorted([f for f in os.listdir(RESULTS_DIR) if f.endswith('_analysis.json')])
        for f in files:
            path = os.path.join(RESULTS_DIR, f)
            with open(path, 'r') as file:
                try:
                    data = json.load(file)
                    cards.append(data)
                    mtime = os.path.getmtime(path)
                    last_run = datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M')
                except:
                    pass
    grade_order = {'A+': 0, 'A': 1, 'B+': 2, 'B': 3, 'C': 4}
    cards.sort(key=lambda x: grade_order.get(x.get('overall_grade', 'C'), 5))
    return cards, last_run

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/api/results')
def api_results():
    cards, last_run = get_results()
    return jsonify({'cards': cards, 'total': len(cards), 'last_run': last_run})

if __name__ == '__main__':
    app.run(debug=True, port=5050)
