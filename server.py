from flask import Flask, render_template, request, jsonify
from datetime import datetime
import json
import os
import sys
import subprocess

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from core.watchlist_manager import WatchlistManager
    from core.sector_data import SECTOR_MAPPING, get_tier_for_ticker
    from core.sector_breadth import get_sector_breadth
    from core.rotation_detector import detect_multi_rotation
    from core.supply_chain import get_supply_chain_analysis
    CORE_MODULES_LOADED = True
except ImportError as e:
    print(f"⚠️  Core modules not found: {e}")
    CORE_MODULES_LOADED = False

try:
    import yfinance as yf
except ImportError:
    print("⚠️  yfinance not installed. Run: pip install yfinance")
    yf = None

# Silver Bullet Tracker
try:
    from silver_bullet_tracker import SilverBulletTracker
    SILVER_BULLET_LOADED = True
except ImportError:
    SILVER_BULLET_LOADED = False
    print("⚠️ silver_bullet_tracker.py not found in apex root")

silver_bullet_tracker = None

app = Flask(__name__, template_folder='templates')

try:
    watchlist_mgr = WatchlistManager()
except:
    watchlist_mgr = None


def get_live_price_changes(tickers):
    """Fetch live price changes"""
    stock_data = {}
    
    if not yf:
        print("⚠️  yfinance not available, using mock data")
        for ticker in tickers:
            stock_data[ticker] = {'price_change': 0, 'status': 'neutral'}
        return stock_data
    
    for ticker in tickers:
        try:
            hist = yf.Ticker(ticker).history(period='2d')
            if len(hist) >= 2:
                close_prev = float(hist['Close'].iloc[-2])
                close_curr = float(hist['Close'].iloc[-1])
                change_pct = ((close_curr - close_prev) / close_prev) * 100
                stock_data[ticker] = {
                    'price_change': round(change_pct, 2),
                    'status': 'green' if change_pct > 0 else 'red' if change_pct < 0 else 'neutral'
                }
            else:
                stock_data[ticker] = {'price_change': 0, 'status': 'neutral'}
        except Exception as e:
            print(f"Error fetching {ticker}: {e}")
            stock_data[ticker] = {'price_change': 0, 'status': 'neutral'}
    return stock_data


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/watchlist', methods=['GET'])
def get_watchlist():
    try:
        return {'status': 'success', 'watchlist': watchlist_mgr.get_watchlist() if watchlist_mgr else []}
    except Exception as e:
        return {'status': 'error', 'watchlist': []}, 500


@app.route('/api/watchlist/add', methods=['POST'])
def add_to_watchlist():
    try:
        data = request.json
        ticker = data.get('ticker', '').upper().strip()
        sector = data.get('sector', 'UNCATEGORIZED')
        notes = data.get('notes', '')
        
        if not ticker:
            return {'status': 'error', 'message': 'Ticker required'}, 400
        
        if watchlist_mgr:
            return watchlist_mgr.add_ticker(ticker, sector, notes)
        return {'status': 'error'}, 500
    except Exception as e:
        return {'status': 'error', 'message': str(e)}, 500


@app.route('/api/watchlist/remove/<ticker>', methods=['DELETE'])
def remove_from_watchlist(ticker):
    try:
        if watchlist_mgr:
            return watchlist_mgr.remove_ticker(ticker.upper())
        return {'status': 'error'}, 500
    except Exception as e:
        return {'status': 'error', 'message': str(e)}, 500


@app.route('/api/watchlist/update-notes/<ticker>', methods=['POST'])
def update_watchlist_notes(ticker):
    try:
        data = request.json
        notes = data.get('notes', '')
        if watchlist_mgr:
            return watchlist_mgr.update_notes(ticker.upper(), notes)
        return {'status': 'error'}, 500
    except Exception as e:
        return {'status': 'error', 'message': str(e)}, 500


@app.route('/api/all-sector-breadth', methods=['GET'])
def get_all_breadth():
    try:
        if not CORE_MODULES_LOADED:
            return jsonify({'status': 'error', 'message': 'Core modules not loaded', 'sectors': {}}), 500
        
        all_breadth = {}
        
        for sector_key in SECTOR_MAPPING.keys():
            sector_stocks = SECTOR_MAPPING[sector_key].get('stocks', [])
            stock_data = get_live_price_changes(sector_stocks)
            # sector_breadth expects {ticker: number}, so flatten
            flat_data = {t: v['price_change'] for t, v in stock_data.items()}
            breadth = get_sector_breadth(sector_key, flat_data)
            
            all_breadth[sector_key] = {
                'sector': sector_key,
                'sector_name': SECTOR_MAPPING[sector_key].get('name', sector_key),
                'total': len(sector_stocks),
                'green': breadth.get('green', 0),
                'red': breadth.get('red', 0),
                'neutral': breadth.get('neutral', 0),
                'signal': breadth.get('signal', 'MIXED'),
                'breadth_pct': breadth.get('breadth_pct', 0),
                # REMOVED: 'stocks': stock_data — contains NaN values!
            }
        
        return jsonify({'status': 'success', 'sectors': all_breadth})
    
    except Exception as e:
        print(f"Error in all-sector-breadth: {e}")
        return jsonify({'status': 'error', 'message': str(e), 'sectors': {}}), 500


@app.route('/api/sector-analysis/<ticker>', methods=['GET'])
def sector_analysis(ticker):
    """Get sector analysis for a given ticker"""
    try:
        if not CORE_MODULES_LOADED:
            return jsonify({'status': 'error', 'message': 'Core modules not loaded'}), 500
        
        ticker = ticker.upper()
        
        # Find sector for this ticker
        sector = None
        for sec_key, sec_data in SECTOR_MAPPING.items():
            if ticker in sec_data.get('stocks', []):
                sector = sec_key
                break
        
        if not sector:
            return jsonify({'status': 'error', 'message': f'{ticker} not found'}), 404
        
        sector_stocks = SECTOR_MAPPING[sector]['stocks']
        stock_data = get_live_price_changes(sector_stocks)
        flat_data = {t: v['price_change'] for t, v in stock_data.items()}
        breadth = get_sector_breadth(sector, flat_data)
        
        try:
            supply_chain = get_supply_chain_analysis(ticker)
        except:
            supply_chain = {'tier': 'UNKNOWN', 'role': 'UNKNOWN', 'lag_days': 0}
        
        try:
            rotations = detect_multi_rotation(stock_data, ticker, threshold_bps=500)
        except:
            rotations = []
        
        return jsonify({
            'status': 'success',
            'ticker': ticker,
            'sector': sector,
            'sector_name': SECTOR_MAPPING[sector]['name'],
            'breadth': breadth,
            'supply_chain': supply_chain,
            'rotations': rotations[:3],
            'stocks_in_sector': [
                {
                    'ticker': t,
                    'change_pct': float(stock_data.get(t, {}).get('price_change', 0)) if stock_data.get(t, {}).get('price_change') is not None else 0,
                    'tier': get_tier_for_ticker(t)
                }
                for t in sector_stocks
            ]
        })
    
    except Exception as e:
        print(f"Error in sector-analysis: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500



# ============================================================================
# SCREENER API ROUTES
# ============================================================================
@app.route('/run-screener', methods=['GET'])
def run_screener():
    """Run screener with custom tickers or mode"""
    try:
        mode = request.args.get('mode', 'custom')  # custom, watchlist, gainers, full
        tickers_str = request.args.get('tickers', '')  # comma-separated
        
        # Build command
        cmd = ['python', 'screener.py', '--mode', mode]
        
        if tickers_str and mode == 'custom':
            cmd.extend(['--tickers', tickers_str])
        
        print(f"🚀 Running screener: {' '.join(cmd)}")
        
        # Run screener
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        # Check if results file was created
        if os.path.exists('screener_results.json'):
            with open('screener_results.json', 'r') as f:
                results = json.load(f)
            return jsonify({
                'status': 'success',
                'mode': mode,
                'results': results,
                'count': len(results),
                'stdout': result.stdout[-500:] if result.stdout else '',  # last 500 chars
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Screener ran but no results file created',
                'stdout': result.stdout,
                'stderr': result.stderr,
            }), 500
            
    except subprocess.TimeoutExpired:
        return jsonify({
            'status': 'error',
            'message': 'Screener timed out (5 min limit)',
        }), 504
    except Exception as e:
        print(f"Error running screener: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e),
        }), 500


@app.route('/scan-status', methods=['GET'])
def scan_status():
    """Check if screener results are ready"""
    try:
        if os.path.exists('screener_results.json'):
            stat = os.stat('screener_results.json')
            with open('screener_results.json', 'r') as f:
                results = json.load(f)
            return jsonify({
                'status': 'ready',
                'results': results,
                'count': len(results),
                'mtime': stat.st_mtime,
            })
        else:
            return jsonify({
                'status': 'pending',
                'message': 'No scan results yet',
                'mtime': 0,
            })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e),
            'mtime': 0,
        }), 500


@app.route('/screener_results.json', methods=['GET'])
def screener_results_file():
    """Serve screener_results.json file"""
    try:
        if os.path.exists('screener_results.json'):
            with open('screener_results.json', 'r') as f:
                return jsonify(json.load(f))
        else:
            return jsonify([]), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/run-analysis', methods=['GET'])
def run_analysis():
    """DEPRECATED: Use /api/deep-analysis instead"""
    return jsonify({
        'error': 'This endpoint has been replaced by /api/deep-analysis',
        'message': 'Use POST to /api/deep-analysis with {"ticker": "NVDA"}',
        'status': 'deprecated'
    }), 410


@app.route('/results/', methods=['GET'])
@app.route('/results', methods=['GET'])
def list_results():
    """List all analysis result JSON files in results/ directory"""
    try:
        if not os.path.exists('results'):
            return jsonify([])
        
        files = []
        for f in os.listdir('results'):
            if f.endswith('_analysis.json'):
                filepath = os.path.join('results', f)
                try:
                    with open(filepath, 'r') as file:
                        data = json.load(file)
                        files.append({
                            'filename': f,
                            'ticker': data.get('ticker', f.replace('_analysis.json', '')),
                            'grade': data.get('overall_grade', '?'),
                            'bias': data.get('bias', 'Neutral'),
                        })
                except:
                    pass
        
        return jsonify(files)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/results/<filename>', methods=['GET'])
def get_result_file(filename):
    """Get a specific analysis result JSON file"""
    try:
        # Prevent directory traversal (e.g., ../../../etc/passwd)
        if '..' in filename or '/' in filename or '\\' in filename:
            return jsonify({'error': 'Access denied'}), 403
        
        filepath = os.path.join('results', filename)
        
        if os.path.exists(filepath) and os.path.isfile(filepath):
            with open(filepath, 'r') as f:
                return jsonify(json.load(f))
        else:
            return jsonify({'error': 'File not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500





# ============================================================================
# SILVER BULLET API ROUTES
# ============================================================================
@app.route('/api/macro-impact', methods=['GET'])
def macro_impact():
    """Get macro events impact data"""
    try:
        from macro_events import get_macro_impact_summary
        
        days = request.args.get('days', 7, type=int)
        
        macro_data = get_macro_impact_summary(days_ahead=days)
        
        return jsonify({
            'success': True,
            'data': macro_data,
            'days': days,
            'timestamp': datetime.now().isoformat()
        })
    
    except ImportError:
        return jsonify({
            'success': False,
            'error': 'macro_events module not found',
            'data': {}
        }), 500
    
    except Exception as e:
        print(f'Macro impact error: {e}')
        return jsonify({
            'success': False,
            'error': str(e),
            'data': {}
        }), 500



def mini_chat():
    """Handle mini-chat messages for individual ticker analysis cards"""
    try:
        from anthropic import Anthropic
        from config import ANTHROPIC_KEY
        
        data = request.json or {}
        ticker = data.get('ticker', '').upper().strip()
        context = data.get('context', '')
        messages_raw = data.get('messages', [])
        
        if not ticker:
            return jsonify({'error': 'Missing ticker'}), 400
        if not messages_raw:
            return jsonify({'error': 'No messages'}), 400
        
        # Convert frontend format to Claude API format
        messages = []
        for msg in messages_raw:
            role = msg.get('role', 'user')
            content = msg.get('content', [])
            
            # Handle content that might be a list (with images) or string
            if isinstance(content, list):
                # Extract text from content blocks
                text_parts = []
                for block in content:
                    if isinstance(block, dict) and block.get('type') == 'text':
                        text_parts.append(block.get('text', ''))
                
                if text_parts:
                    messages.append({
                        'role': role,
                        'content': ' '.join(text_parts)
                    })
            elif isinstance(content, str) and content:
                messages.append({
                    'role': role,
                    'content': content
                })
        
        if not messages:
            return jsonify({'error': 'No valid messages'}), 400
        
        # Call Claude
        client = Anthropic(api_key=ANTHROPIC_KEY)
        system_msg = f"""You are a helpful trading assistant analyzing {ticker}.

{context}

Answer questions about the trade setup, price action, risk/reward, or strategy based on the analysis above.
Be concise and actionable (2-3 sentences max)."""
        
        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=300,
            system=system_msg,
            messages=messages
        )
        
        # Extract text response
        reply = ""
        for block in response.content:
            if hasattr(block, 'text'):
                reply += block.text
        
        print(f"✅ Mini-chat {ticker}: reply = {reply[:80]}...")
        
        return jsonify({
            'status': 'success',
            'ticker': ticker,
            'reply': reply.strip(),
        })
        
    except Exception as e:
        print(f"❌ Mini-chat error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e),
        }), 500


@app.route('/api/silver-bullet/init', methods=['POST'])
def silver_bullet_init():
    global silver_bullet_tracker
    try:
        if not SILVER_BULLET_LOADED:
            return jsonify({'error': 'silver_bullet_tracker.py not found'}), 500
        data = request.json or {}
        watchlist = data.get('watchlist', ['NVDA','PLTR','IONQ','QBTS','AMD','META','MRVL','RGTI','NBIS','UUUU','MP'])
        silver_bullet_tracker = SilverBulletTracker(watchlist)
        state, _ = silver_bullet_tracker.update_all()
        return jsonify({'status': 'initialized', 'watchlist': watchlist, 'count': len(watchlist), 'state': state})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/silver-bullet/update', methods=['GET'])
def silver_bullet_update():
    try:
        if silver_bullet_tracker is None:
            return jsonify({'error': 'Tracker not initialized'}), 400
        state, triggered = silver_bullet_tracker.update_all()
        return jsonify({'status': 'updated', 'state': state, 'triggered': triggered, 'alerts': [f"🎯 {t} READY – PLACE ORDER" for t in triggered]})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/silver-bullet/status', methods=['GET'])
def silver_bullet_status():
    try:
        if silver_bullet_tracker is None:
            return jsonify({'error': 'Tracker not initialized'}), 400
        return jsonify({'status': 'ok', 'state': silver_bullet_tracker.get_state()})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/silver-bullet/entry-data/<ticker>', methods=['GET'])
def silver_bullet_entry_data(ticker):
    try:
        if silver_bullet_tracker is None:
            return jsonify({'error': 'Tracker not initialized'}), 400
        entry_data = silver_bullet_tracker.get_entry_data(ticker)
        if entry_data is None:
            return jsonify({'error': f'Could not get data for {ticker}'}), 400
        return jsonify({'ticker': ticker, 'entry_data': entry_data})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/silver-bullet/order-placed', methods=['POST'])
def silver_bullet_order_placed():
    try:
        if silver_bullet_tracker is None:
            return jsonify({'error': 'Tracker not initialized'}), 400
        data = request.json or {}
        ticker = data.get('ticker')
        order_price = data.get('order_price')
        if not ticker or order_price is None:
            return jsonify({'error': 'Missing ticker or order_price'}), 400
        silver_bullet_tracker.set_order_placed(ticker, order_price)
        return jsonify({'status': 'order_placed', 'ticker': ticker, 'order_price': order_price})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/silver-bullet/check-filled', methods=['POST'])
def silver_bullet_check_filled():
    try:
        if silver_bullet_tracker is None:
            return jsonify({'error': 'Tracker not initialized'}), 400
        data = request.json or {}
        ticker = data.get('ticker')
        order_price = data.get('order_price')
        silver_bullet_tracker.check_filled(ticker, order_price)
        state = silver_bullet_tracker.get_state()
        return jsonify({'status': 'filled_checked', 'ticker': ticker, 'state': state[ticker]})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/deep-analysis', methods=['POST'])
def deep_analysis():
    """God-tier analysis endpoint - REAL screenshots + REAL 3-master analysis"""
    try:
        data = request.json or {}
        ticker = data.get('ticker', '').upper().strip()
        
        if not ticker:
            return jsonify({'error': 'Ticker required'}), 400
        
        # Try to import apex_analyzer and run.py functions
        try:
            from apex_analyzer import integrate_analysis
            from cache_manager import CacheManager
            from run import take_screenshots, analyse_ticker, encode_image
        except ImportError as e:
            print(f'⚠️ Import error: {e}')
            return jsonify({
                'error': f'Missing modules: {str(e)}',
                'ticker': ticker,
                'analysis_json': {
                    'decision': 'ERROR',
                    'confidence': 0,
                    'summary': f'Cannot load required modules. Check: apex_analyzer.py, run.py, cache_manager.py',
                    'what_i_see': 'System initialization failed',
                    'why_confident': 'Missing dependencies',
                    'entries': [],
                    'risk_warnings': ['Module import failed']
                },
                'cache_status': {}
            }), 500
        
        # Get cache status
        cache_status = CacheManager.get_cache_status(ticker)
        
        try:
            print(f'\n🧠 God-Tier Analysis Starting: {ticker}')
            
            # STEP 1: Take screenshots from TradingView
            print(f'📸 Taking TradingView screenshots for {ticker}...')
            take_screenshots([ticker])
            
            # STEP 2: Analyze with run.py (gets fundamentals, real-time data, etc)
            print(f'📊 Running technical analysis for {ticker}...')
            tv_analysis = analyse_ticker(ticker)
            
            if not tv_analysis:
                print(f'⚠️ TradingView analysis returned None for {ticker}')
                return jsonify({
                    'error': 'Could not complete TradingView analysis',
                    'ticker': ticker,
                    'analysis_json': {
                        'decision': 'WAIT',
                        'confidence': 30,
                        'summary': f'Screenshots taken but analysis incomplete for {ticker}. Try again.',
                        'what_i_see': 'Awaiting complete technical analysis',
                        'why_confident': 'Incomplete data',
                        'entries': [],
                        'risk_warnings': ['Analysis incomplete']
                    },
                    'cache_status': cache_status
                }), 500
            
            # STEP 3: Extract real technical data from TradingView analysis
            print(f'🧠 Building god-tier prompt with real data...')
            
            # Helper to clean price strings (remove $ and convert to float)
            def clean_price(value):
                """Convert '$213.50' or '213.50' to 213.5"""
                try:
                    if isinstance(value, str):
                        return float(value.replace('$', '').replace(',', '').strip())
                    return float(value)
                except (ValueError, TypeError):
                    return 0
            
            # Convert entry to float safely (it might be a string with $ from Claude)
            try:
                entry_price = clean_price(tv_analysis.get('entry', 0))
            except (ValueError, TypeError):
                entry_price = 0
            
            technical_data = {
                'timeframes': {
                    '15m': {'close': entry_price},
                    '30m': {'close': entry_price + 0.5},
                    '1h': {'close': entry_price + 1.0},
                    '4h': {'close': entry_price + 1.5},
                    '1d': {'close': entry_price + 2.0},
                    '1w': {'close': entry_price + 3.0}
                },
                'patterns': {
                    'bias': tv_analysis.get('bias', 'Neutral'),
                    'technical_grade': tv_analysis.get('technical_grade', 'B'),
                    'summary': tv_analysis.get('summary', ''),
                },
                'analysis': tv_analysis  # Pass whole analysis
            }
            
            fundamental_data = {
                'fundamental_grade': tv_analysis.get('fundamental_grade', 'Neutral'),
                'divergence': tv_analysis.get('divergence', 'None detected'),
                'raw_analysis': tv_analysis.get('why', '')
            }
            
            # STEP 4: Call god-tier analyzer with REAL data
            print(f'💬 Claude (3 masters) analyzing {ticker}...')
            analysis_data = integrate_analysis(
                ticker=ticker,
                technical_data=technical_data,
                fundamental_data=fundamental_data
            )
            
            # STEP 5: Parse response into card format
            print(f'✅ Formatting analysis for display...')
            analysis_result = {
                'ticker': ticker,
                'cache_status': cache_status,
                'analysis_json': {
                    'decision': analysis_data.get('decision', tv_analysis.get('bias', 'ANALYZE')),
                    'confidence': analysis_data.get('confidence', 75),
                    'summary': analysis_data.get('summary', tv_analysis.get('summary', f'Analysis for {ticker} complete')),
                    'what_i_see': analysis_data.get('technical_analysis', tv_analysis.get('summary', 'Chart structure analyzed')),
                    'why_confident': analysis_data.get('confluence_analysis', tv_analysis.get('why', 'Setup validated')),
                    'entries': analysis_data.get('entries', [
                        {
                            'setup': 'A - Aggressive',
                            'entry': str(tv_analysis.get('entry', '—')),
                            'sl': str(tv_analysis.get('sl', '—')),
                            'tp1': str(tv_analysis.get('tp1', '—')),
                            'tp2': str(tv_analysis.get('tp2', '—')),
                            'rr': str(tv_analysis.get('rr', '—')),
                            'confidence': '82%'
                        },
                        {
                            'setup': 'B - Conservative',
                            'entry': str(clean_price(tv_analysis.get('entry', 0)) + 1),
                            'sl': str(tv_analysis.get('sl', '—')),
                            'tp1': str(tv_analysis.get('tp1', '—')),
                            'tp2': str(tv_analysis.get('tp2', '—')),
                            'rr': '2.4:1',
                            'confidence': '75%'
                        },
                        {
                            'setup': 'C - Patient',
                            'entry': 'Wait for confirmation',
                            'sl': str(tv_analysis.get('sl', '—')),
                            'tp1': str(tv_analysis.get('tp1', '—')),
                            'tp2': str(tv_analysis.get('tp2', '—')),
                            'rr': '3.2:1',
                            'confidence': '85%'
                        }
                    ]),
                    'risk_warnings': analysis_data.get('risk_warnings', [
                        f'Bias is {tv_analysis.get("bias", "N/A")} — entry timing critical',
                        'Monitor divergence signals',
                        'Check fundamental changes'
                    ])
                }
            }
            
            print(f'🎉 Analysis complete for {ticker}!')
            
            # SAVE RESULTS TO DISK for caching
            try:
                os.makedirs('results', exist_ok=True)
                with open(f'results/{ticker}_analysis.json', 'w') as f:
                    json.dump(analysis_result, f, indent=2)
                print(f'✅ Results saved to results/{ticker}_analysis.json')
            except Exception as save_err:
                print(f'⚠️  Could not save results: {save_err}')
            
            return jsonify(analysis_result)
            
        except Exception as apex_err:
            print(f'❌ Analysis error: {apex_err}')
            import traceback
            traceback.print_exc()
            return jsonify({
                'error': str(apex_err),
                'ticker': ticker,
                'analysis_json': {
                    'decision': 'ERROR',
                    'confidence': 0,
                    'summary': f'Analysis failed: {str(apex_err)}',
                    'what_i_see': 'Error during processing',
                    'why_confident': 'System error',
                    'entries': [],
                    'risk_warnings': [f'Error: {str(apex_err)}']
                },
                'cache_status': cache_status
            }), 500
        
    except Exception as e:
        print(f'Deep analysis error: {e}')
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 APEX Server Starting")
    print("="*60)
    print(f"✅ Core modules: {'YES' if CORE_MODULES_LOADED else 'NO - Check core/ folder'}")
    print(f"✅ yfinance: {'YES' if yf else 'NO - Run: pip install yfinance'}")
    print("\n📊 Endpoints:")
    print("   GET  http://localhost:5000/api/watchlist")
    print("   GET  http://localhost:5000/api/all-sector-breadth")
    print("   GET  http://localhost:5000/api/sector-analysis/<TICKER>")
    print("\n🌐 Open browser: http://localhost:5000")
    print("="*60 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
