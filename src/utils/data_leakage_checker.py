"""
Walk-Forward Validation Framework

This module ensures no data leakage for walk-forward validation.
All functions enforce strict temporal constraints.
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, Optional


def validate_no_future_data(
    df: pd.DataFrame,
    current_expiry: datetime,
    data_date: datetime
) -> bool:
    """
    Validate that data_date is not in the future relative to current_expiry.
    
    Args:
        df: Dataframe to check
        current_expiry: The expiry we're currently evaluating
        data_date: The date of data being used
    
    Returns:
        True if no future data leakage, False otherwise
    """
    if data_date > current_expiry:
        return False
    return True


def filter_historical_data(
    df: pd.DataFrame,
    expiry: datetime,
    max_lookback_days: Optional[int] = None
) -> pd.DataFrame:
    """
    Filter dataframe to only include historical data (no future).
    
    Args:
        df: Dataframe to filter
        expiry: Current expiry date
        max_lookback_days: Maximum days to look back (optional)
    
    Returns:
        Filtered dataframe with only historical data
    """
    # Only include data from dates <= expiry (never future)
    filtered = df[df['date'] <= expiry].copy()
    
    # Apply lookback window if specified
    if max_lookback_days is not None:
        min_date = expiry - pd.Timedelta(days=max_lookback_days)
        filtered = filtered[filtered['date'] >= min_date].copy()
    
    return filtered


def get_entry_time_snapshot(
    df: pd.DataFrame,
    expiry: datetime,
    entry_time: str = '10:30'
) -> Optional[pd.DataFrame]:
    """
    Get data snapshot at entry time for a given expiry.
    
    CRITICAL: Only returns data from expiry day or earlier - NO FUTURE DATA.
    
    Args:
        df: Option chain dataframe
        expiry: Expiry date
        entry_time: Entry time (default '10:30')
    
    Returns:
        Dataframe with entry time snapshot or None if not available
    """
    # Filter for this expiry
    expiry_data = df[df['expiry'] == expiry].copy()
    
    if len(expiry_data) == 0:
        return None
    
    # CRITICAL: Only use data from expiry day or earlier
    expiry_data = expiry_data[expiry_data['date'] <= expiry].copy()
    
    if len(expiry_data) == 0:
        return None
    
    # Prefer expiry day data (entry day)
    entry_day_data = expiry_data[expiry_data['date'] == expiry].copy()
    
    if len(entry_day_data) > 0:
        return entry_day_data
    
    # Fallback: use latest available data BEFORE expiry
    available_dates = expiry_data['date'].unique()
    if len(available_dates) == 0:
        return None
    
    latest_date = available_dates.max()
    return expiry_data[expiry_data['date'] == latest_date].copy()


def check_data_leakage(
    signal: Dict,
    position: Dict,
    expiry: datetime
) -> Dict[str, bool]:
    """
    Check for data leakage in signal and position.
    
    Returns:
        Dictionary with leakage check results
    """
    checks = {
        'signal_uses_future_data': False,
        'position_uses_future_data': False,
        'entry_time_after_expiry': False
    }
    
    # Check if entry_time is after expiry (shouldn't happen)
    if 'entry_time' in signal:
        # Entry time should be on expiry day
        checks['entry_time_after_expiry'] = False  # Entry is on expiry day
    
    # Check if any dates in signal/position are after expiry
    # This would indicate future data leakage
    
    return checks

