import numpy as np
import pandas as pd

class TechnicalAlgorithms:
    
    @staticmethod
    def fibonacci_levels(swing_low, swing_high):
        """Calculate Fibonacci retracement levels"""
        if swing_low >= swing_high:
            swing_low, swing_high = swing_high, swing_low
        
        diff = swing_high - swing_low
        
        levels = {
            '0%': swing_high,
            '23.6%': swing_high - (diff * 0.236),
            '38.2%': swing_high - (diff * 0.382),
            '50%': swing_high - (diff * 0.50),
            '61.8%': swing_high - (diff * 0.618),
            '78.6%': swing_high - (diff * 0.786),
            '100%': swing_low
        }
        
        return levels
    
    @staticmethod
    def anchored_vwap(swing_low_price, ohlcv_data):
        """
        Calculate Anchored VWAP from a swing low point
        ohlcv_data: list of [open, high, low, close, volume] or dict with these keys
        """
        try:
            if not ohlcv_data or len(ohlcv_data) == 0:
                return None
            
            # Handle different data formats
            if isinstance(ohlcv_data, dict):
                closes = ohlcv_data.get('close', [])
                volumes = ohlcv_data.get('volume', [])
            else:
                closes = [x[3] if isinstance(x, (list, tuple)) else x.get('close') for x in ohlcv_data]
                volumes = [x[4] if isinstance(x, (list, tuple)) else x.get('volume') for x in ohlcv_data]
            
            if not closes or not volumes or len(closes) != len(volumes):
                return None
            
            # Calculate typical price * volume
            tp_volume = [close * vol for close, vol in zip(closes, volumes)]
            
            # VWAP = sum(TP * Volume) / sum(Volume)
            vwap = sum(tp_volume) / sum(volumes) if sum(volumes) > 0 else None
            
            return vwap
        
        except Exception as e:
            print(f"⚠️  AVWAP calculation error: {e}")
            return None
    
    @staticmethod
    def volume_accumulation_score(volume_data, lookback=20):
        """
        Score whether volume is accumulating or distributing
        Returns: score -100 to +100 (-100 = pure distribution, +100 = pure accumulation)
        """
        try:
            if not volume_data or len(volume_data) < lookback:
                return 0
            
            # Get recent volumes and directions
            recent_volumes = volume_data[-lookback:] if len(volume_data) >= lookback else volume_data
            
            # Simple scoring: average volume trend
            # This is simplified - in reality you'd check candle direction + volume
            avg_volume = np.mean(recent_volumes)
            current_volume = recent_volumes[-1] if recent_volumes else 0
            
            if avg_volume > 0:
                volume_ratio = (current_volume - avg_volume) / avg_volume
                score = min(100, max(-100, volume_ratio * 100))
            else:
                score = 0
            
            return score
        
        except Exception as e:
            print(f"⚠️  Volume score error: {e}")
            return 0
    
    @staticmethod
    def detect_ema_reclaim(ohlcv_data, ema_values, timeframe='1h'):
        """
        Detect EMA Reclaim pattern (price testing EMAs from below)
        ema_values: dict with {'21': price, '50': price, '100': price, '200': price}
        Returns: pattern status and analysis
        """
        try:
            if not ohlcv_data or not ema_values:
                return None
            
            # Get current price (close of last candle)
            current_price = None
            if isinstance(ohlcv_data, dict):
                if isinstance(ohlcv_data.get('close'), list):
                    current_price = ohlcv_data['close'][-1]
                else:
                    current_price = ohlcv_data.get('close')
            elif isinstance(ohlcv_data, list) and len(ohlcv_data) > 0:
                current_price = ohlcv_data[-1][3] if isinstance(ohlcv_data[-1], (list, tuple)) else ohlcv_data[-1]
            
            if not current_price:
                return None
            
            # Sort EMAs
            ema_21 = ema_values.get('21', 0)
            ema_50 = ema_values.get('50', 0)
            ema_100 = ema_values.get('100', 0)
            ema_200 = ema_values.get('200', 0)
            
            emas = [
                ('21 EMA', ema_21),
                ('50 EMA', ema_50),
                ('100 EMA', ema_100),
                ('200 EMA', ema_200)
            ]
            
            # Check which EMAs price is testing from below
            testing_emas = []
            reclaim_percentage = 0
            
            for name, ema_val in emas:
                if ema_val and current_price < ema_val:
                    testing_emas.append(name)
            
            if testing_emas:
                # Calculate how much accumulated (how many EMAs tested)
                reclaim_percentage = (len(testing_emas) / 4) * 100
                
                return {
                    'pattern': 'EMA_RECLAIM',
                    'status': f"{len(testing_emas)} EMAs being tested from below",
                    'testing_emas': testing_emas,
                    'reclaim_percentage': reclaim_percentage,
                    'next_ema': testing_emas[-1] if testing_emas else None,
                    'confidence': min(80, 40 + (len(testing_emas) * 10)),
                    'timeframe': timeframe
                }
            else:
                # Price above all EMAs (already broke through or not in reclaim)
                return {
                    'pattern': 'EMA_RECLAIM',
                    'status': 'Price above all EMAs or already reclaimed',
                    'testing_emas': [],
                    'reclaim_percentage': 100,
                    'next_ema': None,
                    'confidence': 0,
                    'timeframe': timeframe
                }
        
        except Exception as e:
            print(f"⚠️  EMA Reclaim detection error: {e}")
            return None
    
    @staticmethod
    def confluence_score(pattern_type, price, fib_levels, avwap=None, volume_score=0, pattern_strength=0.5):
        """
        Calculate confluence score based on multiple factors
        Returns: 0-100 confidence score
        """
        try:
            score = 0
            confluences = 0
            
            # Pattern strength (base)
            score += pattern_strength * 30
            confluences += 1
            
            # Fibonacci confluence
            if fib_levels:
                for level_name, level_price in fib_levels.items():
                    if level_price and abs(price - level_price) < (price * 0.01):  # Within 1%
                        if level_name in ['50%', '61.8%']:
                            score += 20
                            confluences += 1
                            break
            
            # Anchored VWAP confluence
            if avwap and abs(price - avwap) < (price * 0.015):  # Within 1.5%
                score += 15
                confluences += 1
            
            # Volume confluence
            if volume_score > 50:  # Accumulation
                score += 10
                confluences += 1
            
            # Normalize
            final_score = min(100, score)
            
            return {
                'confidence': final_score,
                'confluences': confluences,
                'factors': f"{confluences} confluence factors aligned"
            }
        
        except Exception as e:
            print(f"⚠️  Confluence score error: {e}")
            return {'confidence': 0, 'confluences': 0, 'factors': 'Error calculating'}
