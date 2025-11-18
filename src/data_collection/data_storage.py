"""
Data storage utilities for saving and loading processed data.
"""

import pandas as pd
from pathlib import Path
from typing import Optional


class DataStorage:
    """
    Handle storage and retrieval of processed option chain data.
    """
    
    def __init__(self, base_dir: str = "data"):
        self.base_dir = Path(base_dir)
        self.processed_dir = self.base_dir / "processed"
        self.processed_dir.mkdir(parents=True, exist_ok=True)
    
    def save_option_chain(self, df: pd.DataFrame, expiry_date: str, 
                         snapshot_time: Optional[str] = None, 
                         source: str = "nse_archives") -> str:
        """
        Save option chain DataFrame to disk.
        
        Args:
            df: Option chain DataFrame
            expiry_date: Expiry date (YYYY-MM-DD)
            snapshot_time: Snapshot time (YYYY-MM-DD HH:MM:SS) or timestamp
            source: Data source identifier
            
        Returns:
            Path to saved file
        """
        # Determine file path
        if snapshot_time:
            if isinstance(snapshot_time, str):
                snapshot_dt = pd.to_datetime(snapshot_time)
            else:
                snapshot_dt = snapshot_time
            
            year = snapshot_dt.year
            month = f"{snapshot_dt.month:02d}"
            day = f"{snapshot_dt.day:02d}"
            hour = f"{snapshot_dt.hour:02d}"
            minute = f"{snapshot_dt.minute:02d}"
            
            filename = f"option_chain_{expiry_date}_{year}{month}{day}_{hour}{minute}.parquet"
        else:
            filename = f"option_chain_{expiry_date}.parquet"
        
        # Save to processed directory
        save_dir = self.processed_dir / "option_chains_clean" / expiry_date[:4] / expiry_date[5:7]
        save_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = save_dir / filename
        
        # Save as parquet (efficient) or CSV (readable)
        try:
            df.to_parquet(file_path, index=False)
        except Exception:
            # Fallback to CSV if parquet fails
            file_path = file_path.with_suffix('.csv')
            df.to_csv(file_path, index=False)
        
        return str(file_path)
    
    def load_option_chain(self, expiry_date: str, snapshot_time: Optional[str] = None) -> Optional[pd.DataFrame]:
        """
        Load option chain DataFrame from disk.
        
        Args:
            expiry_date: Expiry date (YYYY-MM-DD)
            snapshot_time: Snapshot time to load (if None, loads most recent)
            
        Returns:
            DataFrame or None if not found
        """
        load_dir = self.processed_dir / "option_chains_clean" / expiry_date[:4] / expiry_date[5:7]
        
        if not load_dir.exists():
            return None
        
        # Find matching files
        if snapshot_time:
            pattern = f"option_chain_{expiry_date}_*{snapshot_time}*"
        else:
            pattern = f"option_chain_{expiry_date}_*"
        
        files = list(load_dir.glob(pattern))
        
        if not files:
            return None
        
        # Load most recent if multiple matches
        file_path = max(files, key=lambda p: p.stat().st_mtime)
        
        try:
            if file_path.suffix == '.parquet':
                return pd.read_parquet(file_path)
            else:
                return pd.read_csv(file_path)
        except Exception as e:
            print(f"Error loading file {file_path}: {e}")
            return None
    

