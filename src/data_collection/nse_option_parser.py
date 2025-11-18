"""
Parser for NSE option data files separated by CE (Call) and PE (Put).

Combines CE and PE files into unified option chain format.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, List
from datetime import datetime
import pytz
import re


class NSEOptionDataParser:
    """
    Parse and combine NSE option data files (CE and PE separated).
    
    Files expected format:
    - OPTIDX_BANKNIFTY_CE_<date>_TO_<date>.csv
    - OPTIDX_BANKNIFTY_PE_<date>_TO_<date>.csv
    """
    
    IST = pytz.timezone('Asia/Kolkata')
    
    def __init__(self, data_dir: str = "data/raw/nse_archives/banknifty_option_data"):
        """
        Initialize parser with data directory.
        
        Args:
            data_dir: Path to directory containing CE and PE CSV files
        """
        self.data_dir = Path(data_dir)
        if not self.data_dir.exists():
            raise FileNotFoundError(f"Data directory not found: {data_dir}")
    
    def parse_file(self, file_path: str) -> pd.DataFrame:
        """
        Parse a single CE or PE CSV file.
        
        Args:
            file_path: Path to CSV file
            
        Returns:
            DataFrame with standardized columns
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Read CSV file
        try:
            df = pd.read_csv(file_path)
        except Exception as e:
            raise ValueError(f"Error reading CSV file {file_path}: {e}")
        
        # Clean column names (remove extra spaces)
        df.columns = df.columns.str.strip()
        
        # Standardize column names
        column_mapping = {
            'Date': 'date',
            'Expiry': 'expiry',
            'Option type': 'option_type',
            'Strike Price': 'strike',
            'Open Int': 'open_int',
            'Close': 'close',
            'LTP': 'ltp',
            'Underlying Value': 'spot_price',
            'Open': 'open',
            'High': 'high',
            'Low': 'low',
            'Settle Price': 'settle_price',
            'No. of contracts': 'volume',
            'Change in OI': 'change_in_oi',
        }
        
        # Rename columns
        for old_col, new_col in column_mapping.items():
            if old_col in df.columns:
                df[new_col] = df[old_col]
        
        # Convert data types
        if 'strike' in df.columns:
            df['strike'] = pd.to_numeric(df['strike'], errors='coerce')
        
        if 'open_int' in df.columns:
            df['open_int'] = pd.to_numeric(df['open_int'], errors='coerce').fillna(0)
        
        if 'close' in df.columns:
            df['close'] = pd.to_numeric(df['close'], errors='coerce')
        
        if 'ltp' in df.columns:
            df['ltp'] = pd.to_numeric(df['ltp'], errors='coerce')
        
        if 'spot_price' in df.columns:
            df['spot_price'] = pd.to_numeric(df['spot_price'], errors='coerce')
        
        # Convert additional columns
        if 'open' in df.columns:
            df['open'] = pd.to_numeric(df['open'], errors='coerce')
        
        if 'high' in df.columns:
            df['high'] = pd.to_numeric(df['high'], errors='coerce')
        
        if 'low' in df.columns:
            df['low'] = pd.to_numeric(df['low'], errors='coerce')
        
        if 'settle_price' in df.columns:
            df['settle_price'] = pd.to_numeric(df['settle_price'], errors='coerce')
        
        if 'volume' in df.columns:
            df['volume'] = pd.to_numeric(df['volume'], errors='coerce').fillna(0)
        
        if 'change_in_oi' in df.columns:
            df['change_in_oi'] = pd.to_numeric(df['change_in_oi'], errors='coerce')
        
        # Parse dates
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'], format='%d-%b-%Y', errors='coerce')
        
        if 'expiry' in df.columns:
            df['expiry'] = pd.to_datetime(df['expiry'], format='%d-%b-%Y', errors='coerce')
        
        # Use LTP if Close is missing
        if 'price' not in df.columns:
            df['price'] = df.get('close', pd.Series()).fillna(df.get('ltp', pd.Series()))
        
        return df
    
    def combine_ce_pe_files(self, ce_file: str, pe_file: str) -> pd.DataFrame:
        """
        Combine CE and PE files for the same date range into option chain format.
        
        Args:
            ce_file: Path to CE (Call) file
            pe_file: Path to PE (Put) file
            
        Returns:
            Combined DataFrame with call_oi, put_oi, combined_oi columns
        """
        # Parse both files
        df_ce = self.parse_file(ce_file)
        df_pe = self.parse_file(pe_file)
        
        # Ensure option_type is set correctly
        df_ce['option_type'] = 'CE'
        df_pe['option_type'] = 'PE'
        
        # Select columns to merge (including all new columns)
        ce_cols = ['date', 'expiry', 'strike', 'open_int', 'price', 'spot_price', 
                   'open', 'high', 'low', 'settle_price', 'volume', 'change_in_oi']
        pe_cols = ['date', 'expiry', 'strike', 'open_int', 'price', 'spot_price',
                   'open', 'high', 'low', 'settle_price', 'volume', 'change_in_oi']
        
        # Only include columns that exist
        ce_cols = [col for col in ce_cols if col in df_ce.columns]
        pe_cols = [col for col in pe_cols if col in df_pe.columns]
        
        # Merge on date, expiry, and strike
        merged = pd.merge(
            df_ce[ce_cols].rename(columns={
                'open_int': 'call_oi',
                'price': 'call_price',
                'open': 'call_open',
                'high': 'call_high',
                'low': 'call_low',
                'settle_price': 'call_settle_price',
                'volume': 'call_volume',
                'change_in_oi': 'call_change_in_oi'
            }),
            df_pe[pe_cols].rename(columns={
                'open_int': 'put_oi',
                'price': 'put_price',
                'open': 'put_open',
                'high': 'put_high',
                'low': 'put_low',
                'settle_price': 'put_settle_price',
                'volume': 'put_volume',
                'change_in_oi': 'put_change_in_oi'
            }),
            on=['date', 'expiry', 'strike'],
            how='outer',
            suffixes=('', '_pe')
        )
        
        # Use spot_price from CE (should be same in both)
        if 'spot_price_pe' in merged.columns:
            merged['spot_price'] = merged['spot_price'].fillna(merged['spot_price_pe'])
            merged = merged.drop(columns=['spot_price_pe'])
        
        # Fill missing OI with 0
        merged['call_oi'] = merged['call_oi'].fillna(0)
        merged['put_oi'] = merged['put_oi'].fillna(0)
        
        # Fill missing volumes with 0
        if 'call_volume' in merged.columns:
            merged['call_volume'] = merged['call_volume'].fillna(0)
        if 'put_volume' in merged.columns:
            merged['put_volume'] = merged['put_volume'].fillna(0)
        
        # Calculate combined OI
        merged['combined_oi'] = merged['call_oi'] + merged['put_oi']
        
        # Calculate combined volume if both exist
        if 'call_volume' in merged.columns and 'put_volume' in merged.columns:
            merged['combined_volume'] = merged['call_volume'] + merged['put_volume']
        
        # Calculate combined change in OI if both exist
        if 'call_change_in_oi' in merged.columns and 'put_change_in_oi' in merged.columns:
            merged['combined_change_in_oi'] = (
                merged['call_change_in_oi'].fillna(0) + merged['put_change_in_oi'].fillna(0)
            )
        
        # Sort by date, expiry, strike
        merged = merged.sort_values(['date', 'expiry', 'strike']).reset_index(drop=True)
        
        return merged
    
    def process_all_files(self) -> pd.DataFrame:
        """
        Process all CE and PE files in the data directory and combine into one dataset.
        
        Returns:
            Combined DataFrame with all option chain data
        """
        # Find all CE and PE files
        ce_files = sorted(self.data_dir.glob('OPTIDX_BANKNIFTY_CE_*.csv'))
        pe_files = sorted(self.data_dir.glob('OPTIDX_BANKNIFTY_PE_*.csv'))
        
        if not ce_files or not pe_files:
            raise ValueError(f"No CE or PE files found in {self.data_dir}")
        
        print(f"Found {len(ce_files)} CE files and {len(pe_files)} PE files")
        
        # Match CE and PE files by date range
        all_combined = []
        
        for ce_file in ce_files:
            # Extract date range from filename
            ce_date_range = self._extract_date_range(ce_file.name)
            
            # Find matching PE file
            matching_pe = None
            for pe_file in pe_files:
                pe_date_range = self._extract_date_range(pe_file.name)
                if ce_date_range == pe_date_range:
                    matching_pe = pe_file
                    break
            
            if matching_pe:
                print(f"Processing: {ce_file.name} + {matching_pe.name}")
                try:
                    combined = self.combine_ce_pe_files(str(ce_file), str(matching_pe))
                    all_combined.append(combined)
                except Exception as e:
                    print(f"Error processing {ce_file.name}: {e}")
                    continue
            else:
                print(f"Warning: No matching PE file for {ce_file.name}")
        
        if not all_combined:
            raise ValueError("No files were successfully processed")
        
        # Combine all dataframes
        final_df = pd.concat(all_combined, ignore_index=True)
        
        # Remove duplicates (in case of overlapping date ranges)
        final_df = final_df.drop_duplicates(subset=['date', 'expiry', 'strike'], keep='last')
        
        # Sort by date, expiry, strike
        final_df = final_df.sort_values(['date', 'expiry', 'strike']).reset_index(drop=True)
        
        print(f"\nCombined dataset:")
        print(f"  Total rows: {len(final_df):,}")
        print(f"  Date range: {final_df['date'].min()} to {final_df['date'].max()}")
        print(f"  Unique expiries: {final_df['expiry'].nunique()}")
        print(f"  Unique dates: {final_df['date'].nunique()}")
        
        return final_df
    
    def _extract_date_range(self, filename: str) -> str:
        """Extract date range from filename."""
        # Pattern: OPTIDX_BANKNIFTY_CE_01-Jun-2024_TO_28-Aug-2024.csv
        match = re.search(r'(\d{2}-\w{3}-\d{4})_TO_(\d{2}-\w{3}-\d{4})', filename)
        if match:
            return match.group(0)
        return filename
    
    def filter_weekly_expiries(self, df: pd.DataFrame, keep_all_thursdays: bool = True) -> pd.DataFrame:
        """
        Filter for weekly expiries (typically Thursday).
        
        Args:
            df: Combined option chain DataFrame
            keep_all_thursdays: If True, keep all Thursday expiries. If False, only keep those within 7 days of trading date.
            
        Returns:
            Filtered DataFrame with weekly expiries
        """
        df_filtered = df.copy()
        
        # Add day of week
        df_filtered['expiry_dow'] = df_filtered['expiry'].dt.dayofweek
        df_filtered['days_to_expiry'] = (df_filtered['expiry'] - df_filtered['date']).dt.days
        
        if keep_all_thursdays:
            # Keep all Thursday expiries (dayofweek 3)
            # Also include Wednesday expiries (dayofweek 2) as some weekly expiries might be on Wednesday
            weekly_mask = (df_filtered['expiry_dow'] == 3) | (df_filtered['expiry_dow'] == 2)
            # Only keep rows where expiry is after or on the trading date
            weekly_mask = weekly_mask & (df_filtered['days_to_expiry'] >= 0)
        else:
            # Original strict filter: Thursday and within 7 days
            weekly_mask = (df_filtered['expiry_dow'] == 3) & (df_filtered['days_to_expiry'] >= 0) & (df_filtered['days_to_expiry'] <= 7)
        
        df_weekly = df_filtered[weekly_mask].copy()
        
        # Drop helper columns
        df_weekly = df_weekly.drop(columns=['expiry_dow', 'days_to_expiry'])
        
        print(f"\nWeekly expiry filter:")
        print(f"  Original rows: {len(df_filtered):,}")
        print(f"  Weekly expiry rows: {len(df_weekly):,}")
        print(f"  Unique weekly expiries: {df_weekly['expiry'].nunique()}")
        
        return df_weekly
    
    def get_snapshot_at_time(self, df: pd.DataFrame, target_date: str, target_time: str = "10:30") -> pd.DataFrame:
        """
        Get option chain snapshot for a specific date and approximate time.
        
        Since we only have daily data, this returns data for the target date.
        For 10:30 AM snapshot, we use the daily data (which represents end-of-day).
        In practice, you'd want intraday data for exact 10:30 AM snapshot.
        
        Args:
            df: Combined option chain DataFrame
            target_date: Target date (YYYY-MM-DD format)
            target_time: Target time (for documentation, not used with daily data)
            
        Returns:
            Filtered DataFrame for the target date
        """
        target_dt = pd.to_datetime(target_date)
        snapshot = df[df['date'] == target_dt].copy()
        
        if snapshot.empty:
            print(f"No data found for {target_date}")
        else:
            print(f"Snapshot for {target_date} ({target_time} IST): {len(snapshot)} strikes")
        
        return snapshot

