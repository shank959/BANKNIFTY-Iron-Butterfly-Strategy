"""
Run Walk-Forward Validation

This script performs walk-forward validation on all expiries ensuring no data leakage.
"""

import sys
from pathlib import Path
import pandas as pd
from datetime import datetime

# Add src to path
src_path = Path(__file__).parent / 'src'
sys.path.insert(0, str(src_path))

from backtesting.walk_forward_validator import WalkForwardValidator

def main():
    print("="*80)
    print("MAX PAIN Strategy - Walk-Forward Validation")
    print("="*80)
    
    # Load data
    print("\nLoading data...")
    df = pd.read_parquet('data/processed/banknifty_option_chain_cleaned.parquet', engine='pyarrow')
    df['date'] = pd.to_datetime(df['date'])
    df['expiry'] = pd.to_datetime(df['expiry'])
    
    print(f"✓ Loaded {len(df):,} rows")
    print(f"Date range: {df['date'].min().date()} to {df['date'].max().date()}")
    
    # Get sorted expiries
    expiries = sorted(df['expiry'].unique())
    print(f"Total expiries: {len(expiries)}")
    
    # Initialize validator
    print("\nInitializing walk-forward validator...")
    validator = WalkForwardValidator(
        capital=100000,
        risk_per_trade=0.02,
        proximity_threshold=0.015
    )
    
    # Run walk-forward validation
    print("\nRunning walk-forward validation...")
    print("(This ensures no data leakage - each expiry uses only past data)")
    print("-"*80)
    
    results_df = validator.walk_forward_validation(
        df,
        expiries,
        training_period_days=60,
        min_training_expiries=5
    )
    
    # Check for leakage
    print("\n" + "="*80)
    print("DATA LEAKAGE CHECK")
    print("="*80)
    leakage_check = validator.check_data_leakage(results_df)
    
    print(f"Total expiries: {leakage_check['total_expiries']}")
    print(f"Expiries with valid signals: {leakage_check['expiries_with_valid_signals']}")
    print(f"Expiries with future data: {leakage_check['expiries_with_future_data']}")
    print(f"Leakage detected: {leakage_check['leakage_detected']}")
    
    if leakage_check['leakage_detected']:
        print("\n✗ WARNING: Data leakage detected! Review code.")
        return
    else:
        print("\n✓ No data leakage detected - validation is clean!")
    
    # Summary statistics
    print("\n" + "="*80)
    print("VALIDATION SUMMARY")
    print("="*80)
    
    valid_results = results_df[~results_df.get('skipped', True)]
    signals = [r.get('signal', {}) for r in valid_results if r.get('signal', {}).get('signal', False)]
    
    print(f"Total expiries validated: {len(valid_results)}")
    print(f"Signals generated: {len(signals)}")
    print(f"Signal rate: {len(signals)/len(valid_results)*100:.1f}%")
    
    if len(signals) > 0:
        print(f"\nSignal Statistics:")
        avg_confidence = sum(s.get('confidence', 0) for s in signals) / len(signals)
        avg_oi = sum(s.get('oi_dominance_ratio', 0) for s in signals) / len(signals)
        print(f"  Average confidence: {avg_confidence:.2%}")
        print(f"  Average OI dominance: {avg_oi:.2f}x")
    
    # Save results
    output_file = 'data/processed/walk_forward_validation_results.csv'
    
    # Flatten results for CSV
    flat_results = []
    for _, row in results_df.iterrows():
        flat_row = {'expiry': row['expiry'], 'skipped': row.get('skipped', False)}
        if row.get('signal'):
            flat_row.update({f'signal_{k}': v for k, v in row['signal'].items()})
        if row.get('position'):
            flat_row.update({f'position_{k}': v for k, v in row['position'].items() if k != 'expiry'})
        flat_results.append(flat_row)
    
    results_flat_df = pd.DataFrame(flat_results)
    results_flat_df.to_csv(output_file, index=False)
    
    print(f"\n✓ Results saved to {output_file}")
    print("\n✓ Walk-forward validation complete!")

if __name__ == '__main__':
    main()

