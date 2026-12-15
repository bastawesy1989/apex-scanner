import json
import os
from datetime import datetime

class WatchlistManager:
    """
    Manages trading watchlist with persistent JSON storage.
    Handles add/remove/update tickers and organize by sector.
    """
    
    def __init__(self, db_file=None):
        """
        Initialize watchlist manager.
        
        Args:
            db_file: Path to JSON database. If None, uses default in script directory.
        """
        if db_file is None:
            # Auto-find file relative to this script
            script_dir = os.path.dirname(os.path.abspath(__file__))
            db_file = os.path.join(script_dir, 'watchlist_db.json')
        
        self.db_file = db_file
        self.data = self.load()
    
    def load(self):
        """Load watchlist from JSON file."""
        try:
            if os.path.exists(self.db_file):
                with open(self.db_file, 'r') as f:
                    return json.load(f)
            else:
                # Create default structure if file doesn't exist
                return {
                    'watchlist': [],
                    'sectors': {},
                    'last_updated': datetime.now().isoformat()
                }
        except json.JSONDecodeError as e:
            print(f"❌ Error reading watchlist JSON: {e}")
            return {'watchlist': [], 'sectors': {}, 'last_updated': None}
        except Exception as e:
            print(f"❌ Unexpected error loading watchlist: {e}")
            return {'watchlist': [], 'sectors': {}, 'last_updated': None}
    
    def save(self):
        """Save watchlist to JSON file."""
        try:
            self.data['last_updated'] = datetime.now().isoformat()
            os.makedirs(os.path.dirname(self.db_file), exist_ok=True)
            with open(self.db_file, 'w') as f:
                json.dump(self.data, f, indent=2)
            return True
        except Exception as e:
            print(f"❌ Error saving watchlist: {e}")
            return False
    
    def add_ticker(self, ticker, sector=None, notes=''):
        """
        Add ticker to watchlist.
        
        Args:
            ticker: Stock ticker (e.g., 'NVDA')
            sector: Sector classification (e.g., 'AI_CHIPS')
            notes: Optional notes/entry strategy
        
        Returns:
            Dict with status and ticker
        """
        ticker = ticker.upper().strip()
        
        # Check if already exists
        if any(t['ticker'] == ticker for t in self.data['watchlist']):
            return {'status': 'already_exists', 'ticker': ticker}
        
        # Add new ticker
        self.data['watchlist'].append({
            'ticker': ticker,
            'sector': sector or 'UNCATEGORIZED',
            'notes': notes,
            'added_date': datetime.now().isoformat()
        })
        
        self.save()
        return {'status': 'added', 'ticker': ticker}
    
    def remove_ticker(self, ticker):
        """
        Remove ticker from watchlist.
        
        Returns:
            Dict with status and ticker
        """
        ticker = ticker.upper().strip()
        initial_count = len(self.data['watchlist'])
        self.data['watchlist'] = [
            t for t in self.data['watchlist'] if t['ticker'] != ticker
        ]
        
        if len(self.data['watchlist']) < initial_count:
            self.save()
            return {'status': 'removed', 'ticker': ticker}
        else:
            return {'status': 'not_found', 'ticker': ticker}
    
    def get_watchlist(self):
        """Get entire watchlist as list of dicts."""
        return self.data['watchlist']
    
    def get_by_sector(self, sector):
        """
        Get all tickers in a specific sector.
        
        Returns:
            List of ticker dicts in that sector
        """
        return [t for t in self.data['watchlist'] if t.get('sector') == sector]
    
    def update_notes(self, ticker, notes):
        """
        Update notes for a ticker.
        
        Returns:
            Dict with status
        """
        ticker = ticker.upper().strip()
        for t in self.data['watchlist']:
            if t['ticker'] == ticker:
                t['notes'] = notes
                self.save()
                return {'status': 'updated', 'ticker': ticker, 'notes': notes}
        
        return {'status': 'not_found', 'ticker': ticker}
    
    def get_sectors(self):
        """Get list of all sectors in watchlist."""
        sectors = set()
        for ticker in self.data['watchlist']:
            if ticker.get('sector'):
                sectors.add(ticker['sector'])
        return sorted(list(sectors))
    
    def update_sector(self, ticker, sector):
        """Update sector for a ticker."""
        ticker = ticker.upper().strip()
        for t in self.data['watchlist']:
            if t['ticker'] == ticker:
                t['sector'] = sector
                self.save()
                return {'status': 'updated', 'ticker': ticker, 'sector': sector}
        
        return {'status': 'not_found', 'ticker': ticker}
