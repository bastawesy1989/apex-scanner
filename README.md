# 🎯 Apex Scanner

A personal stock-scanning web app in Python + Flask.

**The idea:** plain, testable rules do the heavy lifting (breakouts, structure, momentum, fundamentals), and an LLM only gets the last word on the few setups that pass. Rules are easy to check; LLMs can make things up, so they never get the first word.

![Apex Scanner dashboard](docs/screenshot.png)

> 🚧 **Work in progress.** Built as a learning project and still evolving. Not financial advice.

## What's in here

| Path | What it does |
| --- | --- |
| `server.py` | Flask app that serves the dashboard and API routes |
| `screener.py`, `technical_algorithms.py` | Rule-based screening and pattern detection |
| `apex_analyzer.py`, `run.py` | Sends the best setups to an LLM for a written analysis |
| `fundamentals.py`, `data_sources.py`, `macro_events.py` | Market, fundamentals and macro data |
| `core/` | Newer modules: sector breadth, rotation, supply chain, watchlist |
| `Apex scanner/` | Earlier v3 single-page version |
| `Tesearch and backtest/` | Backtesting experiments |

## Run it locally

```bash
pip install -r requirements.txt
cp .env.example .env     # then fill in your own keys
python server.py
```

Open http://localhost:5000

## Keys and secrets

No keys live in the code. Everything is read from a local `.env` file (see `.env.example`), which is ignored by git.
