"""
Data validation and quality checks for collected option chain data.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
from datetime import datetime


class DataValidator:
    """
    Validate option chain data for completeness and accuracy.
    """
    
    def __init__(self):
        self.validation_errors = []
        self.validation_warnings = []
    
    def validate_option_chain(self, df: pd.DataFrame) -> Tuple[bool, List[str], List[str]]:
        """
        Validate option chain DataFrame.
        
        Args:
            df: Option chain DataFrame
            
        Returns:
            Tuple of (is_valid, errors, warnings)
        """
        self.validation_errors = []
        self.validation_warnings = []
        
        # Check required columns
        required_cols = ['strike', 'call_oi', 'put_oi', 'combined_oi']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            self.validation_errors.append(f"Missing required columns: {missing_cols}")
        
        if self.validation_errors:
            return False, self.validation_errors, self.validation_warnings
        
        # Check data types
        if not pd.api.types.is_numeric_dtype(df['strike']):
            self.validation_errors.append("Strike prices must be numeric")
        
        if not pd.api.types.is_numeric_dtype(df['call_oi']):
            self.validation_errors.append("Call OI must be numeric")
        
        if not pd.api.types.is_numeric_dtype(df['put_oi']):
            self.validation_errors.append("Put OI must be numeric")
        
        # Check for missing values in critical columns
        if df['strike'].isna().any():
            self.validation_errors.append("Strike prices cannot be null")
        
        if df['call_oi'].isna().any():
            self.validation_warnings.append("Some call OI values are null (filled with 0)")
            df['call_oi'] = df['call_oi'].fillna(0)
        
        if df['put_oi'].isna().any():
            self.validation_warnings.append("Some put OI values are null (filled with 0)")
            df['put_oi'] = df['put_oi'].fillna(0)
        
        # Validate combined OI calculation
        if 'combined_oi' in df.columns:
            calculated_combined = df['call_oi'] + df['put_oi']
            if not np.allclose(df['combined_oi'], calculated_combined, equal_nan=True):
                self.validation_warnings.append("Combined OI doesn't match call_oi + put_oi (recalculating)")
                df['combined_oi'] = calculated_combined
        
        # Check for reasonable strike range (Bank Nifty typically 15000-30000)
        if df['strike'].min() < 10000 or df['strike'].max() > 50000:
            self.validation_warnings.append(f"Strike range seems unusual: {df['strike'].min()} to {df['strike'].max()}")
        
        # Check for duplicate strikes
        if df['strike'].duplicated().any():
            self.validation_errors.append("Duplicate strike prices found")
        
        # Check OI values are non-negative
        if (df['call_oi'] < 0).any():
            self.validation_warnings.append("Some call OI values are negative (converting to 0)")
            df['call_oi'] = df['call_oi'].clip(lower=0)
        
        if (df['put_oi'] < 0).any():
            self.validation_warnings.append("Some put OI values are negative (converting to 0)")
            df['put_oi'] = df['put_oi'].clip(lower=0)
        
        # Check bid-ask spreads if available
        if 'call_bid' in df.columns and 'call_ask' in df.columns:
            call_spreads = df['call_ask'] - df['call_bid']
            if (call_spreads < 0).any():
                self.validation_errors.append("Call ask < call bid found (invalid data)")
        
        if 'put_bid' in df.columns and 'put_ask' in df.columns:
            put_spreads = df['put_ask'] - df['put_bid']
            if (put_spreads < 0).any():
                self.validation_errors.append("Put ask < put bid found (invalid data)")
        
        is_valid = len(self.validation_errors) == 0
        return is_valid, self.validation_errors, self.validation_warnings
    
    def validate_spot_prices(self, df: pd.DataFrame) -> Tuple[bool, List[str], List[str]]:
        """
        Validate spot price DataFrame.
        
        Args:
            df: Spot price DataFrame with OHLC data
            
        Returns:
            Tuple of (is_valid, errors, warnings)
        """
        self.validation_errors = []
        self.validation_warnings = []
        
        required_cols = ['Open', 'High', 'Low', 'Close']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            self.validation_errors.append(f"Missing required columns: {missing_cols}")
        
        if self.validation_errors:
            return False, self.validation_errors, self.validation_warnings
        
        # Check OHLC relationships
        if (df['High'] < df['Low']).any():
            self.validation_errors.append("High < Low found (invalid data)")
        
        if (df['High'] < df['Open']).any():
            self.validation_warnings.append("High < Open found")
        
        if (df['High'] < df['Close']).any():
            self.validation_warnings.append("High < Close found")
        
        if (df['Low'] > df['Open']).any():
            self.validation_warnings.append("Low > Open found")
        
        if (df['Low'] > df['Close']).any():
            self.validation_warnings.append("Low > Close found")
        
        is_valid = len(self.validation_errors) == 0
        return is_valid, self.validation_errors, self.validation_warnings
    
    def get_validation_report(self) -> Dict:
        """Get summary of validation results."""
        return {
            'errors': self.validation_errors,
            'warnings': self.validation_warnings,
            'error_count': len(self.validation_errors),
            'warning_count': len(self.validation_warnings),
        }

