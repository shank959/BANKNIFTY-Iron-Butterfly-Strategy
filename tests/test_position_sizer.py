"""
Test script for position sizer
"""

import sys
from pathlib import Path
import pandas as pd
from datetime import datetime

# Add src to path
src_path = Path(__file__).parent / 'src'
sys.path.insert(0, str(src_path))

from strategy.signal_generator import MAXPainSignalGenerator
from strategy.position_sizer import PositionSizer

# Load data
print("Loading data...")
df = pd.read_parquet('data/processed/banknifty_option_chain_cleaned.parquet', engine='pyarrow')
df['date'] = pd.to_datetime(df['date'])
df['expiry'] = pd.to_datetime(df['expiry'])

print(f"Loaded {len(df):,} rows")

# Initialize signal generator and position sizer
signal_gen = MAXPainSignalGenerator()
position_sizer = PositionSizer(
    capital=100000,  # ₹1 lakh
    risk_per_trade=0.02,  # 2%
    lot_size=15  # Bank Nifty lot size
)

# Load signals
signals_df = pd.read_csv('data/processed/signals_generated.csv')
signals_df['expiry'] = pd.to_datetime(signals_df['expiry'])

# Filter only valid signals
valid_signals = signals_df[signals_df['signal'] == True].copy()

print(f"\nProcessing {len(valid_signals)} signals for position sizing...")
print("=" * 100)

positions = []
for idx, signal_row in valid_signals.iterrows():
    # Convert row to signal dict
    signal = signal_row.to_dict()
    expiry = signal['expiry']
    
    # Size position
    position = position_sizer.size_position(signal, df, expiry)
    positions.append(position)
    
    if position.get('position_size_lots', 0) > 0:
        print(f"\n✓ Position sized for {expiry.date()}")
        print(f"  MAX PAIN Strike: {position['straddle_strike']:.0f}")
        print(f"  Position Size: {position['position_size_lots']} lots")
        print(f"  Premium Collected: ₹{position['straddle_premium_per_lot']:.2f}/lot")
        print(f"  Wing Cost: ₹{position['wing_cost_per_lot']:.2f}/lot")
        print(f"  Net Credit: ₹{position['net_credit_per_lot']:.2f}/lot")
        print(f"  Total Net Credit: ₹{position['net_credit_after_slippage'] * position['position_size_lots']:.2f}")
        print(f"  Max Profit: ₹{position['max_profit_rupees']:.2f}")
        print(f"  Max Loss: ₹{position['max_loss_total_rupees']:.2f}")
        print(f"  Risk-Reward: {position['risk_reward_ratio']:.2f}:1")
        print(f"  Break-even: {position['break_even_down']:.0f} - {position['break_even_up']:.0f}")
        print(f"  Profit Target (60%): ₹{position['profit_target_rupees']:.2f}")
        print(f"  Margin Required: ₹{position['margin_required']:.2f}")
    else:
        print(f"\n✗ No position for {expiry.date()}: {position.get('reason', 'Unknown')}")

# Summary
print("\n" + "=" * 100)
print("POSITION SIZING SUMMARY")
print("=" * 100)

positions_df = pd.DataFrame(positions)
valid_positions = positions_df[positions_df['position_size_lots'] > 0]

print(f"\nTotal signals: {len(valid_signals)}")
print(f"Positions sized: {len(valid_positions)}")
print(f"Success rate: {len(valid_positions)/len(valid_signals):.1%}")

if len(valid_positions) > 0:
    print(f"\nPosition Statistics:")
    print(f"  Average position size: {valid_positions['position_size_lots'].mean():.1f} lots")
    print(f"  Average net credit: ₹{valid_positions['net_credit_per_lot'].mean():.2f}/lot")
    print(f"  Average max profit: ₹{valid_positions['max_profit_rupees'].mean():.2f}")
    print(f"  Average max loss: ₹{valid_positions['max_loss_total_rupees'].mean():.2f}")
    print(f"  Average risk-reward: {valid_positions['risk_reward_ratio'].mean():.2f}:1")
    print(f"  Average margin: ₹{valid_positions['margin_required'].mean():.2f}")
    
    print(f"\nRisk Statistics:")
    print(f"  Total capital at risk: ₹{valid_positions['max_loss_total_rupees'].sum():.2f}")
    print(f"  Average risk per trade: {valid_positions['risk_percentage'].mean():.2f}%")
    print(f"  Total potential profit: ₹{valid_positions['max_profit_rupees'].sum():.2f}")
    
    print(f"\nBest Positions (by Risk-Reward):")
    best_rr = valid_positions.nlargest(5, 'risk_reward_ratio')
    for idx, pos in best_rr.iterrows():
        print(f"  {pos['expiry'].date()}: R:R={pos['risk_reward_ratio']:.2f}:1, "
              f"Profit=₹{pos['max_profit_rupees']:.2f}, Loss=₹{pos['max_loss_total_rupees']:.2f}")

# Save results
positions_df.to_csv('data/processed/positions_sized.csv', index=False)
print(f"\n✓ Results saved to data/processed/positions_sized.csv")

