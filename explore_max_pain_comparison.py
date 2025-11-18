"""
Data Exploration: MAX PAIN vs Underlying Price Comparison

This script creates a table showing:
- Underlying price (spot) on day before expiry
- Computed MAX PAIN strike (highest combined OI)
- Distance between spot and MAX PAIN
- Call and Put option prices at MAX PAIN strike
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime

# Add src to path
src_path = Path(__file__).parent / 'src'
sys.path.insert(0, str(src_path))

from utils.max_pain_calculator import MaxPainCalculator

def calculate_max_oi_strike(option_data: pd.DataFrame, dominance_threshold: float = 1.2) -> dict:
    """
    Calculate strike with maximum combined OI, optionally requiring dominance threshold.
    
    Args:
        option_data: DataFrame with strike, call_oi, put_oi
        dominance_threshold: Minimum ratio of max OI to next highest OI (default 1.2 = 20% higher)
    
    Returns:
        Dictionary with max OI strike and related metrics
    """
    # Calculate combined OI if not present
    if 'combined_oi' not in option_data.columns:
        option_data['combined_oi'] = (
            option_data['call_oi'].fillna(0) + 
            option_data['put_oi'].fillna(0)
        )
    
    # Find strike with maximum combined OI
    max_oi_idx = option_data['combined_oi'].idxmax()
    max_oi_strike = option_data.loc[max_oi_idx, 'strike']
    max_oi_value = option_data.loc[max_oi_idx, 'combined_oi']
    
    # Check dominance ratio
    sorted_oi = option_data['combined_oi'].sort_values(ascending=False)
    if len(sorted_oi) >= 2:
        next_highest_oi = sorted_oi.iloc[1]
        dominance_ratio = max_oi_value / next_highest_oi if next_highest_oi > 0 else np.inf
        meets_threshold = dominance_ratio >= dominance_threshold
    else:
        dominance_ratio = np.inf
        meets_threshold = True
    
    # Get call and put prices at max OI strike
    max_oi_row = option_data[option_data['strike'] == max_oi_strike]
    if len(max_oi_row) > 0:
        call_price = max_oi_row['call_price'].iloc[0] if 'call_price' in max_oi_row.columns else np.nan
        put_price = max_oi_row['put_price'].iloc[0] if 'put_price' in max_oi_row.columns else np.nan
    else:
        call_price = np.nan
        put_price = np.nan
    
    # Get spot price
    spot_price = option_data['spot_price'].dropna().iloc[0] if len(option_data['spot_price'].dropna()) > 0 else np.nan
    
    return {
        'max_oi_strike': max_oi_strike,
        'max_oi': max_oi_value,
        'dominance_ratio': dominance_ratio,
        'meets_threshold': meets_threshold,
        'spot_price': spot_price,
        'call_price': call_price,
        'put_price': put_price,
        'straddle_price': call_price + put_price if not (pd.isna(call_price) or pd.isna(put_price)) else np.nan
    }

def calculate_max_pain(option_data: pd.DataFrame) -> dict:
    """
    Calculate MAX PAIN strike from option chain data using correct methodology.
    
    MAX PAIN = Strike where option writers experience maximum loss.
    This is NOT simply the strike with highest OI!
    """
    calculator = MaxPainCalculator()
    max_pain_result = calculator.calculate_max_pain(option_data)
    
    if 'error' in max_pain_result:
        return {
            'max_pain_strike': np.nan,
            'max_pain_oi': np.nan,
            'max_pain_loss': np.nan,
            'spot_price': np.nan,
            'call_price': np.nan,
            'put_price': np.nan,
            'straddle_price': np.nan,
            'error': max_pain_result['error']
        }
    
    max_pain_strike = max_pain_result['max_pain_strike']
    
    # Get call and put prices at MAX PAIN strike
    max_pain_row = option_data[option_data['strike'] == max_pain_strike]
    if len(max_pain_row) > 0:
        call_price = max_pain_row['call_price'].iloc[0] if 'call_price' in max_pain_row.columns else np.nan
        put_price = max_pain_row['put_price'].iloc[0] if 'put_price' in max_pain_row.columns else np.nan
    else:
        call_price = np.nan
        put_price = np.nan
    
    # Get spot price
    spot_price = option_data['spot_price'].dropna().iloc[0] if len(option_data['spot_price'].dropna()) > 0 else np.nan
    
    return {
        'max_pain_strike': max_pain_strike,
        'max_pain_oi': max_pain_result.get('combined_oi', 0),
        'max_pain_loss': max_pain_result.get('max_pain_loss', np.nan),
        'spot_price': spot_price,
        'call_price': call_price,
        'put_price': put_price,
        'straddle_price': call_price + put_price if not (pd.isna(call_price) or pd.isna(put_price)) else np.nan
    }

def get_day_before_expiry_data(df: pd.DataFrame, expiry: datetime) -> pd.DataFrame:
    """
    Get option chain data from day before expiry.
    """
    # Filter for expiry
    expiry_data = df[df['expiry'] == expiry].copy()
    
    if len(expiry_data) == 0:
        return pd.DataFrame()
    
    # Only use data BEFORE expiry
    expiry_data = expiry_data[expiry_data['date'] < expiry].copy()
    
    if len(expiry_data) == 0:
        return pd.DataFrame()
    
    # Get latest available date before expiry
    available_dates = expiry_data['date'].unique()
    if len(available_dates) == 0:
        return pd.DataFrame()
    
    latest_date = pd.Timestamp(available_dates.max())
    day_before_data = expiry_data[expiry_data['date'] == latest_date].copy()
    
    return day_before_data

def main():
    print("="*100)
    print("MAX PAIN vs Underlying Price Comparison")
    print("="*100)
    
    # Load data
    print("\nLoading data...")
    data_file = Path('data/processed/banknifty_option_chain_cleaned.parquet')
    
    if not data_file.exists():
        # Try CSV fallback
        data_file = Path('data/processed/banknifty_option_chain_cleaned.csv')
        if not data_file.exists():
            print(f"Error: Data file not found!")
            return
    
    if data_file.suffix == '.parquet':
        try:
            df = pd.read_parquet(str(data_file), engine='pyarrow')
        except:
            df = pd.read_parquet(str(data_file), engine='fastparquet')
    else:
        df = pd.read_csv(str(data_file))
    
    df['date'] = pd.to_datetime(df['date'])
    df['expiry'] = pd.to_datetime(df['expiry'])
    
    print(f"✓ Loaded {len(df):,} rows")
    print(f"Date range: {df['date'].min().date()} to {df['date'].max().date()}")
    
    # Get unique expiries
    expiries = sorted(df['expiry'].unique())
    print(f"Total expiries: {len(expiries)}")
    
    # Process each expiry
    print("\nProcessing expiries...")
    results = []
    
    for expiry in expiries:
        # Get day before expiry data
        day_before_data = get_day_before_expiry_data(df, expiry)
        
        if len(day_before_data) == 0:
            continue
        
        # Calculate MAX PAIN
        max_pain_info = calculate_max_pain(day_before_data)
        
        # Calculate Max OI strike (with 20% dominance threshold)
        max_oi_info = calculate_max_oi_strike(day_before_data, dominance_threshold=1.2)
        
        # Calculate distance metrics for MAX PAIN
        spot_price = max_pain_info['spot_price']
        max_pain_strike = max_pain_info['max_pain_strike']
        
        if not pd.isna(spot_price) and not pd.isna(max_pain_strike):
            max_pain_distance_abs = abs(spot_price - max_pain_strike)
            max_pain_distance_pct = (max_pain_distance_abs / max_pain_strike) * 100
        else:
            max_pain_distance_abs = np.nan
            max_pain_distance_pct = np.nan
        
        # Calculate distance metrics for Max OI
        max_oi_strike = max_oi_info['max_oi_strike']
        if not pd.isna(spot_price) and not pd.isna(max_oi_strike):
            max_oi_distance_abs = abs(spot_price - max_oi_strike)
            max_oi_distance_pct = (max_oi_distance_abs / max_oi_strike) * 100
        else:
            max_oi_distance_abs = np.nan
            max_oi_distance_pct = np.nan
        
        # Get the date used
        data_date = day_before_data['date'].iloc[0] if len(day_before_data) > 0 else None
        
        # Get settlement price (spot on expiry day)
        expiry_day_data = df[(df['expiry'] == expiry) & (df['date'] == expiry)]
        if len(expiry_day_data) > 0:
            settlement_price = expiry_day_data['spot_price'].dropna().iloc[0] if len(expiry_day_data['spot_price'].dropna()) > 0 else np.nan
        else:
            settlement_price = np.nan
        
        # Calculate distance from settlement to MAX PAIN
        if not pd.isna(settlement_price) and not pd.isna(max_pain_strike):
            settlement_to_max_pain_abs = abs(settlement_price - max_pain_strike)
            settlement_to_max_pain_pct = (settlement_to_max_pain_abs / max_pain_strike) * 100
        else:
            settlement_to_max_pain_abs = np.nan
            settlement_to_max_pain_pct = np.nan
        
        # Calculate distance from settlement to Max OI
        if not pd.isna(settlement_price) and not pd.isna(max_oi_strike):
            settlement_to_max_oi_abs = abs(settlement_price - max_oi_strike)
            settlement_to_max_oi_pct = (settlement_to_max_oi_abs / max_oi_strike) * 100
        else:
            settlement_to_max_oi_abs = np.nan
            settlement_to_max_oi_pct = np.nan
        
        results.append({
            'expiry': expiry,
            'data_date': data_date,
            'spot_price': spot_price,
            'max_pain_strike': max_pain_strike,
            'max_pain_distance_points': max_pain_distance_abs,
            'max_pain_distance_pct': max_pain_distance_pct,
            'max_pain_oi': max_pain_info['max_pain_oi'],
            'max_pain_loss': max_pain_info.get('max_pain_loss', np.nan),
            'max_oi_strike': max_oi_strike,
            'max_oi': max_oi_info['max_oi'],
            'max_oi_dominance_ratio': max_oi_info['dominance_ratio'],
            'max_oi_meets_threshold': max_oi_info['meets_threshold'],
            'max_oi_distance_points': max_oi_distance_abs,
            'max_oi_distance_pct': max_oi_distance_pct,
            'call_price': max_oi_info['call_price'],
            'put_price': max_oi_info['put_price'],
            'straddle_price': max_oi_info['straddle_price'],
            'settlement_price': settlement_price,
            'settlement_to_max_pain_points': settlement_to_max_pain_abs,
            'settlement_to_max_pain_pct': settlement_to_max_pain_pct,
            'settlement_to_max_oi_points': settlement_to_max_oi_abs,
            'settlement_to_max_oi_pct': settlement_to_max_oi_pct
        })
    
    # Create results dataframe
    results_df = pd.DataFrame(results)
    
    if len(results_df) == 0:
        print("\nNo data found!")
        return
    
    # Sort by expiry
    results_df = results_df.sort_values('expiry').reset_index(drop=True)
    
    # Format for display
    display_df = results_df.copy()
    display_df['expiry'] = display_df['expiry'].dt.strftime('%Y-%m-%d')
    display_df['data_date'] = display_df['data_date'].dt.strftime('%Y-%m-%d')
    
    # Format numeric columns
    display_df['spot_price'] = display_df['spot_price'].round(2)
    display_df['max_pain_strike'] = display_df['max_pain_strike'].round(0).astype(int)
    display_df['max_pain_distance_points'] = display_df['max_pain_distance_points'].round(2)
    display_df['max_pain_distance_pct'] = display_df['max_pain_distance_pct'].round(2)
    display_df['max_pain_oi'] = display_df['max_pain_oi'].round(0).astype(int)
    display_df['max_pain_loss'] = display_df['max_pain_loss'].round(0)
    display_df['max_oi_strike'] = display_df['max_oi_strike'].round(0).astype(int)
    display_df['max_oi'] = display_df['max_oi'].round(0).astype(int)
    display_df['max_oi_dominance_ratio'] = display_df['max_oi_dominance_ratio'].round(2)
    display_df['max_oi_distance_points'] = display_df['max_oi_distance_points'].round(2)
    display_df['max_oi_distance_pct'] = display_df['max_oi_distance_pct'].round(2)
    display_df['call_price'] = display_df['call_price'].round(2)
    display_df['put_price'] = display_df['put_price'].round(2)
    display_df['straddle_price'] = display_df['straddle_price'].round(2)
    display_df['settlement_price'] = display_df['settlement_price'].round(2)
    display_df['settlement_to_max_pain_points'] = display_df['settlement_to_max_pain_points'].round(2)
    display_df['settlement_to_max_pain_pct'] = display_df['settlement_to_max_pain_pct'].round(2)
    display_df['settlement_to_max_oi_points'] = display_df['settlement_to_max_oi_points'].round(2)
    display_df['settlement_to_max_oi_pct'] = display_df['settlement_to_max_oi_pct'].round(2)
    
    # Rename columns for display
    display_df = display_df.rename(columns={
        'expiry': 'Expiry',
        'data_date': 'Data Date',
        'spot_price': 'Spot',
        'max_pain_strike': 'MAX PAIN',
        'max_pain_distance_pct': 'Spot→MAX PAIN %',
        'max_oi_strike': 'Max OI',
        'max_oi_dominance_ratio': 'OI Dom',
        'max_oi_meets_threshold': 'Meets 20%',
        'max_oi_distance_pct': 'Spot→Max OI %',
        'settlement_price': 'Settlement',
        'settlement_to_max_pain_pct': 'Sett→MAX PAIN %',
        'settlement_to_max_oi_pct': 'Sett→Max OI %',
        'straddle_price': 'Straddle ₹'
    })
    
    # Select key columns for display
    key_cols = ['Expiry', 'Spot', 'MAX PAIN', 'Sett→MAX PAIN %', 
                'Max OI', 'OI Dom', 'Meets 20%', 'Sett→Max OI %', 'Settlement']
    display_df = display_df[[col for col in key_cols if col in display_df.columns]]
    
    # Display table
    print("\n" + "="*100)
    print("MAX PAIN vs Max OI vs Settlement Price Comparison")
    print("="*100)
    print("\nNote: Data Date = Day before expiry used for calculation")
    print("      Spot (Day Before) = Spot price on day before expiry")
    print("      Settlement Price = Spot price on expiry day (actual settlement)")
    print("      MAX PAIN = Strike where option writers have max loss")
    print("      Max OI = Strike with highest combined OI (requires 20% dominance)")
    print("      Settlement Distance = How far settlement was from each strike\n")
    
    # Set pandas display options
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', None)
    pd.set_option('display.max_colwidth', None)
    
    print(display_df.to_string(index=False))
    
    # Summary statistics
    print("\n" + "="*100)
    print("Summary Statistics")
    print("="*100)
    
    valid_settlement = results_df.dropna(subset=['settlement_price'])
    valid_max_pain = results_df.dropna(subset=['settlement_to_max_pain_pct'])
    valid_max_oi = results_df.dropna(subset=['settlement_to_max_oi_pct'])
    valid_max_oi_threshold = results_df[results_df['max_oi_meets_threshold'] == True].dropna(subset=['settlement_to_max_oi_pct'])
    
    if len(valid_settlement) > 0:
        print(f"\nTotal expiries analyzed: {len(results_df)}")
        print(f"Expiries with valid settlement data: {len(valid_settlement)}")
        
        if len(valid_max_pain) > 0:
            print(f"\n--- Settlement vs MAX PAIN (Financial Loss Method) ---")
            print(f"  Mean distance: {valid_max_pain['settlement_to_max_pain_pct'].mean():.2f}%")
            print(f"  Median distance: {valid_max_pain['settlement_to_max_pain_pct'].median():.2f}%")
            print(f"  Std deviation: {valid_max_pain['settlement_to_max_pain_pct'].std():.2f}%")
            print(f"  Min distance: {valid_max_pain['settlement_to_max_pain_pct'].min():.2f}%")
            print(f"  Max distance: {valid_max_pain['settlement_to_max_pain_pct'].max():.2f}%")
            
            print(f"\n  Pinning Distribution (Settlement within X% of MAX PAIN):")
            print(f"    Within 0.5%: {(valid_max_pain['settlement_to_max_pain_pct'] <= 0.5).sum()} ({100*(valid_max_pain['settlement_to_max_pain_pct'] <= 0.5).sum()/len(valid_max_pain):.1f}%)")
            print(f"    Within 1.0%: {(valid_max_pain['settlement_to_max_pain_pct'] <= 1.0).sum()} ({100*(valid_max_pain['settlement_to_max_pain_pct'] <= 1.0).sum()/len(valid_max_pain):.1f}%)")
            print(f"    Within 1.5%: {(valid_max_pain['settlement_to_max_pain_pct'] <= 1.5).sum()} ({100*(valid_max_pain['settlement_to_max_pain_pct'] <= 1.5).sum()/len(valid_max_pain):.1f}%)")
            print(f"    Within 2.0%: {(valid_max_pain['settlement_to_max_pain_pct'] <= 2.0).sum()} ({100*(valid_max_pain['settlement_to_max_pain_pct'] <= 2.0).sum()/len(valid_max_pain):.1f}%)")
        
        if len(valid_max_oi) > 0:
            print(f"\n--- Settlement vs Max OI Strike (ALL expiries) ---")
            print(f"  Mean distance: {valid_max_oi['settlement_to_max_oi_pct'].mean():.2f}%")
            print(f"  Median distance: {valid_max_oi['settlement_to_max_oi_pct'].median():.2f}%")
            print(f"  Std deviation: {valid_max_oi['settlement_to_max_oi_pct'].std():.2f}%")
            print(f"  Min distance: {valid_max_oi['settlement_to_max_oi_pct'].min():.2f}%")
            print(f"  Max distance: {valid_max_oi['settlement_to_max_oi_pct'].max():.2f}%")
            
            print(f"\n  Pinning Distribution (Settlement within X% of Max OI):")
            print(f"    Within 0.5%: {(valid_max_oi['settlement_to_max_oi_pct'] <= 0.5).sum()} ({100*(valid_max_oi['settlement_to_max_oi_pct'] <= 0.5).sum()/len(valid_max_oi):.1f}%)")
            print(f"    Within 1.0%: {(valid_max_oi['settlement_to_max_oi_pct'] <= 1.0).sum()} ({100*(valid_max_oi['settlement_to_max_oi_pct'] <= 1.0).sum()/len(valid_max_oi):.1f}%)")
            print(f"    Within 1.5%: {(valid_max_oi['settlement_to_max_oi_pct'] <= 1.5).sum()} ({100*(valid_max_oi['settlement_to_max_oi_pct'] <= 1.5).sum()/len(valid_max_oi):.1f}%)")
            print(f"    Within 2.0%: {(valid_max_oi['settlement_to_max_oi_pct'] <= 2.0).sum()} ({100*(valid_max_oi['settlement_to_max_oi_pct'] <= 2.0).sum()/len(valid_max_oi):.1f}%)")
        
        if len(valid_max_oi_threshold) > 0:
            print(f"\n--- Settlement vs Max OI Strike (WITH 20% Dominance Threshold) ---")
            print(f"  Expiries meeting threshold: {len(valid_max_oi_threshold)} / {len(valid_settlement)} ({100*len(valid_max_oi_threshold)/len(valid_settlement):.1f}%)")
            print(f"  Mean distance: {valid_max_oi_threshold['settlement_to_max_oi_pct'].mean():.2f}%")
            print(f"  Median distance: {valid_max_oi_threshold['settlement_to_max_oi_pct'].median():.2f}%")
            print(f"  Std deviation: {valid_max_oi_threshold['settlement_to_max_oi_pct'].std():.2f}%")
            print(f"  Min distance: {valid_max_oi_threshold['settlement_to_max_oi_pct'].min():.2f}%")
            print(f"  Max distance: {valid_max_oi_threshold['settlement_to_max_oi_pct'].max():.2f}%")
            
            print(f"\n  Pinning Distribution (Settlement within X% of Max OI with 20% dominance):")
            print(f"    Within 0.5%: {(valid_max_oi_threshold['settlement_to_max_oi_pct'] <= 0.5).sum()} ({100*(valid_max_oi_threshold['settlement_to_max_oi_pct'] <= 0.5).sum()/len(valid_max_oi_threshold):.1f}%)")
            print(f"    Within 1.0%: {(valid_max_oi_threshold['settlement_to_max_oi_pct'] <= 1.0).sum()} ({100*(valid_max_oi_threshold['settlement_to_max_oi_pct'] <= 1.0).sum()/len(valid_max_oi_threshold):.1f}%)")
            print(f"    Within 1.5%: {(valid_max_oi_threshold['settlement_to_max_oi_pct'] <= 1.5).sum()} ({100*(valid_max_oi_threshold['settlement_to_max_oi_pct'] <= 1.5).sum()/len(valid_max_oi_threshold):.1f}%)")
            print(f"    Within 2.0%: {(valid_max_oi_threshold['settlement_to_max_oi_pct'] <= 2.0).sum()} ({100*(valid_max_oi_threshold['settlement_to_max_oi_pct'] <= 2.0).sum()/len(valid_max_oi_threshold):.1f}%)")
        
        print(f"\n--- Comparison Summary ---")
        if len(valid_max_pain) > 0 and len(valid_max_oi_threshold) > 0:
            print(f"  MAX PAIN mean distance: {valid_max_pain['settlement_to_max_pain_pct'].mean():.2f}%")
            print(f"  Max OI (20% threshold) mean distance: {valid_max_oi_threshold['settlement_to_max_oi_pct'].mean():.2f}%")
            improvement = valid_max_pain['settlement_to_max_pain_pct'].mean() - valid_max_oi_threshold['settlement_to_max_oi_pct'].mean()
            print(f"  Improvement using Max OI: {improvement:.2f} percentage points")
    
    # Save to CSV
    output_file = 'data/processed/max_pain_comparison.csv'
    results_df.to_csv(output_file, index=False)
    print(f"\n✓ Results saved to {output_file}")
    
    print("\n" + "="*100)

if __name__ == '__main__':
    main()

