# Strategy Pivot Analysis - MAX PAIN vs Max OI

## Key Finding

**MAX PAIN (financial loss method) does NOT predict settlement well.**
**Max OI strike (with dominance threshold) predicts settlement much better.**

## Results Comparison

### MAX PAIN (Financial Loss Method)
- Mean settlement distance: **23.27%**
- Median settlement distance: **21.71%**
- **0%** of expiries within 1.5% of MAX PAIN
- **0%** of expiries within 2.0% of MAX PAIN

**Conclusion**: MAX PAIN is NOT a good predictor of settlement price.

### Max OI Strike (All Expiries)
- Mean settlement distance: **2.84%**
- Median settlement distance: **1.75%**
- **38.5%** within 1.5%
- **53.8%** within 2.0%

**Conclusion**: Max OI is a much better predictor.

### Max OI Strike (With 20% Dominance Threshold)
- Mean settlement distance: **2.56%**
- Median settlement distance: **1.06%**
- **50.0%** within 1.0%
- **50.0%** within 1.5%
- **75.0%** within 2.0%
- Only **30.8%** of expiries meet the threshold

**Conclusion**: Max OI with 20% dominance threshold is the best predictor, but filters out many expiries.

## Why This Makes Sense

1. **MAX PAIN (financial loss)** considers all strikes and their losses, which can be dominated by far OTM strikes with high OI
2. **Max OI** focuses on where actual trading interest is concentrated
3. **Dominance threshold** ensures there's a clear "winner" strike, making pinning more likely

## Strategy Recommendation

**Pivot from MAX PAIN to Max OI with dominance threshold:**

1. **Entry Signal**: Max OI strike must be ≥20% higher than next highest OI strike
2. **Price Proximity**: Spot within 1-1.5% of Max OI strike
3. **Position**: Sell straddle at Max OI strike, buy wings at ±300 points

This should significantly improve strategy performance.


