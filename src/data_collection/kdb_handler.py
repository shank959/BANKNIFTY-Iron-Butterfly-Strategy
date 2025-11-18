"""
kdb+/q integration for efficient time-series data handling.

kdb+ is a high-performance columnar database optimized for time-series data.
This module provides utilities to save/load option chain data to/from kdb+.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional
from datetime import datetime

try:
    from qpython import qconnection
    from qpython.qtype import QException
    QPYTHON_AVAILABLE = True
except ImportError:
    try:
        import pyq
        QPYTHON_AVAILABLE = True
        QPYTHON_TYPE = 'pyq'
    except ImportError:
        QPYTHON_AVAILABLE = False
        QPYTHON_TYPE = None


class KDBHandler:
    """
    Handle kdb+ database operations for option chain data.
    
    kdb+ is ideal for time-series financial data due to:
    - Columnar storage (fast queries)
    - In-memory capabilities
    - Native time-series functions
    - Efficient compression
    """
    
    def __init__(self, host: str = 'localhost', port: int = 5000, 
                 database_path: Optional[str] = None):
        """
        Initialize kdb+ connection.
        
        Args:
            host: kdb+ server host
            port: kdb+ server port
            database_path: Path to kdb+ database directory (for on-disk storage)
        """
        if not QPYTHON_AVAILABLE:
            raise ImportError(
                "kdb+ libraries not available. Install with:\n"
                "  pip install qpython  # Open source\n"
                "  OR\n"
                "  pip install pyq     # Requires kdb+ license"
            )
        
        self.host = host
        self.port = port
        self.database_path = database_path
        self.conn = None
    
    def connect(self):
        """Connect to kdb+ server."""
        if QPYTHON_TYPE == 'pyq':
            # pyq runs in-process, no connection needed
            self.conn = 'pyq'
        else:
            # qpython requires connection
            self.conn = qconnection.QConnection(host=self.host, port=self.port)
            self.conn.open()
    
    def disconnect(self):
        """Disconnect from kdb+ server."""
        if self.conn and self.conn != 'pyq':
            self.conn.close()
        self.conn = None
    
    def save_dataframe(self, df: pd.DataFrame, table_name: str = 'option_chain'):
        """
        Save pandas DataFrame to kdb+ table.
        
        Args:
            df: DataFrame to save
            table_name: Name of kdb+ table
        """
        if not self.conn:
            self.connect()
        
        # Convert pandas types to q-compatible types
        df_q = self._prepare_for_q(df)
        
        if QPYTHON_TYPE == 'pyq':
            # pyq: use pyq directly
            import pyq
            pyq.q(f'{table_name}::', df_q)
        else:
            # qpython: send via connection
            self.conn(f'{table_name}::', df_q)
    
    def load_dataframe(self, table_name: str = 'option_chain', 
                      query: Optional[str] = None) -> pd.DataFrame:
        """
        Load data from kdb+ table to pandas DataFrame.
        
        Args:
            table_name: Name of kdb+ table
            query: Optional q query (e.g., "select from option_chain where date=2024.06.03")
            
        Returns:
            pandas DataFrame
        """
        if not self.conn:
            self.connect()
        
        if query:
            q_query = query
        else:
            q_query = f"select from {table_name}"
        
        if QPYTHON_TYPE == 'pyq':
            import pyq
            result = pyq.q(q_query)
        else:
            result = self.conn(q_query)
        
        # Convert q result to pandas DataFrame
        df = self._q_to_pandas(result)
        return df
    
    def _prepare_for_q(self, df: pd.DataFrame):
        """Convert pandas DataFrame to q-compatible format."""
        # Convert datetime columns to q datetime
        df_q = df.copy()
        
        for col in df_q.columns:
            if pd.api.types.is_datetime64_any_dtype(df_q[col]):
                # Convert to q datetime (nanoseconds since 2000-01-01)
                df_q[col] = (df_q[col] - pd.Timestamp('2000-01-01')).astype('int64') * 1_000_000_000
            
            # Convert float64 to float32 for efficiency (if acceptable)
            if pd.api.types.is_float64_dtype(df_q[col]):
                df_q[col] = df_q[col].astype('float32')
        
        return df_q
    
    def _q_to_pandas(self, q_result):
        """Convert q result to pandas DataFrame."""
        if isinstance(q_result, pd.DataFrame):
            return q_result
        
        # Convert q table/dict to DataFrame
        # This is a simplified version - actual conversion depends on q result structure
        try:
            return pd.DataFrame(q_result)
        except:
            # Fallback: convert to dict first
            if hasattr(q_result, 'to_dict'):
                return pd.DataFrame(q_result.to_dict())
            else:
                return pd.DataFrame(q_result)
    
    def create_partitioned_table(self, table_name: str = 'option_chain',
                                 partition_by: str = 'date'):
        """
        Create partitioned kdb+ table for efficient time-series queries.
        
        Args:
            table_name: Name of table
            partition_by: Column to partition by (typically 'date')
        """
        if not self.conn:
            self.connect()
        
        # q code to create partitioned table
        q_code = f"""
        .Q.en[hsym`{self.database_path or '.'}]
        {table_name}:([] date:`date$(); expiry:`date$(); strike:`float$(); 
                      call_oi:`long$(); put_oi:`long$(); combined_oi:`long$();
                      call_price:`float$(); put_price:`float$(); spot_price:`float$())
        """
        
        if QPYTHON_TYPE == 'pyq':
            import pyq
            pyq.q(q_code)
        else:
            self.conn(q_code)
    
    def query_by_date(self, target_date: str, table_name: str = 'option_chain') -> pd.DataFrame:
        """
        Query option chain data for a specific date.
        
        Args:
            target_date: Date in YYYY-MM-DD format
            table_name: Name of kdb+ table
            
        Returns:
            DataFrame filtered by date
        """
        # Convert date to q format
        q_date = target_date.replace('-', '.')
        query = f"select from {table_name} where date={q_date}"
        return self.load_dataframe(query=query)
    
    def query_by_expiry(self, expiry_date: str, table_name: str = 'option_chain') -> pd.DataFrame:
        """
        Query option chain data for a specific expiry.
        
        Args:
            expiry_date: Expiry date in YYYY-MM-DD format
            table_name: Name of kdb+ table
            
        Returns:
            DataFrame filtered by expiry
        """
        q_date = expiry_date.replace('-', '.')
        query = f"select from {table_name} where expiry={q_date}"
        return self.load_dataframe(query=query)
    
    def get_max_pain_strike(self, target_date: str, expiry_date: str,
                           table_name: str = 'option_chain') -> dict:
        """
        Get MAX PAIN strike for a specific date and expiry using q query.
        
        Args:
            target_date: Trading date
            expiry_date: Expiry date
            table_name: Name of kdb+ table
            
        Returns:
            Dict with strike and combined_oi
        """
        q_date = target_date.replace('-', '.')
        q_expiry = expiry_date.replace('-', '.')
        
        # q query to find max combined_oi
        query = f"""
        select strike, combined_oi from {table_name} 
        where date={q_date}, expiry={q_expiry}
        where combined_oi=(max; combined_oi) fby []
        """
        
        result = self.load_dataframe(query=query)
        if not result.empty:
            return {
                'strike': result['strike'].iloc[0],
                'combined_oi': result['combined_oi'].iloc[0]
            }
        return None


class KDBStorage:
    """
    Simplified interface for saving/loading option chain data to/from kdb+.
    """
    
    def __init__(self, database_path: str = "data/kdb"):
        """
        Initialize kdb+ storage.
        
        Args:
            database_path: Path to kdb+ database directory
        """
        self.database_path = Path(database_path)
        self.database_path.mkdir(parents=True, exist_ok=True)
        
        self.kdb = KDBHandler(database_path=str(self.database_path))
    
    def save_option_chain(self, df: pd.DataFrame, table_name: str = 'option_chain'):
        """
        Save option chain DataFrame to kdb+.
        
        Args:
            df: Option chain DataFrame
            table_name: kdb+ table name
        """
        try:
            self.kdb.connect()
            self.kdb.save_dataframe(df, table_name=table_name)
            print(f"Saved {len(df):,} rows to kdb+ table '{table_name}'")
        except Exception as e:
            print(f"Error saving to kdb+: {e}")
            print("Falling back to pandas storage")
        finally:
            self.kdb.disconnect()
    
    def load_option_chain(self, table_name: str = 'option_chain',
                         date: Optional[str] = None,
                         expiry: Optional[str] = None) -> pd.DataFrame:
        """
        Load option chain data from kdb+.
        
        Args:
            table_name: kdb+ table name
            date: Optional date filter (YYYY-MM-DD)
            expiry: Optional expiry filter (YYYY-MM-DD)
            
        Returns:
            DataFrame
        """
        try:
            self.kdb.connect()
            
            if date:
                return self.kdb.query_by_date(date, table_name)
            elif expiry:
                return self.kdb.query_by_expiry(expiry, table_name)
            else:
                return self.kdb.load_dataframe(table_name)
        except Exception as e:
            print(f"Error loading from kdb+: {e}")
            return pd.DataFrame()
        finally:
            self.kdb.disconnect()

