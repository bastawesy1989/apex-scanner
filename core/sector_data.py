"""
APEX Sector Mapping
Groups stocks by sector and tier (leadership/follower structure)
"""

SECTOR_MAPPING = {
    'AI_CHIPS': {
        'name': 'AI Semiconductors',
        'description': 'GPU/CPU designers and fabless companies',
        'stocks': ['NVDA', 'AMD', 'AMAT', 'LRCX', 'TSM', 'MRVL', 'QCOM'],
        'tiers': {
            'TIER1': ['NVDA', 'AMD'],  # Leaders - GPU designers
            'TIER2': ['AMAT', 'LRCX', 'TSM'],  # Equipment & foundry
            'TIER3': ['MRVL', 'QCOM']  # Secondary players
        }
    },
    
    'AI_INFRASTRUCTURE': {
        'name': 'AI Infrastructure',
        'description': 'Data centers, cooling, networking for AI',
        'stocks': ['CRWV', 'NBIS', 'VRT', 'SMCI', 'APLD', 'EQIX', 'DLR'],
        'tiers': {
            'TIER1': ['CRWV', 'NBIS'],  # Pure-play infrastructure
            'TIER2': ['VRT', 'SMCI', 'APLD'],  # Builders & suppliers
            'TIER3': ['EQIX', 'DLR']  # Data center REITs
        }
    },
    
    'NETWORKING': {
        'name': 'Networking & Connectivity',
        'description': 'Network equipment, switches, routers',
        'stocks': ['AVGO', 'ANET', 'MRVI'],
        'tiers': {
            'TIER1': ['AVGO', 'ANET'],  # Leaders
            'TIER2': ['MRVI']  # Followers
        }
    },
    
    'AI_SOFTWARE': {
        'name': 'AI Software & Platforms',
        'description': 'AI software, analytics, enterprise platforms',
        'stocks': ['PLTR', 'SOUN', 'ONDS', 'SOFI', 'IONQ', 'RGTI'],
        'tiers': {
            'TIER1': ['PLTR'],  # Leader
            'TIER2': ['SOUN', 'ONDS', 'SOFI', 'IONQ', 'RGTI']  # Emerging
        }
    },
    
    'QUANTUM': {
        'name': 'Quantum Computing',
        'description': 'Quantum hardware and software',
        'stocks': ['QBTS', 'QTTB', 'IONQ'],
        'tiers': {
            'TIER1': ['QBTS'],  # Leader
            'TIER2': ['QTTB', 'IONQ']  # Followers
        }
    },
    
    'PRECIOUS_METALS': {
        'name': 'Precious Metals & Gold',
        'description': 'Gold and silver ETCs/ETFs',
        'stocks': ['SGLN', 'SSLN'],
        'tiers': {
            'TIER1': ['SGLN'],  # Gold
            'TIER2': ['SSLN']  # Silver
        }
    },
    
    'MEGA_CAPS': {
        'name': 'Mega Cap Tech',
        'description': 'Large cap tech leaders',
        'stocks': ['MSFT', 'GOOG', 'AMZN', 'TSLA', 'META'],
        'tiers': {
            'TIER1': ['MSFT', 'GOOG', 'AMZN'],  # Leaders
            'TIER2': ['TSLA', 'META']  # High growth
        }
    },
    
    'BITCOIN': {
        'name': 'Bitcoin',
        'description': 'Bitcoin spot ETF and related',
        'stocks': ['IBIT'],
        'tiers': {
            'TIER1': ['IBIT']
        }
    },
    
    'AUTOMOTIVE': {
        'name': 'Automotive',
        'description': 'Auto manufacturers and suppliers',
        'stocks': ['F', 'TSLA'],
        'tiers': {
            'TIER1': ['TSLA'],
            'TIER2': ['F']
        }
    }
}

def get_sector_by_ticker(ticker):
    """Find which sector a ticker belongs to."""
    ticker = ticker.upper()
    for sector_name, sector_data in SECTOR_MAPPING.items():
        if ticker in sector_data['stocks']:
            return sector_name
    return None

def get_tier_for_ticker(ticker):
    """Find the tier (TIER1, TIER2, etc.) for a ticker."""
    ticker = ticker.upper()
    for sector_name, sector_data in SECTOR_MAPPING.items():
        for tier, stocks in sector_data['tiers'].items():
            if ticker in stocks:
                return tier
    return None

def get_stocks_in_tier(sector, tier):
    """Get all stocks in a specific sector/tier."""
    if sector not in SECTOR_MAPPING:
        return []
    return SECTOR_MAPPING[sector]['tiers'].get(tier, [])

def get_all_tiers(sector):
    """Get all tiers for a sector."""
    if sector not in SECTOR_MAPPING:
        return {}
    return SECTOR_MAPPING[sector]['tiers']
