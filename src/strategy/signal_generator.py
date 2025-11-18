"""
MAX PAIN Trading Strategy - Signal Generator

This module generates entry signals based on:
1. Max OI Strike: Strike with maximum combined OI (call + put) with ≥20% dominance
2. Price Proximity: Spot is within 1-1.5% of Max OI strike
3. IV Condition: ATM IV is decreasing or stable (optional)

Uses day-before-expiry data for signal generation (daily data only).

Note: After analysis, Max OI strike performs much better than MAX PAIN (financial loss method)
for predicting settlement price. This strategy uses Max OI with dominance threshold.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
import sys
from pathlib import Path

# Add utils to path
utils_path = Path(__file__).parent.parent / 'utils'
sys.path.insert(0, str(utils_path))

from max_pain_calculator import MaxPainCalculator


class MAXPainSignalGenerator:
    """
    Generates entry signals for MAX PAIN straddle trading strategy.
    """
    
    def __init__(
        self,
        proximity_threshold: float = 0.015,    # 1.5%
        wing_distance: int = 300,              # ±300 points for wings
        oi_dominance_threshold: float = 1.2,   # 20% higher = 1.2x
        require_round_number: bool = False     # Require round number strike (ends in 00 or 50)
    ):
        """
        Initialize signal generator.
        
        Args:
            proximity_threshold: Maximum distance from Max OI strike (default 0.015 = 1.5%)
            wing_distance: Distance for OTM wings in points (default 300)
            oi_dominance_threshold: Minimum OI dominance ratio (default 1.2 = 20% higher)
            require_round_number: If True, only signals on round number strikes (default False)
        """
        self.proximity_threshold = proximity_threshold
        self.wing_distance = wing_distance
        self.oi_dominance_threshold = oi_dominance_threshold
        self.require_round_number = require_round_number
        self.max_pain_calculator = MaxPainCalculator()  # Keep for reference/comparison
    
    def generate_signal(
        self,
        df: pd.DataFrame,
        expiry: datetime,
        lookback_days: int = 2
    ) -> Dict:
        """
        Generate entry signal for given expiry using day-before-expiry data.
        
        Args:
            df: Option chain dataframe with columns: date, expiry, strike, call_oi, put_oi, 
                combined_oi, spot_price, call_price, put_price
            expiry: Expiry date
            lookback_days: Days to look back for IV comparison (default 2)
        
        Returns:
            Dictionary with signal details
        """
        # Get data from day before expiry (for daily data)
        entry_data = self._get_day_before_expiry_data(df, expiry)
        
        if entry_data is None or len(entry_data) == 0:
            return self._create_no_signal_result(
                expiry, reason="No data available for day before expiry"
            )
        
        # 1. Calculate Max OI strike (with dominance threshold)
        max_oi_result = self._calculate_max_oi_strike(entry_data)
        
        if not max_oi_result['passed']:
            return self._create_no_signal_result(
                expiry,
                reason=f"Max OI calculation failed: {max_oi_result['reason']}"
            )
        
        max_oi_strike = max_oi_result['max_oi_strike']
        
        # 2. Check price proximity
        proximity_result = self._check_price_proximity(
            entry_data, max_oi_strike
        )
        
        if not proximity_result['passed']:
            return self._create_no_signal_result(
                expiry,
                reason=f"Price proximity failed: {proximity_result['reason']}"
            )
        
        # 3. Check IV condition (if IV data available)
        iv_result = self._check_iv_condition(
            df, expiry, lookback_days
        )
        
        # Aggregate signal
        signal = self._aggregate_signal(
            max_oi_result, proximity_result, iv_result, expiry
        )
        
        return signal
    
    def _get_day_before_expiry_data(
        self,
        df: pd.DataFrame,
        expiry: datetime
    ) -> Optional[pd.DataFrame]:
        """
        Get option chain data from day before expiry.
        
        CRITICAL: Only uses data BEFORE expiry - NO FUTURE DATA.
        This ensures no look-ahead bias for walk-forward validation.
        
        Uses daily data from the trading day before expiry.
        """
        # Filter for expiry
        expiry_data = df[df['expiry'] == expiry].copy()
        
        if len(expiry_data) == 0:
            return None
        
        # CRITICAL: Only use data BEFORE expiry (never future or expiry day)
        # Filter to only include dates strictly before expiry
        expiry_data = expiry_data[expiry_data['date'] < expiry].copy()
        
        if len(expiry_data) == 0:
            return None
        
        # Get latest available date before expiry (day before expiry)
        available_dates = expiry_data['date'].unique()
        if len(available_dates) == 0:
            return None
        
        latest_date = pd.Timestamp(available_dates.max())
        day_before_data = expiry_data[expiry_data['date'] == latest_date].copy()
        
        return day_before_data
    
    def _calculate_max_oi_strike(self, entry_data: pd.DataFrame) -> Dict:
        """
        Calculate Max OI strike: strike with maximum combined OI.
        
        Requires OI dominance threshold: Max OI must be ≥threshold% higher than next highest.
        
        Optionally checks if strike is a round number if require_round_number=True.
        """
        # Calculate combined OI if not present
        if 'combined_oi' not in entry_data.columns:
            entry_data['combined_oi'] = (
                entry_data['call_oi'].fillna(0) + 
                entry_data['put_oi'].fillna(0)
            )
        
        # Find strike with maximum combined OI
        max_oi_idx = entry_data['combined_oi'].idxmax()
        max_oi_strike = entry_data.loc[max_oi_idx, 'strike']
        max_oi_value = entry_data.loc[max_oi_idx, 'combined_oi']
        
        # Check dominance ratio
        sorted_oi = entry_data['combined_oi'].sort_values(ascending=False)
        if len(sorted_oi) < 2:
            return {
                'passed': False,
                'reason': 'Insufficient strikes for OI comparison',
                'max_oi_strike': max_oi_strike,
                'max_oi': max_oi_value,
                'oi_dominance_ratio': np.nan,
                'is_round': False
            }
        
        next_highest_oi = sorted_oi.iloc[1]
        oi_dominance_ratio = max_oi_value / next_highest_oi if next_highest_oi > 0 else np.inf
        
        # Check if dominance threshold met
        dominance_passed = oi_dominance_ratio >= self.oi_dominance_threshold
        
        if not dominance_passed:
            return {
                'passed': False,
                'reason': f'OI dominance ratio {oi_dominance_ratio:.2f} < threshold {self.oi_dominance_threshold} (need ≥20% higher)',
                'max_oi_strike': max_oi_strike,
                'max_oi': max_oi_value,
                'oi_dominance_ratio': oi_dominance_ratio,
                'is_round': False
            }
        
        # Check if round number required
        is_round = self._is_round_number(max_oi_strike)
        
        if self.require_round_number and not is_round:
            return {
                'passed': False,
                'reason': f'Max OI strike {max_oi_strike:.0f} is not a round number',
                'max_oi_strike': max_oi_strike,
                'max_oi': max_oi_value,
                'oi_dominance_ratio': oi_dominance_ratio,
                'is_round': False
            }
        
        return {
            'passed': True,
            'max_oi_strike': max_oi_strike,
            'max_oi': max_oi_value,
            'oi_dominance_ratio': oi_dominance_ratio,
            'is_round': is_round
        }
    
    def _check_price_proximity(
        self,
        entry_data: pd.DataFrame,
        max_oi_strike: float
    ) -> Dict:
        """
        Check if spot price is within threshold of Max OI strike.
        """
        # Get spot price (use first non-null value)
        spot_prices = entry_data['spot_price'].dropna()
        
        if len(spot_prices) == 0:
            return {
                'passed': False,
                'reason': 'Spot price not available',
                'spot_price': np.nan,
                'proximity_pct': np.nan
            }
        
        spot_price = spot_prices.iloc[0]
        
        # Calculate proximity percentage
        proximity_pct = abs(spot_price - max_oi_strike) / max_oi_strike
        
        if proximity_pct > self.proximity_threshold:
            return {
                'passed': False,
                'reason': f'Spot {spot_price:.2f} is {proximity_pct*100:.2f}% from Max OI {max_oi_strike:.0f} (threshold: {self.proximity_threshold*100:.1f}%)',
                'spot_price': spot_price,
                'proximity_pct': proximity_pct
            }
        
        return {
            'passed': True,
            'spot_price': spot_price,
            'proximity_pct': proximity_pct
        }
    
    def _check_iv_condition(
        self,
        df: pd.DataFrame,
        expiry: datetime,
        lookback_days: int
    ) -> Dict:
        """
        Check IV condition: ATM IV should be decreasing or stable.
        
        CRITICAL: Only uses historical data BEFORE expiry - NO FUTURE DATA.
        
        Note: This requires IV calculation. For now, returns neutral result.
        """
        # CRITICAL: Only use data from dates BEFORE expiry (no look-ahead)
        # Filter to only include historical data
        historical_data = df[
            (df['expiry'] == expiry) & 
            (df['date'] < expiry) &  # Only past dates
            (df['date'] >= expiry - pd.Timedelta(days=lookback_days + 1))  # Lookback window
        ].copy()
        
        # TODO: Implement IV calculation and trend analysis
        # When implemented, ensure it only uses historical_data (no future)
        # For now, return neutral (not blocking signal)
        return {
            'passed': True,  # Neutral - don't block signal if IV data unavailable
            'iv_trend': 'unknown',
            'reason': 'IV analysis not yet implemented'
        }
    
    def _aggregate_signal(
        self,
        max_oi_result: Dict,
        proximity_result: Dict,
        iv_result: Dict,
        expiry: datetime
    ) -> Dict:
        """
        Aggregate all signal conditions and generate final signal.
        """
        max_oi_strike = max_oi_result['max_oi_strike']
        
        # Calculate confidence score
        confidence = self._calculate_confidence(
            max_oi_result, proximity_result, iv_result
        )
        
        # Generate strike prices
        straddle_strike = max_oi_strike
        call_wing_strike = max_oi_strike + self.wing_distance
        put_wing_strike = max_oi_strike - self.wing_distance
        
        # All critical conditions passed
        signal_passed = (
            max_oi_result['passed'] and 
            proximity_result['passed'] and
            iv_result['passed']
        )
        
        return {
            'signal': signal_passed,
            'confidence': confidence,
            'expiry': expiry,
            'max_oi_strike': max_oi_strike,  # Changed from max_pain_strike
            'straddle_strike': straddle_strike,
            'call_wing_strike': call_wing_strike,
            'put_wing_strike': put_wing_strike,
            'spot_price': proximity_result['spot_price'],
            'proximity_pct': proximity_result['proximity_pct'],
            'oi_dominance_ratio': max_oi_result.get('oi_dominance_ratio', np.nan),
            'max_oi': max_oi_result['max_oi'],
            'is_round_number': max_oi_result.get('is_round', False),
            'iv_trend': iv_result.get('iv_trend', 'unknown'),
            'reasons': self._get_signal_reasons(max_oi_result, proximity_result, iv_result)
        }
    
    def _calculate_confidence(
        self,
        max_oi_result: Dict,
        proximity_result: Dict,
        iv_result: Dict
    ) -> float:
        """
        Calculate confidence score (0.0 to 1.0) based on signal strength.
        """
        confidence = 0.0
        
        # Max OI dominance contributes up to 50%
        if max_oi_result['passed']:
            # Base score for meeting threshold
            confidence += 0.3
            # Bonus for higher dominance ratio (capped at 2.0x)
            dominance_ratio = max_oi_result.get('oi_dominance_ratio', 1.0)
            dominance_score = min(1.0, (dominance_ratio - self.oi_dominance_threshold) / (2.0 - self.oi_dominance_threshold))
            confidence += 0.2 * dominance_score
        
        # Proximity contributes up to 40%
        if proximity_result['passed']:
            # Closer = higher confidence
            prox_score = 1.0 - (proximity_result['proximity_pct'] / self.proximity_threshold)
            prox_score = max(0.0, min(1.0, prox_score))
            confidence += 0.4 * prox_score
        
        # IV trend contributes up to 10%
        if iv_result['passed']:
            if iv_result.get('iv_trend') == 'decreasing':
                confidence += 0.1
            elif iv_result.get('iv_trend') == 'stable':
                confidence += 0.05
        
        return min(1.0, confidence)
    
    def _is_round_number(self, strike: float) -> bool:
        """
        Check if strike is a round number (ends in 00 or 50).
        """
        strike_int = int(strike)
        last_two_digits = strike_int % 100
        return last_two_digits == 0 or last_two_digits == 50
    
    def _get_signal_reasons(
        self,
        max_oi_result: Dict,
        proximity_result: Dict,
        iv_result: Dict
    ) -> list:
        """
        Get list of reasons why signal passed/failed.
        """
        reasons = []
        
        if max_oi_result['passed']:
            round_str = "round number" if max_oi_result.get('is_round', False) else "not round"
            dominance = max_oi_result.get('oi_dominance_ratio', np.nan)
            if not np.isnan(dominance):
                reasons.append(f"✓ Max OI: Strike {max_oi_result['max_oi_strike']:.0f} (OI: {max_oi_result['max_oi']:,.0f}, {dominance:.2f}x vs next, {round_str})")
            else:
                reasons.append(f"✓ Max OI: Strike {max_oi_result['max_oi_strike']:.0f} (OI: {max_oi_result['max_oi']:,.0f}, {round_str})")
        else:
            reasons.append(f"✗ Max OI: {max_oi_result.get('reason', 'Failed')}")
        
        if proximity_result['passed']:
            reasons.append(f"✓ Price proximity: {proximity_result['proximity_pct']*100:.2f}% from Max OI")
        else:
            reasons.append(f"✗ Price proximity: {proximity_result.get('reason', 'Failed')}")
        
        if iv_result['passed']:
            reasons.append(f"✓ IV condition: {iv_result.get('iv_trend', 'unknown')}")
        else:
            reasons.append(f"✗ IV condition: {iv_result.get('reason', 'Failed')}")
        
        return reasons
    
    def _create_no_signal_result(
        self,
        expiry: datetime,
        reason: str
    ) -> Dict:
        """
        Create result dictionary for no signal case.
        """
        return {
            'signal': False,
            'confidence': 0.0,
            'expiry': expiry,
            'max_oi_strike': np.nan,
            'straddle_strike': np.nan,
            'call_wing_strike': np.nan,
            'put_wing_strike': np.nan,
            'spot_price': np.nan,
            'proximity_pct': np.nan,
            'oi_dominance_ratio': np.nan,
            'max_oi': np.nan,
            'is_round_number': False,
            'iv_trend': 'unknown',
            'reasons': [reason]
        }

