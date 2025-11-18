# Strategy Pivot Summary - MAX PAIN → Max OI

## What Changed

### Original Strategy (Incorrect)
- Used **MAX PAIN** (financial loss method)
- Result: Settlement was **23.27%** away from MAX PAIN on average
- **0%** of expiries within 2% of MAX PAIN
- Strategy would have performed poorly

### New Strategy (Correct)
- Uses **Max OI strike** with **≥20% dominance threshold**
- Result: Settlement is **2.56%** away from Max OI on average (when threshold met)
- **50%** of expiries within 1.0% of Max OI
- **75%** of expiries within 2.0% of Max OI
- Much better predictor of settlement!

## Key Findings

### MAX PAIN (Financial Loss Method)
- **Mean distance**: 23.27%
- **Median distance**: 21.71%
- **Pinning rate**: 0% within 2%
- **Conclusion**: Does NOT predict settlement well

### Max OI Strike (All Expiries)
- **Mean distance**: 2.84%
- **Median distance**: 1.75%
- **Pinning rate**: 53.8% within 2%
- **Conclusion**: Good predictor

### Max OI Strike (With 20% Dominance Threshold)
- **Mean distance**: 2.56%
- **Median distance**: 1.06%
- **Pinning rate**: 75% within 2%
- **Filter rate**: Only 30.8% of expiries meet threshold
- **Conclusion**: Best predictor, but filters out many expiries

## Updated Entry Criteria

1. **Max OI Strike**: Strike with highest combined OI
2. **Dominance Threshold**: Max OI must be ≥20% higher than next highest OI strike
3. **Price Proximity**: Spot within 1-1.5% of Max OI strike
4. **Data**: Uses day-before-expiry data

## Code Changes

### Signal Generator (`signal_generator.py`)
- Changed from `_calculate_max_pain()` to `_calculate_max_oi_strike()`
- Added `oi_dominance_threshold` parameter (default 1.2 = 20%)
- Returns `max_oi_strike` instead of `max_pain_strike`
- All references updated

### Position Sizer
- No changes needed (uses `straddle_strike` which comes from signal)

### Walk-Forward Validator
- Updated to use new signal generator with dominance threshold

## Why This Makes Sense

1. **MAX PAIN (financial loss)** can be skewed by far OTM strikes with high OI
2. **Max OI** focuses on where actual trading interest is concentrated
3. **Dominance threshold** ensures there's a clear "winner" strike
4. **Market makers** are more likely to pin to strikes with concentrated OI

## Expected Impact

- **Better signal quality**: Only trades when Max OI is clearly dominant
- **Better pinning**: Settlement much closer to Max OI strike
- **Lower signal rate**: Only ~30% of expiries meet 20% threshold
- **Higher win rate**: Better pinning = better strategy performance

## Next Steps

1. ✅ Updated signal generator to use Max OI
2. ✅ Added 20% dominance threshold
3. ⏭️ Test signal generation on historical data
4. ⏭️ Run backtests with new criteria
5. ⏭️ Analyze performance vs old MAX PAIN method


