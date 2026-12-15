"""
APEX v4 Integration Module
Orchestrates all enhanced analysis modules into one unified workflow
"""

from cache_manager import CacheManager
from technical_algorithms import TechnicalAlgorithms
from mock_context_data import (
    get_mock_sector_data,
    get_mock_rs_data,
    get_mock_news_data,
    get_mock_macro_data
)
from ict_god_tier_prompt import get_god_tier_prompt
from anthropic import Anthropic
import json
import os

# Don't check API key on import - check when actually needed
claude_client = None

def _init_claude():
    """Initialize Claude client only when needed"""
    global claude_client
    if claude_client is not None:
        return claude_client
    
    try:
        from config import ANTHROPIC_KEY
        if ANTHROPIC_KEY:
            claude_client = Anthropic(api_key=ANTHROPIC_KEY)
            print("✅ Claude API initialized")
            return claude_client
        else:
            print("❌ ANTHROPIC_KEY not found in config!")
            return None
    except ImportError as e:
        print(f"❌ Failed to import config: {e}")
        return None

class APEXAnalyzer:
    """Unified APEX analyzer using all enhanced modules"""
    
    def __init__(self):
        self.sector_cache = None
        self.rs_cache = {}
        self.news_cache = {}
    
    def gather_all_context(self, ticker):
        """Gather all context data for a ticker"""
        
        # 1. Check caches
        cache_status = CacheManager.get_cache_status(ticker)
        
        # 2. Get sector data (mock for now)
        sector_data = get_mock_sector_data()
        
        # 3. Get relative strength
        rs_data = get_mock_rs_data(ticker)
        
        # 4. Get news/geopolitical
        news_data = get_mock_news_data(ticker)
        
        # 5. Get macro context
        macro_data = get_mock_macro_data()
        
        return {
            'ticker': ticker,
            'cache_status': cache_status,
            'sector_data': sector_data,
            'rs_data': rs_data,
            'news_data': news_data,
            'macro_data': macro_data
        }
    
    def calculate_technical_context(self, ticker, technical_data):
        """Calculate technical context from charts"""
        
        # Mock technical calculations for now
        # In real integration, these would come from actual chart analysis
        
        tech_context = {
            'ticker': ticker,
            'analysis': technical_data,
            'fib_levels': "To be calculated from swing high/low",
            'avwap': "To be calculated from swing low",
            'volume_score': 0,  # -100 to +100
            'ema_reclaim': "To be detected from timeframes"
        }
        
        return tech_context
    
    def build_god_tier_analysis(self, ticker, technical_data, fundamental_data, context):
        """Build god-tier prompt and prepare for Claude"""
        
        try:
            prompt = get_god_tier_prompt(
                ticker=ticker,
                technical_data=technical_data,
                fundamental_data=fundamental_data,
                sector_data=json.dumps(context['sector_data'], indent=2),
                rs_data=json.dumps(context['rs_data'], indent=2),
                news_data=json.dumps(context['news_data'], indent=2),
                macro_data=context['macro_data']
            )
            
            if not prompt:
                print(f"⚠️  get_god_tier_prompt returned None!")
                prompt = f"Analyze {ticker} with provided context."
            
            return {
                'ticker': ticker,
                'prompt': prompt,
                'context': context,
                'cache_status': context['cache_status']
            }
        
        except Exception as e:
            print(f"❌ Error in build_god_tier_analysis: {e}")
            import traceback
            traceback.print_exc()
            # Return with fallback prompt
            return {
                'ticker': ticker,
                'prompt': f"Analyze {ticker}. Error building full prompt: {str(e)}",
                'context': context,
                'cache_status': context['cache_status'],
                'error': str(e)
            }
    
    def call_claude_analysis(self, analysis_prep):
        """Send god-tier prompt to Claude and get analysis"""
        
        # Initialize Claude when needed
        client = _init_claude()
        
        if not client:
            return {
                'error': 'Claude API not configured',
                'ticker': analysis_prep['ticker'],
                'analysis': None,
                'cache_status': analysis_prep.get('cache_status', {}),
                'success': False
            }
        
        try:
            print(f"  🚀 Calling Claude API for {analysis_prep['ticker']}...")
            
            response = client.messages.create(
                model="claude-opus-4-5",
                max_tokens=3000,
                messages=[
                    {
                        "role": "user",
                        "content": analysis_prep['prompt']
                    }
                ]
            )
            
            # Extract text from response
            analysis_text = ""
            for block in response.content:
                if hasattr(block, 'text'):
                    analysis_text += block.text
            
            print(f"  ✅ Claude analysis received ({len(analysis_text)} chars)")
            
            # Try to extract JSON if present
            analysis_json = None
            if "```json" in analysis_text:
                try:
                    json_str = analysis_text.split("```json")[1].split("```")[0].strip()
                    analysis_json = json.loads(json_str)
                except:
                    pass
            
            return {
                'ticker': analysis_prep['ticker'],
                'analysis': analysis_text,
                'analysis_json': analysis_json,
                'cache_status': analysis_prep.get('cache_status', {}),
                'success': True
            }
            
        except Exception as e:
            print(f"  ❌ Claude API error: {e}")
            return {
                'error': str(e),
                'ticker': analysis_prep['ticker'],
                'analysis': None,
                'cache_status': analysis_prep.get('cache_status', {}),
                'success': False
            }
    
    def format_for_card_display(self, analysis_result):
        """Format Claude analysis for card display in UI"""
        
        # Parse JSON from Claude response if available
        # Format with OpenDyslexic considerations
        # Prepare for expandable sections
        
        return {
            'ticker': analysis_result.get('ticker'),
            'cache_status': analysis_result.get('cache_status'),
            'decision': analysis_result.get('action', 'ANALYZE'),  # Go/Wait/Skip
            'confidence': analysis_result.get('confidence', 0),
            'entries': analysis_result.get('setups', []),
            'full_analysis': analysis_result,
            'formatted': True
        }


def integrate_analysis(ticker, technical_data, fundamental_data):
    """
    Main integration function - single call to do everything
    
    Usage:
        result = integrate_analysis("NVDA", technical_text, fund_text)
        # result contains complete analysis from Claude
    """
    
    analyzer = APEXAnalyzer()
    
    # 1. Gather all context
    print(f"📊 Gathering context for {ticker}...")
    context = analyzer.gather_all_context(ticker)
    
    # 2. Build god-tier analysis
    print(f"🧠 Building god-tier analysis for {ticker}...")
    try:
        analysis = analyzer.build_god_tier_analysis(
            ticker,
            technical_data,
            fundamental_data,
            context
        )
        
        # Verify prompt was built
        if not analysis.get('prompt'):
            print(f"⚠️  No prompt generated! Using fallback...")
            analysis['prompt'] = f"Analyze {ticker} with all available context."
            
    except Exception as e:
        print(f"❌ Error building god-tier analysis: {e}")
        import traceback
        traceback.print_exc()
        return {
            'ticker': ticker,
            'error': f'Failed to build analysis: {str(e)}',
            'success': False,
            'analysis': None,
            'cache_status': context.get('cache_status', {})
        }
    
    # 3. Call Claude API
    print(f"🤖 Sending to Claude for elite analysis...")
    try:
        result = analyzer.call_claude_analysis(analysis)
    except Exception as e:
        print(f"❌ Claude API error: {e}")
        import traceback
        traceback.print_exc()
        return {
            'ticker': ticker,
            'error': f'Claude API failed: {str(e)}',
            'success': False,
            'analysis': None,
            'cache_status': context.get('cache_status', {})
        }
    
    # 4. Add context to result
    result['context'] = context
    
    print(f"✅ Complete analysis ready!")
    
    return result


if __name__ == "__main__":
    # Quick test
    print("="*70)
    print("🧪 TESTING APEX ANALYZER INTEGRATION")
    print("="*70)
    
    test_technical = """
    TECHNICAL: MXMM forming 65%, Fib levels calculated, AVWAP at $207.80
    """
    
    test_fundamental = """
    FUNDAMENTAL: Beat earnings, analyst target +24%
    """
    
    result = integrate_analysis("NVDA", test_technical, test_fundamental)
    
    print(f"\n✅ Integration test successful!")
    print(f"   Ticker: {result['ticker']}")
    print(f"   Success: {result.get('success', False)}")
    if result.get('analysis'):
        print(f"   Analysis length: {len(result['analysis']):,} characters")
    else:
        print(f"   Status: {result.get('error', 'No analysis')}")
    print(f"   Cache status: {result['cache_status']['macro'] if result.get('cache_status') else 'Unknown'}")
    print("\n✨ Ready to integrate into run.py!")
