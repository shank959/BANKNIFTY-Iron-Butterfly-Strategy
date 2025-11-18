"""
MAX PAIN Calculator - Correct Implementation

MAX PAIN is the strike price at which option writers (sellers) would experience
maximum financial loss if the underlying expires at that price.

Formula:
For each possible settlement strike S:
1. Call losses = Sum of (max(0, strike - S) * call_oi) for all call strikes above S
2. Put losses = Sum of (max(0, S - strike) * put_oi) for all put strikes below S
3. Total loss = Call losses + Put losses
4. MAX PAIN = Strike S with maximum total loss

This is NOT simply the strike with highest OI!
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional, Tuple


class MaxPainCalculator:
    """
    Calculate MAX PAIN strike using the correct methodology.
    """
    
    def __init__(self):
        """Initialize MAX PAIN calculator."""
        pass
    
    def calculate_max_pain(
        self,
        option_data: pd.DataFrame,
        min_strike_range: Optional[float] = None,
        max_strike_range: Optional[float] = None
    ) -> Dict:
        """
        Calculate MAX PAIN strike from option chain data.
        
        Args:
            option_data: DataFrame with columns: strike, call_oi, put_oi
            min_strike_range: Minimum strike to consider (default: min strike in data)
            max_strike_range: Maximum strike to consider (default: max strike in data)
        
        Returns:
            Dictionary with MAX PAIN strike and related metrics
        """
        if len(option_data) == 0:
            return {
                'max_pain_strike': np.nan,
                'max_pain_loss': np.nan,
                'error': 'Empty option data'
            }
        
        # Ensure we have required columns
        required_cols = ['strike', 'call_oi', 'put_oi']
        missing_cols = [col for col in required_cols if col not in option_data.columns]
        if missing_cols:
            return {
                'max_pain_strike': np.nan,
                'max_pain_loss': np.nan,
                'error': f'Missing columns: {missing_cols}'
            }
        
        # Clean data
        df = option_data.copy()
        df['call_oi'] = df['call_oi'].fillna(0)
        df['put_oi'] = df['put_oi'].fillna(0)
        
        # Get strike range
        strikes = sorted(df['strike'].unique())
        if len(strikes) == 0:
            return {
                'max_pain_strike': np.nan,
                'max_pain_loss': np.nan,
                'error': 'No strikes found'
            }
        
        min_strike = min_strike_range if min_strike_range is not None else strikes[0]
        max_strike = max_strike_range if max_strike_range is not None else strikes[-1]
        
        # Calculate MAX PAIN for each possible settlement strike
        max_pain_results = []
        
        # Consider all strikes in the range (or a reasonable subset)
        # For efficiency, we can sample strikes, but for accuracy, use all strikes
        settlement_strikes = [s for s in strikes if min_strike <= s <= max_strike]
        
        # If too many strikes, sample evenly
        if len(settlement_strikes) > 200:
            step = len(settlement_strikes) // 200
            settlement_strikes = settlement_strikes[::step]
        
        for settlement_strike in settlement_strikes:
            total_loss = self._calculate_loss_at_strike(df, settlement_strike)
            max_pain_results.append({
                'strike': settlement_strike,
                'total_loss': total_loss
            })
        
        if not max_pain_results:
            return {
                'max_pain_strike': np.nan,
                'max_pain_loss': np.nan,
                'error': 'No valid strikes in range'
            }
        
        # Find strike with maximum loss
        max_pain_df = pd.DataFrame(max_pain_results)
        max_loss_idx = max_pain_df['total_loss'].idxmax()
        max_pain_strike = max_pain_df.loc[max_loss_idx, 'strike']
        max_pain_loss = max_pain_df.loc[max_loss_idx, 'total_loss']
        
        # Get OI at MAX PAIN strike
        max_pain_row = df[df['strike'] == max_pain_strike]
        if len(max_pain_row) > 0:
            call_oi_at_max_pain = max_pain_row['call_oi'].iloc[0]
            put_oi_at_max_pain = max_pain_row['put_oi'].iloc[0]
            combined_oi_at_max_pain = call_oi_at_max_pain + put_oi_at_max_pain
        else:
            call_oi_at_max_pain = 0
            put_oi_at_max_pain = 0
            combined_oi_at_max_pain = 0
        
        # Calculate additional metrics
        # Find strikes with similar loss (within 1% of max loss)
        similar_loss_threshold = max_pain_loss * 0.01
        similar_strikes = max_pain_df[
            abs(max_pain_df['total_loss'] - max_pain_loss) <= similar_loss_threshold
        ]['strike'].tolist()
        
        return {
            'max_pain_strike': max_pain_strike,
            'max_pain_loss': max_pain_loss,
            'call_oi': call_oi_at_max_pain,
            'put_oi': put_oi_at_max_pain,
            'combined_oi': combined_oi_at_max_pain,
            'similar_strikes': similar_strikes,
            'num_strikes_considered': len(settlement_strikes)
        }
    
    def _calculate_loss_at_strike(
        self,
        option_data: pd.DataFrame,
        settlement_strike: float
    ) -> float:
        """
        Calculate total loss for option writers if settlement is at given strike.
        
        Args:
            option_data: DataFrame with strike, call_oi, put_oi
            settlement_strike: Settlement price to test
        
        Returns:
            Total loss amount
        """
        # Call losses: For all call strikes above settlement, writers lose (strike - settlement) * OI
        call_strikes_above = option_data[option_data['strike'] > settlement_strike]
        call_losses = (
            (call_strikes_above['strike'] - settlement_strike) * call_strikes_above['call_oi']
        ).sum()
        
        # Put losses: For all put strikes below settlement, writers lose (settlement - strike) * OI
        put_strikes_below = option_data[option_data['strike'] < settlement_strike]
        put_losses = (
            (settlement_strike - put_strikes_below['strike']) * put_strikes_below['put_oi']
        ).sum()
        
        total_loss = call_losses + put_losses
        
        return total_loss
    
    def calculate_max_pain_with_details(
        self,
        option_data: pd.DataFrame
    ) -> Dict:
        """
        Calculate MAX PAIN with detailed breakdown.
        
        Returns additional information about the calculation.
        """
        result = self.calculate_max_pain(option_data)
        
        if 'error' in result:
            return result
        
        max_pain_strike = result['max_pain_strike']
        
        # Get detailed breakdown at MAX PAIN strike
        df = option_data.copy()
        df['call_oi'] = df['call_oi'].fillna(0)
        df['put_oi'] = df['put_oi'].fillna(0)
        
        # Call losses breakdown
        call_strikes_above = df[df['strike'] > max_pain_strike]
        call_losses_by_strike = (
            (call_strikes_above['strike'] - max_pain_strike) * call_strikes_above['call_oi']
        ).to_dict()
        
        # Put losses breakdown
        put_strikes_below = df[df['strike'] < max_pain_strike]
        put_losses_by_strike = (
            (max_pain_strike - put_strikes_below['strike']) * put_strikes_below['put_oi']
        ).to_dict()
        
        result['call_losses_breakdown'] = call_losses_by_strike
        result['put_losses_breakdown'] = put_losses_by_strike
        result['total_call_loss'] = sum(call_losses_by_strike.values())
        result['total_put_loss'] = sum(put_losses_by_strike.values())
        
        return result


