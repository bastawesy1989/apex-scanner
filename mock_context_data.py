def get_mock_sector_data():
    """Mock sector data for testing without network access"""
    return {
        'market_return': 3.5,
        'hottest_sector': 'Technology',
        'coldest_sector': 'Utilities',
        'sectors': {
            'Technology': {'return': 8.2, 'ticker': 'XLK', 'outperformance': 4.7, 'status': 'HOT'},
            'Communications': {'return': 7.1, 'ticker': 'XLC', 'outperformance': 3.6, 'status': 'HOT'},
            'Financials': {'return': 5.3, 'ticker': 'XLF', 'outperformance': 1.8, 'status': 'WARM'},
            'Healthcare': {'return': 2.1, 'ticker': 'XLV', 'outperformance': -1.4, 'status': 'COLD'},
            'Utilities': {'return': 0.8, 'ticker': 'XLU', 'outperformance': -2.7, 'status': 'COLD'}
        },
        'timestamp': '2026-06-15T14:00:00'
    }

def get_mock_rs_data(ticker):
    """Mock relative strength data for testing"""
    rs_data = {
        'NVDA': {
            'ticker': 'NVDA',
            'sector': 'Technology',
            'sector_etf': 'XLK',
            'ticker_return': 8.9,
            'sector_return': 8.2,
            'market_return': 3.5,
            'vs_sector': 0.7,
            'vs_market': 5.4,
            'relative_strength_status': 'OUTPERFORMING (Leading)'
        },
        'MSFT': {
            'ticker': 'MSFT',
            'sector': 'Technology',
            'sector_etf': 'XLK',
            'ticker_return': 7.8,
            'sector_return': 8.2,
            'market_return': 3.5,
            'vs_sector': -0.4,
            'vs_market': 4.3,
            'relative_strength_status': 'MIXED'
        },
        'IONQ': {
            'ticker': 'IONQ',
            'sector': 'Technology',
            'sector_etf': 'XLK',
            'ticker_return': 15.2,
            'sector_return': 8.2,
            'market_return': 3.5,
            'vs_sector': 7.0,
            'vs_market': 11.7,
            'relative_strength_status': 'OUTPERFORMING (Leading)'
        },
        'SOFI': {
            'ticker': 'SOFI',
            'sector': 'Financials',
            'sector_etf': 'XLF',
            'ticker_return': 6.5,
            'sector_return': 5.3,
            'market_return': 3.5,
            'vs_sector': 1.2,
            'vs_market': 3.0,
            'relative_strength_status': 'OUTPERFORMING (Moderate)'
        },
        'SGLN': {
            'ticker': 'SGLN',
            'sector': 'Materials',
            'sector_etf': 'XLB',
            'ticker_return': -2.1,
            'sector_return': -1.5,
            'market_return': 3.5,
            'vs_sector': -0.6,
            'vs_market': -5.6,
            'relative_strength_status': 'UNDERPERFORMING (Moderate)'
        }
    }
    return rs_data.get(ticker.upper(), rs_data['NVDA'])

def get_mock_news_data(ticker):
    """Mock news data for testing"""
    news_data = {
        'NVDA': {
            'ticker': 'NVDA',
            'articles': [
                {
                    'title': 'NVIDIA AI Chip Demand Continues to Surge',
                    'source': 'Reuters',
                    'relevance_score': 95,
                    'published_at': '2026-06-15T10:00:00'
                },
                {
                    'title': 'Taiwan Tensions Raise Semiconductor Supply Concerns',
                    'source': 'Bloomberg',
                    'relevance_score': 75,
                    'published_at': '2026-06-14T15:30:00'
                }
            ],
            'total_articles': 12
        },
        'MSFT': {
            'ticker': 'MSFT',
            'articles': [
                {
                    'title': 'Microsoft Cloud Growth Accelerates',
                    'source': 'TechCrunch',
                    'relevance_score': 88,
                    'published_at': '2026-06-15T09:00:00'
                }
            ],
            'total_articles': 8
        },
        'SOFI': {
            'ticker': 'SOFI',
            'articles': [
                {
                    'title': 'Federal Reserve Signals Potential Rate Cuts',
                    'source': 'CNBC',
                    'relevance_score': 70,
                    'published_at': '2026-06-15T12:00:00'
                }
            ],
            'total_articles': 5
        },
        'SGLN': {
            'ticker': 'SGLN',
            'articles': [
                {
                    'title': 'Gold Prices Fall as Dollar Strengthens',
                    'source': 'MarketWatch',
                    'relevance_score': 85,
                    'published_at': '2026-06-15T11:30:00'
                }
            ],
            'total_articles': 6
        }
    }
    return news_data.get(ticker.upper(), news_data['NVDA'])

def get_mock_macro_data():
    """Mock macro context"""
    return """
MACRO CONTEXT:
├── DXY (Dollar Index): 104.50 ↑ (+0.15%)
│   └── Strong dollar = headwind for tech exports
├── 10-Year Rate: 4.25% (stable, no shock)
├── Fed Policy: Likely rate cuts in Q3 (bullish for growth/tech)
├── Geopolitical:
│   ├── Taiwan tensions: Moderate (TSMC/chip stocks affected)
│   ├── Ukraine/Russia: Ongoing (energy prices elevated)
│   └── US/China: Trade talks, potential tariff relief
├── Market Regime: BULL_TREND (SPY above 200 EMA, making higher highs)
└── Summary: Macro SUPPORTIVE for growth stocks (Fed cuts + stable rates)
"""

# Test function
if __name__ == "__main__":
    print("Testing Mock Data...")
    print("\n✓ Sector Data:")
    sector = get_mock_sector_data()
    print(f"  Hottest: {sector['hottest_sector']} (+{sector['sectors'][sector['hottest_sector']]['outperformance']:.1f}% vs SPX)")
    print(f"  Coldest: {sector['coldest_sector']} ({sector['sectors'][sector['coldest_sector']]['outperformance']:.1f}% vs SPX)")
    
    print("\n✓ RS Data (NVDA):")
    rs = get_mock_rs_data('NVDA')
    print(f"  Return: {rs['ticker_return']:+.1f}%")
    print(f"  vs Sector: {rs['vs_sector']:+.1f}%")
    print(f"  vs Market: {rs['vs_market']:+.1f}%")
    print(f"  Status: {rs['relative_strength_status']}")
    
    print("\n✓ News Data (NVDA):")
    news = get_mock_news_data('NVDA')
    print(f"  Articles found: {len(news['articles'])}")
    print(f"  Top: {news['articles'][0]['title']}")
    
    print("\n✓ Macro Context:")
    print(get_mock_macro_data())
    
    print("\n✅ All mock data working!")
