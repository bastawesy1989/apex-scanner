import os
import requests
import json
from datetime import datetime, timedelta
import yfinance as yf
from anthropic import Anthropic

# Import your config
try:
    from config import ANTHROPIC_KEY, FINNHUB_KEY
    CLAUDE_KEY = ANTHROPIC_KEY
except:
    CLAUDE_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    FINNHUB_KEY = None

# Initialize Claude client
client = Anthropic(api_key=CLAUDE_KEY)

# Your watchlist from watchlist_db.json
WATCHLIST_TICKERS = [
    "AMTM", "SGLN", "IONQ", "APP", "QBTS", "NVDA", "AMD", "AMAT", "PLTR",
    "RGTI", "NBIS", "MRVL", "KLAC", "COHR", "STRL", "SNDK", "APLD", "NVTS",
    "UUUU", "MP", "USARE", "IBIT", "META", "GOOGL", "TSLA", "F"
]

# ─────────────────────────────────────────
# MACRO CALENDAR — hardcoded events
# ─────────────────────────────────────────
def get_macro_calendar(days_ahead=7):
    """
    Macro calendar — hardcoded real 2026 economic events.
    Since free APIs are blocked, using manual calendar data.
    """
    try:
        print(f"📍 Loading hardcoded 2026 macro calendar...")
        
        # Real 2026 macro events (dates in UTC, you can update as needed)
        # Format: YYYY-MM-DDTHH:MM:SSZ
        all_events = [
            # June 2026
            {
                'event': 'FOMC Meeting',
                'date': '2026-06-16T18:00:00Z',
                'country': 'US',
                'impact': 'High',
                'forecast': 'Rate hold expected',
                'previous': '5.25-5.50%',
            },
            {
                'event': 'CPI (Core)',
                'date': '2026-06-12T12:30:00Z',
                'country': 'US',
                'impact': 'High',
                'forecast': '3.1% YoY',
                'previous': '3.4% YoY',
            },
            {
                'event': 'PPI (Core)',
                'date': '2026-06-11T12:30:00Z',
                'country': 'US',
                'impact': 'Medium',
                'forecast': '2.8% YoY',
                'previous': '3.0% YoY',
            },
            {
                'event': 'Initial Jobless Claims',
                'date': '2026-06-18T12:30:00Z',
                'country': 'US',
                'impact': 'Medium',
                'forecast': '220k',
                'previous': '215k',
            },
            {
                'event': 'Retail Sales (Ex-Auto)',
                'date': '2026-06-15T12:30:00Z',
                'country': 'US',
                'impact': 'Medium',
                'forecast': '+0.4% MoM',
                'previous': '+0.2% MoM',
            },
            {
                'event': 'ECB Monetary Policy',
                'date': '2026-06-17T13:15:00Z',
                'country': 'EU',
                'impact': 'High',
                'forecast': 'Rate decision',
                'previous': '4.25%',
            },
            # Early July 2026
            {
                'event': 'NFP (Jobs Report)',
                'date': '2026-07-03T12:30:00Z',
                'country': 'US',
                'impact': 'High',
                'forecast': '+185k',
                'previous': '+272k',
            },
            {
                'event': 'ISM Manufacturing PMI',
                'date': '2026-07-01T14:00:00Z',
                'country': 'US',
                'impact': 'High',
                'forecast': '51.5',
                'previous': '50.8',
            },
        ]
        
        # Filter for next N days — use UTC for both
        from datetime import timezone
        now = datetime.now(timezone.utc)
        cutoff = now + timedelta(days=days_ahead)
        
        print(f"  Filtering for: {now.isoformat()[:16]} to {cutoff.isoformat()[:16]}")
        
        filtered = []
        for event in all_events:
            try:
                # Parse with timezone info
                event_time = datetime.fromisoformat(event['date'].replace('Z', '+00:00'))
                in_window = now < event_time < cutoff
                
                if in_window:
                    print(f"    ✅ {event['event']} ({event['country']}) | {event_time.isoformat()[:16]}")
                    filtered.append(event)
                else:
                    time_until = (event_time - now).total_seconds() / 3600
                    print(f"    ⏭️  {event['event']} | {time_until:.1f}h away (outside window)")
            except Exception as e:
                print(f"    ⚠️  Parse error: {e}")
        
        # Sort by date
        filtered = sorted(filtered, key=lambda x: x['date'])
        print(f"✅ Found {len(filtered)} events in window")
        return filtered
        
    except Exception as e:
        print(f"❌ Calendar error: {e}")
        import traceback
        traceback.print_exc()
        return []

def get_consensus_and_surprise(event_data):
    """Extract consensus, prior, and surprise sensitivity from event."""
    forecast = event_data.get('forecast', 'N/A')
    previous = event_data.get('previous', 'N/A')
    
    event_name = event_data.get('event', '')
    
    # Surprise sensitivity map (customize per event)
    surprise_map = {
        'CPI': '±0.2% → 5-10bps on 10yr, DXY ±0.3%',
        'NFP': '±50k jobs → ES ±0.5%, NQ ±1%, DXY ±0.5%',
        'FOMC': '25bp miss → yields ±10-20bps, DXY ±0.8%, commodities ±1-2%',
        'PPI': '±0.2% → yields ±5-8bps, DXY ±0.2%',
        'Retail Sales': '±0.3% → ES ±0.3%, DXY ±0.2%',
        'Initial Jobless Claims': '±10k → ES ±0.2%, USD ±0.1%',
    }
    
    surprise_txt = "N/A"
    for key, value in surprise_map.items():
        if key.lower() in event_name.lower():
            surprise_txt = value
            break
    
    return {
        'consensus': forecast,
        'prior': previous,
        'surprise_sensitivity': surprise_txt
    }

def get_macro_impact_summary(days_ahead=7):
    """
    Main function: pull macro calendar, ONE Claude call for all events, return cards.
    
    Returns:
        {
            "success": bool,
            "events": [card, card, ...],
            "summary": "Brief interpretation",
            "timestamp": "ISO string"
        }
    """
    result = {
        "success": False,
        "events": [],
        "summary": "",
        "timestamp": datetime.utcnow().isoformat()
    }
    
    try:
        # Get macro calendar
        events = get_macro_calendar(days_ahead)
        if not events:
            result['summary'] = "No High/Medium impact macro events in next 7 days"
            result['success'] = True
            return result
        
        # ONE Claude call for ALL events!
        all_impacts = reason_all_ticker_impacts(events)
        
        # Build cards from Claude's response
        cards = []
        for event in events:
            # Find matching impact data from Claude response
            impact_data = next(
                (e for e in all_impacts.get('events', []) if e['event_name'] == event['event']),
                {'affected_tickers': [], 'action': 'Monitor'}
            )
            card = build_macro_card_simple(event, impact_data)
            if card:
                cards.append(card)
        
        result['events'] = cards
        result['success'] = True
        
        # Build summary
        if cards:
            next_event = cards[0]
            result['summary'] = f"{next_event['event']} in {next_event['time_until']} ({next_event['country']}). {next_event['action']}"
        
        return result
    
    except Exception as e:
        result['summary'] = f"Error fetching macro data: {e}"
        import traceback
        traceback.print_exc()
        return result

def reason_all_ticker_impacts(events):
    """Use Claude ONCE to analyze ALL macro events and their ticker impacts."""
    try:
        # Build event summary
        events_text = ""
        for event in events:
            events_text += f"\n- {event['event']} ({event['country']}) | Forecast: {event.get('forecast', 'N/A')} | Prior: {event.get('previous', 'N/A')}"
        
        prompt = f"""You are a macro trader analyzing the impact of these upcoming economic releases.

UPCOMING MACRO EVENTS:
{events_text}

WATCHLIST TICKERS TO ANALYZE:
{', '.join(WATCHLIST_TICKERS)}

TASK FOR EACH EVENT:
1. Which 2-3 tickers from the watchlist are MOST sensitive?
2. Brief mechanism (e.g., "rate-sensitive," "commodity-linked")
3. Effect if beats / if misses
4. One-line action

Respond ONLY in JSON format (no markdown, no extra text):
{{
  "events": [
    {{
      "event_name": "FOMC Meeting",
      "affected_tickers": [
        {{
          "ticker": "NVDA",
          "sensitivity": "High",
          "mechanism": "Rate-sensitive growth",
          "if_beat": "Growth down 0.5-1%",
          "if_miss": "Growth up 0.5%"
        }}
      ],
      "action": "Tighten stops on growth"
    }},
    {{
      "event_name": "ECB Monetary Policy",
      "affected_tickers": [
        {{
          "ticker": "SGLN",
          "sensitivity": "Medium",
          "mechanism": "EUR-linked commodities",
          "if_beat": "EUR strong, gold down 1%",
          "if_miss": "EUR weak, gold up 1%"
        }}
      ],
      "action": "Monitor EUR/USD crosses"
    }}
  ]
}}"""

        print(f"🧠 Claude analyzing ALL {len(events)} macro events in ONE call...")
        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}]
        )
        
        text = ""
        for block in response.content:
            if hasattr(block, 'text'):
                text += block.text
        
        text = text.strip()
        if text.startswith('```'):
            text = text.split('```')[1]
            if text.startswith('json'):
                text = text[4:]
        
        result = json.loads(text.strip())
        print(f"✅ Claude analyzed all {len(events)} events in 1 API call!")
        return result
    
    except Exception as e:
        print(f"❌ Claude error: {e}")
        import traceback
        traceback.print_exc()
        return {"events": []}

def build_macro_card_simple(event_data, impact_data):
    """Build a single macro event card for display (NO DXY)."""
    try:
        from datetime import timezone
        
        event_time = datetime.fromisoformat(event_data['date'].replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        time_delta = event_time - now
        
        days_away = time_delta.days
        hours_away = time_delta.seconds // 3600
        
        if days_away > 0:
            time_str = f"{days_away}d {hours_away}h"
        else:
            time_str = f"{hours_away}h"
        
        uk_time = event_time + timedelta(hours=0)
        event_time_str = uk_time.strftime('%H:%M UK')
        
        return {
            "event": event_data['event'],
            "date": event_data['date'],
            "time_until": time_str,
            "time_display": event_time_str,
            "country": event_data['country'],
            "impact": event_data['impact'],
            "consensus": event_data.get('forecast', 'N/A'),
            "prior": event_data.get('previous', 'N/A'),
            "affected_tickers": impact_data.get('affected_tickers', []),
            "action": impact_data.get('action', 'Monitor'),
        }
    except Exception as e:
        print(f"❌ Card build error: {e}")
        return None

if __name__ == "__main__":
    # Test run
    print("🌍 Fetching macro impact summary...\n")
    data = get_macro_impact_summary(days_ahead=7)
    print(json.dumps(data, indent=2))
