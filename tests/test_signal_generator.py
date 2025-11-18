"""
Test script for signal generator
"""

import sys
from pathlib import Path
import pandas as pd
from datetime import datetime

# Add src to path
src_path = Path(__file__).parent / 'src'
sys.path.insert(0, str(src_path))

from strategy.signal_generator import MAXPainSignalGenerator

# Load data
print("Loading data...")
df = pd.read_parquet('data/processed/banknifty_option_chain_cleaned.parquet', engine='pyarrow')
df['date'] = pd.to_datetime(df['date'])
df['expiry'] = pd.to_datetime(df['expiry'])

print(f"Loaded {len(df):,} rows")
print(f"Date range: {df['date'].min().date()} to {df['date'].max().date()}")
print(f"Unique expiries: {df['expiry'].nunique()}")

# Initialize signal generator
signal_gen = MAXPainSignalGenerator(
    oi_dominance_threshold=1.3,  # 30% higher
    proximity_threshold=0.015,    # 1.5%
    wing_distance=300             # ±300 points
)

# Get unique expiries
expiries = sorted(df['expiry'].unique())

print(f"\nTesting signal generation on {len(expiries)} expiries...")
print("=" * 80)

signals = []
for expiry in expiries:
    signal = signal_gen.generate_signal(df, expiry, entry_time='10:30')
    signals.append(signal)
    
    if signal['signal']:
        print(f"\n✓ SIGNAL GENERATED for {expiry.date()}")
        print(f"  MAX PAIN Strike: {signal['max_pain_strike']:.0f}")
        print(f"  Spot Price: {signal['spot_price']:.2f}")
        print(f"  Proximity: {signal['proximity_pct']*100:.2f}%")
        print(f"  OI Dominance: {signal['oi_dominance_ratio']:.2f}x")
        print(f"  Confidence: {signal['confidence']:.2%}")
        print(f"  Straddle Strike: {signal['straddle_strike']:.0f}")
        print(f"  Call Wing: {signal['call_wing_strike']:.0f}")
        print(f"  Put Wing: {signal['put_wing_strike']:.0f}")
        print(f"  Reasons:")
        for reason in signal['reasons']:
            print(f"    {reason}")
    else:
        print(f"\n✗ No signal for {expiry.date()}: {signal['reasons'][0]}")

# Summary
print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)

signals_df = pd.DataFrame(signals)
total_signals = signals_df['signal'].sum()
total_expiries = len(signals_df)

print(f"Total expiries tested: {total_expiries}")
print(f"Signals generated: {total_signals}")
print(f"Signal rate: {total_signals/total_expiries:.1%}")

if total_signals > 0:
    print(f"\nSignal Statistics:")
    print(f"  Average confidence: {signals_df[signals_df['signal']]['confidence'].mean():.2%}")
    print(f"  Average OI dominance: {signals_df[signals_df['signal']]['oi_dominance_ratio'].mean():.2f}x")
    print(f"  Average proximity: {signals_df[signals_df['signal']]['proximity_pct'].mean()*100:.2f}%")
    
    print(f"\nSignals by expiry:")
    for idx, row in signals_df[signals_df['signal']].iterrows():
        print(f"  {row['expiry'].date()}: MAX PAIN={row['max_pain_strike']:.0f}, "
              f"Confidence={row['confidence']:.2%}")

# Save results
signals_df.to_csv('data/processed/signals_generated.csv', index=False)
print(f"\n✓ Results saved to data/processed/signals_generated.csv")

