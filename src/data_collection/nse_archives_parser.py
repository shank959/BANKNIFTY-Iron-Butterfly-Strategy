"""
Parser for manually downloaded NSE Archives data.

NSE Archives: https://archives.nseindia.com
Manual download required - navigate to Historical Data → Futures & Options → Bank Nifty
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, Dict, List
from datetime import datetime
import pytz


class NSEArchivesParser:
    """
    Parse CSV files downloaded from NSE Archives.
    
    Expected file format: CSV files from NSE containing option chain data
    File naming convention: BANKNIFTY_OPTIONS_YYYYMMDD.csv (or similar)
    """
    
    IST = pytz.timezone('Asia/Kolkata')
    
    def __init__(self, data_dir: str = "data/raw/nse_archives"):
        """
        Initialize parser with data directory.
        
        Args:
            data_dir: Path to directory containing NSE archive CSV files
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def parse_option_chain_file(self, file_path: str, snapshot_time: Optional[str] = None) -> pd.DataFrame:
        """
        Parse a single NSE archive CSV file containing option chain data.
        
        Args:
            file_path: Path to CSV file
            snapshot_time: Time of snapshot (HH:MM format, IST). If None, uses file date
            
        Returns:
            DataFrame with columns: strike, call_oi, put_oi, call_bid, call_ask, 
                                   put_bid, put_ask, expiry_date, snapshot_time
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Read CSV file
        # Note: NSE CSV format may vary, adjust parsing as needed
        try:
            df = pd.read_csv(file_path)
        except Exception as e:
            raise ValueError(f"Error reading CSV file {file_path}: {e}")
        
        # Extract date from filename if possible
        file_date = self._extract_date_from_filename(file_path.name)
        
        # Parse and standardize column names
        df_clean = self._standardize_columns(df, file_date, snapshot_time)
        
        return df_clean
    
    def _extract_date_from_filename(self, filename: str) -> Optional[datetime]:
        """Extract date from filename if it contains date pattern."""
        import re
        # Try to find date pattern YYYYMMDD or DD-MM-YYYY
        date_patterns = [
            r'(\d{8})',  # YYYYMMDD
            r'(\d{2})-(\d{2})-(\d{4})',  # DD-MM-YYYY
            r'(\d{4})-(\d{2})-(\d{2})',  # YYYY-MM-DD
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, filename)
            if match:
                try:
                    if len(match.group(0)) == 8:  # YYYYMMDD
                        return datetime.strptime(match.group(0), '%Y%m%d')
                    elif '-' in match.group(0):
                        parts = match.group(0).split('-')
                        if len(parts[0]) == 4:  # YYYY-MM-DD
                            return datetime.strptime(match.group(0), '%Y-%m-%d')
                        else:  # DD-MM-YYYY
                            return datetime.strptime(match.group(0), '%d-%m-%Y')
                except ValueError:
                    continue
        
        return None
    
    def _standardize_columns(self, df: pd.DataFrame, file_date: Optional[datetime], 
                            snapshot_time: Optional[str]) -> pd.DataFrame:
        """
        Standardize column names and structure.
        
        NSE CSV format may vary, so this function attempts to map common column names.
        Adjust based on actual NSE archive format.
        """
        # Common NSE column name mappings
        column_mapping = {
            # Strike price
            'Strike Price': 'strike',
            'STRIKE PRICE': 'strike',
            'Strike': 'strike',
            'STRIKE': 'strike',
            
            # Call OI
            'Call OI': 'call_oi',
            'CALL OI': 'call_oi',
            'Call Open Interest': 'call_oi',
            
            # Put OI
            'Put OI': 'put_oi',
            'PUT OI': 'put_oi',
            'Put Open Interest': 'put_oi',
            
            # Call Bid/Ask
            'Call Bid': 'call_bid',
            'CALL BID': 'call_bid',
            'Call Best Bid': 'call_bid',
            'Call Ask': 'call_ask',
            'CALL ASK': 'call_ask',
            'Call Best Ask': 'call_ask',
            
            # Put Bid/Ask
            'Put Bid': 'put_bid',
            'PUT BID': 'put_bid',
            'Put Best Bid': 'put_bid',
            'Put Ask': 'put_ask',
            'PUT ASK': 'put_ask',
            'Put Best Ask': 'put_ask',
            
            # Expiry
            'Expiry Date': 'expiry_date',
            'EXPIRY DATE': 'expiry_date',
            'Expiry': 'expiry_date',
        }
        
        # Rename columns (case-insensitive)
        df_renamed = df.copy()
        df_renamed.columns = df_renamed.columns.str.strip()
        
        for old_col, new_col in column_mapping.items():
            if old_col in df_renamed.columns:
                df_renamed[new_col] = df_renamed[old_col]
        
        # Ensure required columns exist
        required_cols = ['strike', 'call_oi', 'put_oi']
        missing_cols = [col for col in required_cols if col not in df_renamed.columns]
        
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}. "
                           f"Available columns: {list(df_renamed.columns)}")
        
        # Convert data types
        df_renamed['strike'] = pd.to_numeric(df_renamed['strike'], errors='coerce')
        df_renamed['call_oi'] = pd.to_numeric(df_renamed['call_oi'], errors='coerce').fillna(0)
        df_renamed['put_oi'] = pd.to_numeric(df_renamed['put_oi'], errors='coerce').fillna(0)
        
        # Calculate combined OI
        df_renamed['combined_oi'] = df_renamed['call_oi'] + df_renamed['put_oi']
        
        # Handle bid/ask (may be missing)
        for col in ['call_bid', 'call_ask', 'put_bid', 'put_ask']:
            if col not in df_renamed.columns:
                df_renamed[col] = np.nan
            else:
                df_renamed[col] = pd.to_numeric(df_renamed[col], errors='coerce')
        
        # Add expiry date if missing
        if 'expiry_date' not in df_renamed.columns:
            if file_date:
                # Assume weekly expiry (Thursday of same week)
                days_until_thursday = (3 - file_date.weekday()) % 7
                if days_until_thursday == 0 and file_date.weekday() == 3:
                    expiry_date = file_date
                else:
                    expiry_date = file_date + pd.Timedelta(days=days_until_thursday)
                df_renamed['expiry_date'] = expiry_date.strftime('%Y-%m-%d')
            else:
                df_renamed['expiry_date'] = None
        
        # Add snapshot timestamp
        if file_date and snapshot_time:
            try:
                hour, minute = map(int, snapshot_time.split(':'))
                snapshot_dt = self.IST.localize(
                    datetime.combine(file_date.date(), datetime.min.time().replace(hour=hour, minute=minute))
                )
                df_renamed['snapshot_time'] = snapshot_dt
            except:
                df_renamed['snapshot_time'] = None
        elif file_date:
            df_renamed['snapshot_time'] = self.IST.localize(
                datetime.combine(file_date.date(), datetime.min.time().replace(hour=10, minute=30))
            )
        else:
            df_renamed['snapshot_time'] = None
        
        # Remove rows with invalid strikes
        df_renamed = df_renamed[df_renamed['strike'].notna()]
        
        return df_renamed[['strike', 'call_oi', 'put_oi', 'combined_oi', 
                          'call_bid', 'call_ask', 'put_bid', 'put_ask',
                          'expiry_date', 'snapshot_time']]
    
    def load_all_archives(self, start_date: Optional[str] = None, 
                         end_date: Optional[str] = None) -> pd.DataFrame:
        """
        Load all archive files in the data directory.
        
        Args:
            start_date: Start date filter (YYYY-MM-DD)
            end_date: End date filter (YYYY-MM-DD)
            
        Returns:
            Combined DataFrame with all option chain data
        """
        all_data = []
        
        # Find all CSV files recursively
        csv_files = list(self.data_dir.rglob('*.csv'))
        
        if not csv_files:
            print(f"Warning: No CSV files found in {self.data_dir}")
            return pd.DataFrame()
        
        for csv_file in csv_files:
            try:
                df = self.parse_option_chain_file(str(csv_file))
                all_data.append(df)
            except Exception as e:
                print(f"Warning: Failed to parse {csv_file}: {e}")
                continue
        
        if not all_data:
            return pd.DataFrame()
        
        combined_df = pd.concat(all_data, ignore_index=True)
        
        # Filter by date if provided
        if start_date or end_date:
            if 'snapshot_time' in combined_df.columns:
                combined_df['snapshot_date'] = pd.to_datetime(combined_df['snapshot_time']).dt.date
                if start_date:
                    combined_df = combined_df[combined_df['snapshot_date'] >= pd.to_datetime(start_date).date()]
                if end_date:
                    combined_df = combined_df[combined_df['snapshot_date'] <= pd.to_datetime(end_date).date()]
        
        return combined_df.sort_values('snapshot_time', ignore_index=True)

