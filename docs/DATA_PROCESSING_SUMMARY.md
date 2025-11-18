# Bank Nifty Option Data - Processing Summary

## Data Processing Complete ✅

**Date Processed**: $(date)

## Input Files
- **Location**: `data/raw/nse_archives/banknifty_option_data/`
- **Format**: Separate CE (Call) and PE (Put) CSV files
- **Date Ranges**: 3-month intervals from June 2024 to November 2025
- **Total Files**: 12 files (6 CE + 6 PE pairs)

## Output Files
- **CSV**: `data/processed/banknifty_option_chain_combined.csv`
- **Parquet**: `data/processed/banknifty_option_chain_combined.parquet` (recommended for faster loading)

## Dataset Statistics

### Overall
- **Total Rows**: 159,560
- **Date Range**: June 3, 2024 to August 28, 2025
- **Trading Days**: 309 unique dates
- **Weekly Expiries**: 40 unique expiry dates
- **Unique Strikes**: 423 different strike prices

### Data Structure
Columns:
- `date`: Trading date
- `expiry`: Expiry date
- `strike`: Strike price
- `call_oi`: Call Open Interest
- `put_oi`: Put Open Interest
- `combined_oi`: Combined OI (call_oi + put_oi)
- `call_price`: Call option price (Close/LTP)
- `put_price`: Put option price (Close/LTP)
- `spot_price`: Bank Nifty spot price

### Data Quality
- ✅ No missing OI data (call_oi and put_oi complete)
- ⚠️ Some missing spot_price (27,261 rows, ~17%) - can be filled from other sources if needed

## Weekly Expiries Included

The dataset includes 40 weekly expiry dates, covering:
- June 2024 through August 2025
- Mostly Thursday expiries (some Wednesday expiries included)
- Multiple strikes per expiry (ranging from ~300 to ~11,000 strikes per expiry)

## Usage

### Load the combined dataset:
```python
import pandas as pd

# Load parquet (faster)
df = pd.read_parquet('data/processed/banknifty_option_chain_combined.parquet')

# Or load CSV
df = pd.read_csv('data/processed/banknifty_option_chain_combined.csv')
```

### Get option chain for a specific date:
```python
# Get data for a specific trading date
date_data = df[df['date'] == '2024-06-03']

# Get data for a specific expiry
expiry_data = df[df['expiry'] == '2024-06-05']

# Get data for specific date and expiry
snapshot = df[(df['date'] == '2024-06-03') & (df['expiry'] == '2024-06-05')]
```

### Find MAX PAIN strike:
```python
# For a specific expiry on a specific date
snapshot = df[(df['date'] == '2024-06-03') & (df['expiry'] == '2024-06-05')]
max_pain_strike = snapshot.loc[snapshot['combined_oi'].idxmax()]
print(f"MAX PAIN Strike: {max_pain_strike['strike']:.0f}")
print(f"Combined OI: {max_pain_strike['combined_oi']:,.0f}")
```

## Next Steps

1. ✅ Data collection complete
2. ⏭️ Proceed to Phase 3: Signal Computation
   - Calculate dominant OI strike
   - Calculate OI centroid
   - Calculate proximity (spot to MAX PAIN)
   - Detect IV regime
   - Identify round number strikes

## Notes

- Data represents **end-of-day** snapshots (not intraday)
- For 10:30 AM entry decisions, use opening price as approximation
- Spot price missing in some rows - may need to fill from separate spot price data
- All OI values are in number of contracts (not lot size)

