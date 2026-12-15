"""
Rotation Detector
Identifies when market capital is rotating FROM one stock/sector INTO another
"""


def detect_rotation(stock1, price_change1, stock2, price_change2, threshold_bps=500):
    """
    Detect if money is rotating FROM stock1 INTO stock2.
    
    Args:
        stock1: First ticker (e.g., 'NVDA')
        price_change1: Price change % for stock1
        stock2: Second ticker (e.g., 'AMD')
        price_change2: Price change % for stock2
        threshold_bps: Divergence threshold in basis points (default 500 = 5%)
    
    Returns:
        Dict with:
        {
            'rotation_detected': True/False,
            'from_stock': stock1,
            'to_stock': stock2,
            'divergence_pct': 5.32,
            'divergence_bps': 532,
            'strength': 'STRONG',  # STRONG (>10%), MODERATE (5-10%), WEAK (<5%)
            'recommendation': 'SKIP/SHORT NVDA, BUY AMD',
            'confidence': 0.85  # 0-1 score
        }
    """
    
    # Calculate divergence in percentage points
    divergence_pct = abs(price_change1 - price_change2)
    divergence_bps = int(divergence_pct * 100)  # Convert to basis points
    
    # Determine which stock is outperforming
    if price_change2 > price_change1:
        outperformer = stock2
        underperformer = stock1
        direction = 'INTO'
    else:
        outperformer = stock1
        underperformer = stock2
        direction = 'INTO'
    
    # Check if divergence exceeds threshold
    rotation_detected = divergence_bps >= threshold_bps
    
    # Determine rotation strength
    if divergence_pct > 10:
        strength = 'STRONG'
        confidence = 0.9
    elif divergence_pct > 5:
        strength = 'MODERATE'
        confidence = 0.7
    elif divergence_pct > 2:
        strength = 'WEAK'
        confidence = 0.5
    else:
        strength = 'MINIMAL'
        confidence = 0.2
    
    # Build recommendation
    if rotation_detected:
        recommendation = f"ROTATION DETECTED: Money flowing FROM {underperformer} INTO {outperformer}"
        action = f"SHORT/SKIP {underperformer}, BUY {outperformer}"
    else:
        recommendation = f"No significant rotation between {stock1} and {stock2}"
        action = "HOLD BOTH or EVALUATE"
    
    return {
        'rotation_detected': rotation_detected,
        'from_stock': underperformer,
        'to_stock': outperformer,
        'divergence_pct': round(divergence_pct, 2),
        'divergence_bps': divergence_bps,
        'strength': strength,
        'confidence': confidence,
        'recommendation': recommendation,
        'action': action
    }


def detect_multi_rotation(stock_data, primary_stock, threshold_bps=500):
    """
    Detect rotation FROM primary_stock TO any other stock in stock_data.
    Useful for: "Is capital rotating out of NVDA?"
    
    Args:
        stock_data: Dict of ticker -> price_change_pct
        primary_stock: Stock to check against (e.g., 'NVDA')
        threshold_bps: Rotation threshold in basis points
    
    Returns:
        List of rotation results (highest divergence first)
    """
    primary_change = stock_data.get(primary_stock, 0)
    
    rotations = []
    
    for ticker, change in stock_data.items():
        if ticker == primary_stock:
            continue
        
        result = detect_rotation(primary_stock, primary_change, ticker, change, threshold_bps)
        
        if result['rotation_detected']:
            rotations.append(result)
    
    # Sort by divergence (strongest rotations first)
    rotations.sort(key=lambda x: x['divergence_bps'], reverse=True)
    
    return rotations


def detect_sector_rotation(sector_data1, sector_data2):
    """
    Detect rotation FROM sector1 INTO sector2.
    
    Args:
        sector_data1: Breadth data for sector 1 (from get_sector_breadth)
        sector_data2: Breadth data for sector 2
    
    Returns:
        Dict indicating if rotation is happening
    """
    breadth1 = sector_data1.get('breadth_pct', 0)
    breadth2 = sector_data2.get('breadth_pct', 0)
    
    divergence = abs(breadth1 - breadth2)
    
    rotation_detected = divergence > 20  # 20% breadth divergence
    
    if breadth2 > breadth1:
        from_sector = sector_data1.get('sector')
        to_sector = sector_data2.get('sector')
    else:
        from_sector = sector_data2.get('sector')
        to_sector = sector_data1.get('sector')
    
    return {
        'rotation_detected': rotation_detected,
        'from_sector': from_sector,
        'to_sector': to_sector,
        'breadth_divergence': round(divergence, 1),
        'sector1_breadth': breadth1,
        'sector2_breadth': breadth2,
        'recommendation': f"Capital rotating from {from_sector} to {to_sector}" if rotation_detected else "No sector rotation"
    }


def get_rotation_tier_analysis(sector_data):
    """
    Analyze if rotation is happening WITHIN a sector (Tier 1 vs Tier 2).
    
    Args:
        sector_data: Dict with 'stocks' containing {ticker: {status, price_change}}
    
    Returns:
        Dict showing tier-level rotation
    """
    # This is a simplified version - you'd need tier info passed in
    # Just shows how to structure tier rotation analysis
    
    return {
        'sector_rotation': 'Feature in development',
        'tier1_strength': 'N/A',
        'tier2_strength': 'N/A'
    }
