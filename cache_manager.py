import json
import os
from datetime import datetime, timedelta
import hashlib

CACHE_DIR = "cache"
MACRO_CACHE_FILE = os.path.join(CACHE_DIR, "macro_cache.json")
ANALYSIS_CACHE_DIR = os.path.join(CACHE_DIR, "analysis")

# Create directories if not exist
os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(ANALYSIS_CACHE_DIR, exist_ok=True)

class CacheManager:
    
    @staticmethod
    def is_cache_fresh(cache_file, max_age_days=999999):
        """Check if cache file exists (no auto-expiry - manual refresh only)"""
        # Set max_age_days to 999999 (27 years) = essentially never auto-expire
        # Cache will only be refreshed when user clicks "Refresh" button
        if not os.path.exists(cache_file):
            return False
        
        file_time = os.path.getmtime(cache_file)
        file_age = datetime.now() - datetime.fromtimestamp(file_time)
        
        return file_age.total_seconds() < (max_age_days * 24 * 3600)
    
    @staticmethod
    def get_macro_cache():
        """Get cached macro events (no auto-expiry - manual refresh only)"""
        if CacheManager.is_cache_fresh(MACRO_CACHE_FILE):
            try:
                with open(MACRO_CACHE_FILE, 'r') as f:
                    data = json.load(f)
                    age_hours = (datetime.now() - datetime.fromisoformat(data['timestamp'])).total_seconds() / 3600
                    print(f"✅ Using cached macro events ({age_hours:.1f}h old)")
                    return data['data'], 'cached', age_hours
            except Exception as e:
                print(f"⚠️  Cache read error: {e}")
                return None, 'error', None
        
        print("❌ No macro cache found")
        return None, 'not_found', None
    
    @staticmethod
    def save_macro_cache(data):
        """Save macro events to cache"""
        try:
            cache_data = {
                'timestamp': datetime.now().isoformat(),
                'data': data
            }
            with open(MACRO_CACHE_FILE, 'w') as f:
                json.dump(cache_data, f, indent=2)
            print(f"✅ Macro cache saved")
            return True
        except Exception as e:
            print(f"❌ Cache save error: {e}")
            return False
    
    @staticmethod
    def get_analysis_cache(ticker):
        """Get cached analysis (no auto-expiry - manual refresh only)"""
        cache_file = os.path.join(ANALYSIS_CACHE_DIR, f"{ticker}_cache.json")
        
        if CacheManager.is_cache_fresh(cache_file):
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                    age_hours = (datetime.now() - datetime.fromisoformat(data['timestamp'])).total_seconds() / 3600
                    print(f"✅ Using cached {ticker} analysis ({age_hours:.1f}h old)")
                    return data['data'], 'cached', age_hours
            except Exception as e:
                print(f"⚠️  Analysis cache read error: {e}")
                return None, 'error', None
        
        return None, 'not_found', None
    
    @staticmethod
    def save_analysis_cache(ticker, data):
        """Save analysis to cache"""
        try:
            cache_file = os.path.join(ANALYSIS_CACHE_DIR, f"{ticker}_cache.json")
            cache_data = {
                'timestamp': datetime.now().isoformat(),
                'data': data
            }
            with open(cache_file, 'w') as f:
                json.dump(cache_data, f, indent=2)
            print(f"✅ {ticker} analysis cache saved")
            return True
        except Exception as e:
            print(f"❌ Analysis cache save error: {e}")
            return False
    
    @staticmethod
    def clear_all_caches():
        """Clear all cache files"""
        try:
            if os.path.exists(MACRO_CACHE_FILE):
                os.remove(MACRO_CACHE_FILE)
            
            for file in os.listdir(ANALYSIS_CACHE_DIR):
                if file.endswith('_cache.json'):
                    os.remove(os.path.join(ANALYSIS_CACHE_DIR, file))
            
            print("✅ All caches cleared")
            return True
        except Exception as e:
            print(f"❌ Cache clear error: {e}")
            return False
    
    @staticmethod
    def get_cache_status(ticker):
        """Get status of both macro and analysis cache"""
        macro_status = 'unknown'
        macro_age = None
        
        if CacheManager.is_cache_fresh(MACRO_CACHE_FILE, max_age_days=10):
            try:
                with open(MACRO_CACHE_FILE, 'r') as f:
                    data = json.load(f)
                    macro_age = (datetime.now() - datetime.fromisoformat(data['timestamp'])).total_seconds() / 3600
                    macro_status = 'fresh'
            except:
                macro_status = 'error'
        else:
            macro_status = 'stale'
        
        analysis_status = 'unknown'
        analysis_age = None
        cache_file = os.path.join(ANALYSIS_CACHE_DIR, f"{ticker}_cache.json")
        
        if CacheManager.is_cache_fresh(cache_file, max_age_days=5):
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                    analysis_age = (datetime.now() - datetime.fromisoformat(data['timestamp'])).total_seconds() / 3600
                    analysis_status = 'fresh'
            except:
                analysis_status = 'error'
        else:
            analysis_status = 'stale'
        
        return {
            'macro': macro_status,
            'macro_age_hours': macro_age,
            'analysis': analysis_status,
            'analysis_age_hours': analysis_age
        }
