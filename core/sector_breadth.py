"""
Sector Breadth Calculator
Measures sector health by % of stocks up vs down
"""

from .sector_data import SECTOR_MAPPING


def get_sector_breadth(sector_name, stock_data, timeframe='1d'):
    """
    Calculate breadth for a sector.
    
    Args:
        sector_name: Sector key (e.g., 'AI_CHIPS')
        stock_data: Dict of ticker -> price_change_pct
                   Example: {'NVDA': 6.26, 'AMD': -1.16, 'AMAT': 1.80}
        timeframe: '1d', '5d', '1m', etc. (for logging purposes)
    
    Returns:
        Dict with:
        {
            'sector': 'AI_CHIPS',
            'green': 3,
            'red': 2,
            'neutral': 0,
            'total': 5,
            'breadth_pct': 60.0,
            'signal': 'STRONG',  # STRONG (60%+), MIXED (40-59%), WEAK (<40%)
            'timeframe': '1d',
            'stocks': {
                'NVDA': {'price_change': 6.26, 'status': 'green'},
                ...
            }
        }
    """
    
    if sector_name not in SECTOR_MAPPING:
        return {
            'error': f'Sector {sector_name} not found',
            'breadth_pct': 0,
            'signal': 'ERROR'
        }
    
    sector_stocks = SECTOR_MAPPING[sector_name]['stocks']
    
    green = 0
    red = 0
    neutral = 0
    stocks_detail = {}
    
    for stock in sector_stocks:
        change = stock_data.get(stock, 0)
        
        if change > 0.01:  # Small buffer to avoid floating point issues
            green += 1
            status = 'green'
        elif change < -0.01:
            red += 1
            status = 'red'
        else:
            neutral += 1
            status = 'neutral'
        
        stocks_detail[stock] = {
            'price_change': change,
            'status': status
        }
    
    total = len(sector_stocks)
    
    # Calculate breadth percentage (green count / total)
    breadth_pct = (green / total * 100) if total > 0 else 0
    
    # Determine signal strength
    if breadth_pct >= 60:
        signal = 'STRONG'
    elif breadth_pct >= 40:
        signal = 'MIXED'
    else:
        signal = 'WEAK'
    
    return {
        'sector': sector_name,
        'sector_name': SECTOR_MAPPING[sector_name]['name'],
        'green': green,
        'red': red,
        'neutral': neutral,
        'total': total,
        'breadth_pct': round(breadth_pct, 2),
        'signal': signal,
        'timeframe': timeframe,
        'stocks': stocks_detail
    }


def calculate_multi_sector_breadth(stock_data, sectors=None):
    """
    Calculate breadth for multiple sectors at once.
    
    Args:
        stock_data: Dict of ticker -> price_change_pct
        sectors: List of sector names, or None for all sectors
    
    Returns:
        Dict of sector_name -> breadth_data
    """
    if sectors is None:
        sectors = list(SECTOR_MAPPING.keys())
    
    results = {}
    for sector in sectors:
        results[sector] = get_sector_breadth(sector, stock_data)
    
    return results


def get_sector_momentum(stock_data, sector_name):
    """
    Calculate average momentum for a sector.
    
    Args:
        stock_data: Dict of ticker -> price_change_pct
        sector_name: Which sector
    
    Returns:
        Dict with avg_change, momentum_score, direction
    """
    if sector_name not in SECTOR_MAPPING:
        return {'error': f'Sector {sector_name} not found'}
    
    sector_stocks = SECTOR_MAPPING[sector_name]['stocks']
    changes = [stock_data.get(stock, 0) for stock in sector_stocks]
    
    if not changes:
        return {'avg_change': 0, 'momentum_score': 0}
    
    avg_change = sum(changes) / len(changes)
    
    # Momentum score: -100 (all down) to +100 (all up)
    momentum_score = (avg_change / 5) * 100  # Normalize to typical 5% range
    momentum_score = max(-100, min(100, momentum_score))  # Clamp to ±100
    
    if momentum_score > 2:
        direction = 'UP'
    elif momentum_score < -2:
        direction = 'DOWN'
    else:
        direction = 'NEUTRAL'
    
    return {
        'sector': sector_name,
        'avg_change': round(avg_change, 2),
        'momentum_score': round(momentum_score, 1),
        'direction': direction
    }


def get_strongest_sector(stock_data, sector_list=None):
    """
    Find the sector with highest breadth.
    
    Returns:
        Dict with sector name, breadth %, and signal
    """
    if sector_list is None:
        sector_list = list(SECTOR_MAPPING.keys())
    
    breadth_results = calculate_multi_sector_breadth(stock_data, sector_list)
    
    strongest = max(
        breadth_results.items(),
        key=lambda x: x[1].get('breadth_pct', 0)
    )
    
    return {
        'sector': strongest[0],
        'breadth_pct': strongest[1]['breadth_pct'],
        'signal': strongest[1]['signal'],
        'green': strongest[1]['green'],
        'total': strongest[1]['total']
    }
