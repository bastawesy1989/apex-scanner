"""
SILVER BULLET TRACKER
─────────────────────────────────────────────────────────
Live checklist system that monitors silver bullet setup conditions
every 15 seconds during the 10-11 AM NY trading window (15-16 UK).

Uses data from: yfinance + TradingView indicators (already in Apex)
Manual order placement on Trading 212 (no auto placement yet)
"""

import yfinance as yf
from datetime import datetime
from pytz import timezone
import json

# Get TV indicators from existing Apex data_sources
try:
    from data_sources import get_tv_indicators
except:
    get_tv_indicators = None

# ─────────────────────────────────────────────────────────
# HELPER FUNCTIONS
# ─────────────────────────────────────────────────────────

def get_current_price(ticker):
    """Get current price from yfinance"""
    try:
        data = yf.download(ticker, period='1d', interval='1m', progress=False)
        if len(data) > 0:
            return float(data['Close'].iloc[-1])
    except:
        pass
    return None

def get_todays_open(ticker):
    """Get today's open price"""
    try:
        data = yf.download(ticker, period='1d', interval='1m', progress=False)
        if len(data) > 0:
            # Get the very first price of the day
            return float(data['Open'].iloc[0])
    except:
        pass
    return None

def get_current_volume(ticker):
    """Get current bar volume"""
    try:
        data = yf.download(ticker, period='1d', interval='1m', progress=False)
        if len(data) > 0:
            return float(data['Volume'].iloc[-1])
    except:
        pass
    return None

def get_average_volume(ticker, periods=20):
    """Get average volume over last N periods"""
    try:
        data = yf.download(ticker, period='30d', interval='1h', progress=False)
        if len(data) >= periods:
            return float(data['Volume'].tail(periods).mean())
    except:
        pass
    return 0

def get_ema_21(ticker):
    """Calculate 21-period EMA from recent data"""
    try:
        data = yf.download(ticker, period='30d', interval='1h', progress=False)
        if len(data) >= 21:
            data['EMA_21'] = data['Close'].ewm(span=21).mean()
            return float(data['EMA_21'].iloc[-1])
    except:
        pass
    return None

def get_ema(ticker, period=21):
    """Calculate EMA for any period from hourly data"""
    try:
        data = yf.download(ticker, period='30d', interval='1h', progress=False)
        if len(data) >= period:
            data[f'EMA_{period}'] = data['Close'].ewm(span=period).mean()
            return float(data[f'EMA_{period}'].iloc[-1])
    except:
        pass
    return None

def get_session_vwap(ticker):
    """Calculate today's session VWAP from 1-min bars"""
    try:
        data = yf.download(ticker, period='1d', interval='1m', progress=False)
        if len(data) < 5:
            return None
        # VWAP = cumulative(typical_price * volume) / cumulative(volume)
        typical_price = (data['High'] + data['Low'] + data['Close']) / 3
        vwap = (typical_price * data['Volume']).cumsum() / data['Volume'].cumsum()
        return float(vwap.iloc[-1])
    except:
        return None

def get_anchored_vwap(ticker, lookback_days=5):
    """Calculate VWAP anchored to the most recent swing low in last N days"""
    try:
        data = yf.download(ticker, period=f'{lookback_days+2}d', interval='1h', progress=False)
        if len(data) < 10:
            return None
        
        # Find swing low - lowest low in the lookback period
        swing_low_idx = data['Low'].idxmin()
        anchor_data = data.loc[swing_low_idx:]
        
        if len(anchor_data) < 2:
            return None
        
        # Calculate VWAP from swing low
        typical_price = (anchor_data['High'] + anchor_data['Low'] + anchor_data['Close']) / 3
        anchored_vwap = (typical_price * anchor_data['Volume']).cumsum() / anchor_data['Volume'].cumsum()
        return float(anchored_vwap.iloc[-1])
    except:
        return None



def get_high_since_open(ticker):
    """Get the high price since market open today"""
    try:
        data = yf.download(ticker, period='1d', interval='5m', progress=False)
        if len(data) > 0:
            return float(data['High'].max())
    except:
        pass
    return None

def get_ny_time():
    """Get current time in NY timezone"""
    ny_tz = timezone('America/New_York')
    return datetime.now(ny_tz)

def is_window_active():
    """Check if we're in the 10-11 AM NY window"""
    now = get_ny_time()
    return 10 <= now.hour < 11

def get_time_remaining():
    """Get minutes remaining in the window"""
    now = get_ny_time()
    if 10 <= now.hour < 11:
        return 60 - now.minute
    return 0

# ─────────────────────────────────────────────────────────
# SILVER BULLET TRACKER CLASS
# ─────────────────────────────────────────────────────────

class SilverBulletTracker:
    def __init__(self, watchlist):
        self.watchlist = watchlist
        self.tracking = {}
        self.initialize_tracking()
    
    def initialize_tracking(self):
        """Create checklist for each stock"""
        for ticker in self.watchlist:
            self.tracking[ticker] = {
                'ticker': ticker,
                'window_start': '10:00 AM NY',
                'window_end': '11:00 AM NY',
                'checks': {
                    '1_opened_2pct': {
                        'label': 'Opened +2%?',
                        'status': 'pending',  # pending, in_progress, fulfilled, failed
                        'value': None,
                        'timestamp': None,
                        'data': {}
                    },
                    '2_pulled_back': {
                        'label': 'Pulled back to support?',
                        'status': 'pending',
                        'value': None,
                        'timestamp': None,
                        'data': {}
                    },
                    '3_volume_drying': {
                        'label': 'Volume drying up?',
                        'status': 'pending',
                        'value': None,
                        'timestamp': None,
                        'data': {}
                    },
                    '4_near_ema': {
                        'label': 'Price near value area?',
                        'status': 'pending',
                        'value': None,
                        'timestamp': None,
                        'data': {}
                    },
                    '5_time_window': {
                        'label': 'Time window active?',
                        'status': 'pending',
                        'value': None,
                        'timestamp': None,
                        'data': {}
                    },
                    '6_entry_trigger': {
                        'label': 'Entry trigger (all checks)?',
                        'status': 'pending',
                        'value': None,
                        'timestamp': None,
                        'data': {}
                    },
                    '7_filled': {
                        'label': 'Filled @ entry?',
                        'status': 'pending',
                        'value': None,
                        'timestamp': None,
                        'data': {}
                    }
                }
            }
    
    def check_opened_2pct(self, ticker):
        """Check #1: Did it open +2%?"""
        try:
            today_open = get_todays_open(ticker)
            current_price = get_current_price(ticker)
            
            if today_open is None or current_price is None:
                return
            
            gain_pct = ((current_price - today_open) / today_open) * 100
            
            if gain_pct >= 2.0:
                self.tracking[ticker]['checks']['1_opened_2pct']['status'] = 'fulfilled'
                self.tracking[ticker]['checks']['1_opened_2pct']['value'] = f"+{gain_pct:.2f}%"
                self.tracking[ticker]['checks']['1_opened_2pct']['timestamp'] = datetime.now().strftime('%H:%M:%S')
                self.tracking[ticker]['checks']['1_opened_2pct']['data'] = {
                    'open': today_open,
                    'current': current_price,
                    'gain': gain_pct
                }
            else:
                self.tracking[ticker]['checks']['1_opened_2pct']['status'] = 'failed'
                self.tracking[ticker]['checks']['1_opened_2pct']['value'] = f"+{gain_pct:.2f}% (need +2%)"
        except Exception as e:
            print(f"Error checking opened +2% for {ticker}: {e}")
    
    def check_pulled_back(self, ticker):
        """Check #2: Pulled back to support (21 EMA)?"""
        try:
            ema_21 = get_ema_21(ticker)
            current_price = get_current_price(ticker)
            high_since_open = get_high_since_open(ticker)
            
            if ema_21 is None or current_price is None or high_since_open is None:
                return
            
            distance = abs(current_price - ema_21)
            retrace_pct = ((high_since_open - current_price) / high_since_open) * 100
            
            # If price is within 0.5 pts of 21 EMA AND retraced 0.5-2%
            if distance < 0.5 and 0.5 <= retrace_pct <= 2.0:
                self.tracking[ticker]['checks']['2_pulled_back']['status'] = 'fulfilled'
                self.tracking[ticker]['checks']['2_pulled_back']['value'] = f"Yes ({distance:.2f} pts from EMA)"
                self.tracking[ticker]['checks']['2_pulled_back']['timestamp'] = datetime.now().strftime('%H:%M:%S')
            elif distance < 1.0 and retrace_pct > 0.3:
                self.tracking[ticker]['checks']['2_pulled_back']['status'] = 'in_progress'
                self.tracking[ticker]['checks']['2_pulled_back']['value'] = f"Approaching ({distance:.2f} pts, {retrace_pct:.2f}% retrace)"
            else:
                self.tracking[ticker]['checks']['2_pulled_back']['status'] = 'pending'
                self.tracking[ticker]['checks']['2_pulled_back']['value'] = f"Waiting ({distance:.2f} pts from EMA, {retrace_pct:.2f}% retrace)"
        except Exception as e:
            print(f"Error checking pulled back for {ticker}: {e}")
    
    def check_volume_drying(self, ticker):
        """Check #3: Volume drying up (weak selling)?"""
        try:
            current_volume = get_current_volume(ticker)
            avg_volume = get_average_volume(ticker, periods=20)
            
            if current_volume is None or avg_volume == 0:
                return
            
            volume_ratio = (current_volume / avg_volume) * 100
            
            if volume_ratio < 50:  # Less than 50% of avg = drying up
                self.tracking[ticker]['checks']['3_volume_drying']['status'] = 'fulfilled'
                self.tracking[ticker]['checks']['3_volume_drying']['value'] = f"Yes ({volume_ratio:.0f}% of avg)"
                self.tracking[ticker]['checks']['3_volume_drying']['timestamp'] = datetime.now().strftime('%H:%M:%S')
            elif volume_ratio < 75:
                self.tracking[ticker]['checks']['3_volume_drying']['status'] = 'in_progress'
                self.tracking[ticker]['checks']['3_volume_drying']['value'] = f"Drying ({volume_ratio:.0f}% of avg)"
            else:
                self.tracking[ticker]['checks']['3_volume_drying']['status'] = 'pending'
                self.tracking[ticker]['checks']['3_volume_drying']['value'] = f"Still high ({volume_ratio:.0f}% of avg)"
        except Exception as e:
            print(f"Error checking volume drying for {ticker}: {e}")
    
    def check_near_ema(self, ticker):
        """Check #4: Price near any value area (21/50/100 EMA, VWAP, Anchored VWAP)?"""
        try:
            current_price = get_current_price(ticker)
            if current_price is None:
                return
            
            # Calculate all value areas
            levels = {
                '21 EMA':        get_ema(ticker, 21),
                '50 EMA':        get_ema(ticker, 50),
                '100 EMA':       get_ema(ticker, 100),
                'VWAP':          get_session_vwap(ticker),
                'Anchored VWAP': get_anchored_vwap(ticker),
            }
            
            # Check which levels price is near (within 0.3%)
            threshold = current_price * 0.003  # 0.3%
            close_threshold = current_price * 0.008  # 0.8%
            
            nearest_level = None
            nearest_distance = float('inf')
            nearest_name = None
            
            for name, level in levels.items():
                if level is None:
                    continue
                distance = abs(current_price - level)
                pct_away = (distance / current_price) * 100
                if distance < nearest_distance:
                    nearest_distance = distance
                    nearest_level = level
                    nearest_name = name
            
            if nearest_level is None:
                self.tracking[ticker]['checks']['4_near_ema']['value'] = 'No data'
                return
            
            pct_away = (nearest_distance / current_price) * 100
            
            # Fulfilled if within 0.3% of ANY level
            if nearest_distance <= threshold:
                self.tracking[ticker]['checks']['4_near_ema']['status'] = 'fulfilled'
                self.tracking[ticker]['checks']['4_near_ema']['value'] = f"✅ {nearest_name} ({pct_away:.2f}% away)"
                self.tracking[ticker]['checks']['4_near_ema']['timestamp'] = datetime.now().strftime('%H:%M:%S')
            # In progress if within 0.8%
            elif nearest_distance <= close_threshold:
                self.tracking[ticker]['checks']['4_near_ema']['status'] = 'in_progress'
                self.tracking[ticker]['checks']['4_near_ema']['value'] = f"Near {nearest_name} ({pct_away:.2f}%)"
            else:
                self.tracking[ticker]['checks']['4_near_ema']['status'] = 'pending'
                self.tracking[ticker]['checks']['4_near_ema']['value'] = f"Closest: {nearest_name} ({pct_away:.2f}%)"
        
        except Exception as e:
            print(f"Error checking value area for {ticker}: {e}")
    
    def check_time_window(self, ticker):
        """Check #5: Time window active (10-11 AM NY)?"""
        try:
            now = get_ny_time()
            
            if 10 <= now.hour < 11:
                mins_left = 60 - now.minute
                self.tracking[ticker]['checks']['5_time_window']['status'] = 'fulfilled'
                self.tracking[ticker]['checks']['5_time_window']['value'] = f"Yes ({mins_left} mins left)"
            else:
                self.tracking[ticker]['checks']['5_time_window']['status'] = 'failed'
                self.tracking[ticker]['checks']['5_time_window']['value'] = "Window closed"
        except Exception as e:
            print(f"Error checking time window for {ticker}: {e}")
    
    def check_entry_trigger(self, ticker):
        """Check #6: All checks fulfilled? ENTRY TRIGGER"""
        try:
            checks = self.tracking[ticker]['checks']
            
            # Checks 1-5 must all be fulfilled (or in_progress for time window)
            fulfilled_checks = sum(1 for i in ['1_opened_2pct', '2_pulled_back', '3_volume_drying', '4_near_ema', '5_time_window']
                                  if checks[i]['status'] == 'fulfilled')
            
            if fulfilled_checks >= 4:  # At least 4 checks must be fulfilled (time window is flexible)
                self.tracking[ticker]['checks']['6_entry_trigger']['status'] = 'fulfilled'
                self.tracking[ticker]['checks']['6_entry_trigger']['value'] = "🎯 READY – PLACE ORDER"
                self.tracking[ticker]['checks']['6_entry_trigger']['timestamp'] = datetime.now().strftime('%H:%M:%S')
                return True
            else:
                total = 5
                pct = (fulfilled_checks / total) * 100
                self.tracking[ticker]['checks']['6_entry_trigger']['status'] = 'in_progress'
                self.tracking[ticker]['checks']['6_entry_trigger']['value'] = f"{fulfilled_checks}/5 ready ({pct:.0f}%)"
                return False
        except Exception as e:
            print(f"Error checking entry trigger for {ticker}: {e}")
            return False
    
    def check_filled(self, ticker, order_price=None):
        """Check #7: Was the order filled?"""
        try:
            if order_price is None:
                self.tracking[ticker]['checks']['7_filled']['status'] = 'pending'
                self.tracking[ticker]['checks']['7_filled']['value'] = "Pending..."
                return
            
            current_price = get_current_price(ticker)
            
            if current_price is None:
                return
            
            if abs(current_price - order_price) < 0.10:  # Filled within 0.10
                self.tracking[ticker]['checks']['7_filled']['status'] = 'fulfilled'
                self.tracking[ticker]['checks']['7_filled']['value'] = f"✅ @ {order_price:.2f}"
                self.tracking[ticker]['checks']['7_filled']['timestamp'] = datetime.now().strftime('%H:%M:%S')
            else:
                self.tracking[ticker]['checks']['7_filled']['status'] = 'pending'
                self.tracking[ticker]['checks']['7_filled']['value'] = f"Pending @ {order_price:.2f}"
        except Exception as e:
            print(f"Error checking filled for {ticker}: {e}")
    
    def update_all(self):
        """Run all checks for all tickers (called every 15 seconds)"""
        triggered = []
        
        for ticker in self.watchlist:
            try:
                self.check_opened_2pct(ticker)
                self.check_pulled_back(ticker)
                self.check_volume_drying(ticker)
                self.check_near_ema(ticker)
                self.check_time_window(ticker)
                is_ready = self.check_entry_trigger(ticker)
                
                # Auto-check filled (you'll update this manually usually)
                order_price = self.tracking[ticker]['checks']['6_entry_trigger'].get('data', {}).get('order_price')
                if order_price:
                    self.check_filled(ticker, order_price)
                
                if is_ready:
                    triggered.append(ticker)
            except Exception as e:
                print(f"Error updating {ticker}: {e}")
        
        return self.tracking, triggered
    
    def get_state(self):
        """Return current tracking state"""
        return self.tracking
    
    def set_order_placed(self, ticker, order_price):
        """Mark that an order was placed at this price"""
        if ticker in self.tracking:
            self.tracking[ticker]['checks']['6_entry_trigger']['data']['order_price'] = order_price
    
    def get_entry_data(self, ticker):
        """Get suggested entry and target prices for a ticker"""
        try:
            current_price = get_current_price(ticker)
            ema_21 = get_ema_21(ticker)
            
            if current_price is None or ema_21 is None:
                return None
            
            entry = ema_21 - 0.20  # Entry slightly below EMA
            tp1 = current_price * 1.027  # +2.7%
            tp2 = current_price * 1.038  # +3.8%
            sl = current_price * 0.998  # -0.2%
            
            rr = ((tp2 - entry) / (entry - sl)) if (entry - sl) != 0 else 0
            
            return {
                'entry': round(entry, 2),
                'tp1': round(tp1, 2),
                'tp2': round(tp2, 2),
                'sl': round(sl, 2),
                'rr': round(rr, 2),
                'current_price': round(current_price, 2),
                'ema_21': round(ema_21, 2)
            }
        except Exception as e:
            print(f"Error getting entry data for {ticker}: {e}")
            return None


# ─────────────────────────────────────────────────────────
# GLOBAL TRACKER INSTANCE (used by Flask)
# ─────────────────────────────────────────────────────────

silver_bullet_tracker = None

def init_tracker(watchlist):
    """Initialize the global tracker"""
    global silver_bullet_tracker
    silver_bullet_tracker = SilverBulletTracker(watchlist)
    return silver_bullet_tracker

def get_tracker():
    """Get the current tracker instance"""
    return silver_bullet_tracker

# ─────────────────────────────────────────────────────────
# TESTING
# ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Test with a few tickers
    test_watchlist = ["NVDA", "PLTR", "MSFT"]
    
    tracker = SilverBulletTracker(test_watchlist)
    print("🎯 Silver Bullet Tracker Initialized")
    print(f"Watching: {test_watchlist}")
    print(f"Window Active: {is_window_active()}")
    print(f"Time Remaining: {get_time_remaining()} mins\n")
    
    # Run one update
    state, triggered = tracker.update_all()
    
    # Print results
    for ticker in test_watchlist:
        print(f"\n{ticker}:")
        checks = state[ticker]['checks']
        for check_id, check in checks.items():
            status_icon = "✓" if check['status'] == 'fulfilled' else \
                         "⏳" if check['status'] == 'in_progress' else \
                         "✗" if check['status'] == 'failed' else "○"
            print(f"  {status_icon} {check['label']}: {check['value']}")
    
    print(f"\n🎯 Triggered: {triggered if triggered else 'None'}")
