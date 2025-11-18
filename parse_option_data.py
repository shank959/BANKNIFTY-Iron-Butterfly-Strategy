"""
Script to parse and combine NSE Bank Nifty option data files.

Reads CE and PE files, combines them, and creates a consolidated dataset.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.data_collection.nse_option_parser import NSEOptionDataParser
from src.data_collection import DataStorage
from src.data_collection.kdb_handler import KDBStorage
import pandas as pd


def main():
    """Main processing function."""
    print("=" * 70)
    print("NSE Bank Nifty Option Data Parser")
    print("=" * 70)
    
    # Initialize parser
    parser = NSEOptionDataParser(data_dir="data/raw/nse_archives/banknifty_option_data")
    
    # Process all files
    print("\nStep 1: Processing all CE and PE files...")
    combined_df = parser.process_all_files()
    
    # Filter for weekly expiries
    print("\nStep 2: Filtering for weekly expiries...")
    weekly_df = parser.filter_weekly_expiries(combined_df)
    
    # Save combined dataset
    print("\nStep 3: Saving combined dataset...")
    storage = DataStorage()
    
    # Save as CSV for easy inspection
    output_file = "data/processed/banknifty_option_chain_combined.csv"
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    weekly_df.to_csv(output_file, index=False)
    print(f"Saved to: {output_file}")
    
    # Also save as parquet for efficient storage
    output_parquet = "data/processed/banknifty_option_chain_combined.parquet"
    weekly_df.to_parquet(output_parquet, index=False)
    print(f"Saved to: {output_parquet}")
    
    # Save to kdb+ if available
    print("\nStep 4: Saving to kdb+ (if available)...")
    try:
        kdb_storage = KDBStorage(database_path="data/kdb")
        kdb_storage.save_option_chain(weekly_df, table_name='option_chain')
        print("✓ Successfully saved to kdb+")
    except ImportError as e:
        print(f"⚠ kdb+ not available: {e}")
        print("  Install with: pip install qpython")
    except Exception as e:
        print(f"⚠ Error saving to kdb+: {e}")
        print("  Data still saved in CSV and Parquet formats")
    
    # Summary statistics
    print("\n" + "=" * 70)
    print("Summary Statistics")
    print("=" * 70)
    print(f"\nDate Range: {weekly_df['date'].min().date()} to {weekly_df['date'].max().date()}")
    print(f"Total Trading Days: {weekly_df['date'].nunique()}")
    print(f"Total Weekly Expiries: {weekly_df['expiry'].nunique()}")
    print(f"Total Rows: {len(weekly_df):,}")
    print(f"Unique Strikes: {weekly_df['strike'].nunique()}")
    
    # Show sample of data
    print("\nSample data (first 10 rows):")
    print(weekly_df[['date', 'expiry', 'strike', 'call_oi', 'put_oi', 'combined_oi', 'spot_price']].head(10))
    
    # Show expiries
    print("\nWeekly Expiries:")
    expiries = weekly_df['expiry'].unique()
    for expiry in sorted(expiries):
        expiry_data = weekly_df[weekly_df['expiry'] == expiry]
        print(f"  {expiry.date()}: {len(expiry_data)} strikes, {expiry_data['date'].nunique()} trading days")
    
    print("\n" + "=" * 70)
    print("Processing complete!")
    print("=" * 70)


if __name__ == "__main__":
    main()

