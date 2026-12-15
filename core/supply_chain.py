"""
Supply Chain & Tier Analysis
Maps leadership → follower chains within sectors
Helps identify which stocks will move next based on leaders
"""

from .sector_data import SECTOR_MAPPING, get_tier_for_ticker


SUPPLY_CHAIN_LAG = {
    # How many days followers lag behind leaders
    'AI_CHIPS': {
        'TIER1': 0,      # NVDA, AMD move first
        'TIER2': 1-2,    # AMAT, LRCX follow 1-2 days later
        'TIER3': 2-5     # Others follow after
    },
    'AI_INFRASTRUCTURE': {
        'TIER1': 0,
        'TIER2': 1-3,
        'TIER3': 3-7
    },
    'NETWORKING': {
        'TIER1': 0,
        'TIER2': 1-2
    },
    'AI_SOFTWARE': {
        'TIER1': 0,
        'TIER2': 1-3
    }
}


def get_supply_chain_analysis(ticker):
    """
    Analyze a stock's position in the supply chain.
    
    Args:
        ticker: Stock ticker
    
    Returns:
        Dict with:
        {
            'ticker': 'AMAT',
            'sector': 'AI_CHIPS',
            'tier': 'TIER2',
            'tier_name': 'Equipment & Foundry',
            'role': 'FOLLOWER',
            'lag_days': '1-2',
            'leaders': ['NVDA', 'AMD'],
            'peers': ['LRCX', 'TSM'],
            'followers': [],
            'expected_move_trigger': 'NVDA/AMD > 3%',
            'strategy': 'Wait for TIER1 move, then enter AMAT on pullback'
        }
    """
    
    ticker = ticker.upper()
    tier = get_tier_for_ticker(ticker)
    
    if not tier:
        return {'error': f'{ticker} not found in sector mapping'}
    
    # Find sector for this ticker
    sector = None
    for sector_name, data in SECTOR_MAPPING.items():
        if ticker in data['stocks']:
            sector = sector_name
            break
    
    if not sector:
        return {'error': f'{ticker} not found in sector mapping'}
    
    # Get tier info
    sector_tiers = SECTOR_MAPPING[sector]['tiers']
    all_stocks = SECTOR_MAPPING[sector]['stocks']
    
    # Determine role based on tier
    if 'TIER1' in tier:
        role = 'LEADER'
        tier_name = 'Leader - Sets direction'
    elif 'TIER2' in tier:
        role = 'FOLLOWER'
        tier_name = 'Follower - Amplifies move'
    else:
        role = 'INFRASTRUCTURE'
        tier_name = 'Support - Lagging indicator'
    
    # Get tier number for relative positioning
    tier_num = int(tier[-1])
    
    # Find leaders (higher tiers)
    leaders = []
    for t in range(1, tier_num):
        leaders.extend(sector_tiers.get(f'TIER{t}', []))
    
    # Find peers (same tier)
    peers = [s for s in sector_tiers.get(tier, []) if s != ticker]
    
    # Find followers (lower tiers)
    followers = []
    max_tier = max([int(t[-1]) for t in sector_tiers.keys()])
    for t in range(tier_num + 1, max_tier + 1):
        followers.extend(sector_tiers.get(f'TIER{t}', []))
    
    # Get lag info
    lag_range = SUPPLY_CHAIN_LAG.get(sector, {}).get(tier, '0-1')
    
    # Build strategy recommendation
    if role == 'LEADER':
        expected_trigger = f"Earnings, macro news, {sector} rotation"
        strategy = f"AMAT watch {sector} sector. If up >3%, expect followers up next"
    elif role == 'FOLLOWER':
        leader_names = ', '.join(leaders) if leaders else 'TIER1'
        strategy = f"Wait for {leader_names} move > 3%, then {ticker} tends to follow in {lag_range} days"
        expected_trigger = f"{leader_names} moves significantly (>3%)"
    else:
        strategy = f"Watch {ticker} as confirmation after TIER1/TIER2 moves"
        expected_trigger = "Higher tiers move first"
    
    # Adapt strategy message to actual ticker
    if role == 'LEADER':
        strategy = strategy.replace('AMAT', ticker).replace('watch', f'{ticker} leads')
    elif role == 'FOLLOWER':
        strategy = strategy.replace('AMAT', ticker).replace('then', f'then {ticker}')
    else:
        strategy = strategy.replace('AMAT', ticker)
    
    return {
        'ticker': ticker,
        'sector': sector,
        'sector_name': SECTOR_MAPPING[sector]['name'],
        'tier': tier,
        'tier_name': tier_name,
        'role': role,
        'lag_days': lag_range,
        'leaders': leaders,
        'peers': peers,
        'followers': followers,
        'expected_move_trigger': expected_trigger,
        'strategy': strategy
    }


def get_tier_leaders(sector):
    """Get TIER1 stocks for a sector (the leaders)."""
    if sector not in SECTOR_MAPPING:
        return []
    return SECTOR_MAPPING[sector]['tiers'].get('TIER1', [])


def get_next_movers(ticker):
    """
    Based on a stock moving, which stocks should move next?
    
    Returns:
        List of tickers expected to move (ordered by tier)
    """
    analysis = get_supply_chain_analysis(ticker)
    
    if 'error' in analysis:
        return []
    
    # If leader moves, followers come next
    if analysis['role'] == 'LEADER':
        return analysis['followers']
    # If follower moves, other followers might follow, then lower tiers
    elif analysis['role'] == 'FOLLOWER':
        return analysis['followers']
    # If infrastructure moves, it's confirmation
    else:
        return []


def compare_supply_chains(ticker1, ticker2):
    """
    Compare two stocks' positions in supply chain.
    Useful for finding relative value.
    """
    
    analysis1 = get_supply_chain_analysis(ticker1)
    analysis2 = get_supply_chain_analysis(ticker2)
    
    if 'error' in analysis1 or 'error' in analysis2:
        return {'error': 'One or both tickers not found'}
    
    return {
        'ticker1': {
            'ticker': ticker1,
            'sector': analysis1.get('sector'),
            'tier': analysis1.get('tier'),
            'role': analysis1.get('role')
        },
        'ticker2': {
            'ticker': ticker2,
            'sector': analysis2.get('sector'),
            'tier': analysis2.get('tier'),
            'role': analysis2.get('role')
        },
        'same_sector': analysis1.get('sector') == analysis2.get('sector'),
        'same_tier': analysis1.get('tier') == analysis2.get('tier'),
        'comparison': (
            f"{ticker1} ({analysis1.get('role')}) vs {ticker2} ({analysis2.get('role')})" +
            (" - Different sectors" if analysis1.get('sector') != analysis2.get('sector') else "")
        )
    }
