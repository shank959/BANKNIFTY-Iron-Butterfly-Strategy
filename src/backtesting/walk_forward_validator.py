"""
Walk-Forward Validation Framework for MAX PAIN Strategy

This module implements walk-forward validation ensuring no data leakage.
Each expiry is evaluated using only data available BEFORE that expiry.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import sys
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))

from strategy.signal_generator import MAXPainSignalGenerator
from strategy.position_sizer import PositionSizer


class WalkForwardValidator:
    """
    Walk-forward validation framework ensuring no data leakage.
    
    Key principles:
    1. For each expiry, only use data available BEFORE that expiry
    2. Entry signals use data from day before expiry (daily data)
    3. Position sizing uses prices from day before expiry
    4. No future data can be used in any calculation
    """
    
    def __init__(
        self,
        capital: float = 100000,
        risk_per_trade: float = 0.02,
        proximity_threshold: float = 0.015
    ):
        """
        Initialize walk-forward validator.
        
        Args:
            capital: Starting capital
            risk_per_trade: Risk percentage per trade
            proximity_threshold: Price proximity threshold
        """
        self.capital = capital
        self.signal_gen = MAXPainSignalGenerator(
            proximity_threshold=proximity_threshold,
            oi_dominance_threshold=1.2  # 20% dominance threshold
        )
        self.position_sizer = PositionSizer(
            capital=capital,
            risk_per_trade=risk_per_trade
        )
        self.results = []
    
    def validate_expiry(
        self,
        df: pd.DataFrame,
        expiry: datetime,
        training_start: Optional[datetime] = None
    ) -> Dict:
        """
        Validate a single expiry using only historical data.
        
        CRITICAL: Only uses data from dates <= expiry (no future data).
        
        Args:
            df: Full option chain dataframe
            expiry: Expiry to validate
            training_start: Start date for training data (optional)
        
        Returns:
            Dictionary with validation results
        """
        # CRITICAL: Filter to only use data available BEFORE or ON expiry day
        # Never use future data
        available_data = df[df['date'] <= expiry].copy()
        
        # Further filter if training_start is specified
        if training_start is not None:
            available_data = available_data[available_data['date'] >= training_start].copy()
        
        # Generate signal using only available data (day-before-expiry)
        signal = self.signal_gen.generate_signal(
            available_data,
            expiry
        )
        
        # Size position if signal exists
        position = None
        if signal.get('signal', False):
            position = self.position_sizer.size_position(
                signal,
                available_data,  # Use only available data
                expiry
            )
        
        result = {
            'expiry': expiry,
            'signal': signal,
            'position': position,
            'data_available': len(available_data),
            'data_date_range': (
                available_data['date'].min(),
                available_data['date'].max()
            ) if len(available_data) > 0 else (None, None)
        }
        
        return result
    
    def walk_forward_validation(
        self,
        df: pd.DataFrame,
        expiries: List[datetime],
        training_period_days: int = 60,
        min_training_expiries: int = 5
    ) -> pd.DataFrame:
        """
        Perform walk-forward validation across all expiries.
        
        For each expiry:
        1. Use only data from previous expiries + current expiry day
        2. Generate signal
        3. Size position
        4. Record results
        
        Args:
            df: Full option chain dataframe
            expiries: List of expiries to validate (sorted)
            training_period_days: Minimum days of training data required
            min_training_expiries: Minimum number of previous expiries required
        
        Returns:
            DataFrame with validation results
        """
        results = []
        
        for i, expiry in enumerate(expiries):
            # Determine training start date
            # Use data from at least training_period_days before expiry
            training_start = expiry - timedelta(days=training_period_days)
            
            # Check if we have enough historical data
            historical_expiries = [e for e in expiries if e < expiry]
            
            if len(historical_expiries) < min_training_expiries:
                # Skip if not enough training data
                result = {
                    'expiry': expiry,
                    'signal': None,
                    'position': None,
                    'skipped': True,
                    'reason': f'Insufficient training data ({len(historical_expiries)} < {min_training_expiries})'
                }
                results.append(result)
                continue
            
            # Validate this expiry
            result = self.validate_expiry(df, expiry, training_start)
            result['skipped'] = False
            results.append(result)
            
            print(f"Processed {i+1}/{len(expiries)}: {expiry.date()} - "
                  f"Signal: {result['signal'].get('signal', False)}")
        
        return pd.DataFrame(results)
    
    def check_data_leakage(self, results_df: pd.DataFrame) -> Dict:
        """
        Check for data leakage in validation results.
        
        Returns:
            Dictionary with leakage check results
        """
        leakage_checks = {
            'total_expiries': len(results_df),
            'expiries_with_future_data': 0,
            'expiries_with_valid_signals': 0,
            'leakage_detected': False
        }
        
        for _, row in results_df.iterrows():
            if row.get('skipped', False):
                continue
            
            signal = row.get('signal', {})
            if signal and signal.get('signal', False):
                leakage_checks['expiries_with_valid_signals'] += 1
                
                # Check if data date range is valid
                date_range = row.get('data_date_range', (None, None))
                expiry = row['expiry']
                
                if date_range[1] is not None and date_range[1] > expiry:
                    leakage_checks['expiries_with_future_data'] += 1
                    leakage_checks['leakage_detected'] = True
        
        return leakage_checks

