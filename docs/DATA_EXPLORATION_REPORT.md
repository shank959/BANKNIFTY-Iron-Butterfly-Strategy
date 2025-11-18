# Data Exploration and Cleaning Report

## Dataset Overview

- **Total Rows**: 159,560
- **Total Columns**: 24 (including `days_to_expiry`)
- **Date Range**: June 3, 2024 to August 28, 2025
- **Expiry Range**: June 5, 2024 to March 26, 2026
- **Unique Trading Days**: 309
- **Unique Expiries**: 40
- **Unique Strikes**: 423
- **Memory Usage**: 28 MB

## Data Quality Assessment

### ✅ **EXCELLENT QUALITY**

1. **No Duplicates**: Zero duplicate rows (date + expiry + strike combinations are unique)
2. **Data Consistency**: 
   - Combined OI = Call OI + Put OI ✅ (0 mismatches)
   - Combined Volume = Call Volume + Put Volume ✅ (0 mismatches)
   - Combined Change in OI = Call Change + Put Change ✅ (0 mismatches)
3. **Date/Expiry Logic**: All expiries are >= trading dates ✅
4. **Price Relationships**: No invalid high < low relationships ✅

### ⚠️ **EXPECTED MISSING VALUES**

Missing values are **expected and normal** for financial options data:

1. **Open/High/Low Prices** (~50% missing):
   - Missing when there was no trading activity for that strike
   - This is normal - not all strikes trade every day
   - **Action**: No cleaning needed

2. **Change in OI** (~45-55% missing):
   - Missing when OI didn't change or wasn't tracked
   - **Action**: No cleaning needed

3. **Spot Price** (17% missing):
   - Some rows don't have underlying spot price
   - **Action**: Can be filled from separate spot price data if needed

4. **Settlement Prices** (~3% missing):
   - Missing for some strikes/expiries
   - **Action**: Acceptable, only needed for settlement analysis

### ✅ **NORMAL NEGATIVE VALUES**

Negative values in **Change in OI** are **normal and expected**:
- OI can decrease (negative change) when positions are closed
- ~22k-25k rows have negative changes (normal market behavior)
- **Action**: No cleaning needed

### 🔍 **OUTLIERS DETECTED**

1. **Extreme OI Values**:
   - 3 rows with combined_oi > 10M (max: 24.9M)
   - These are likely valid (highly liquid strikes)
   - **Action**: Keep, but flag for review

2. **Days to Expiry Range**:
   - Min: 0 days (expiry day)
   - Max: 372 days (~1 year)
   - Mean: 48.6 days
   - **Action**: Acceptable range

3. **Strike Price Range**:
   - Min: 26,000
   - Max: 80,000
   - Mean: 51,650
   - **Action**: Reasonable for Bank Nifty

## Data Cleaning Actions Taken

1. ✅ **Removed Duplicates**: 0 duplicates found (none removed)
2. ✅ **Fixed Combined Metrics**: Verified all calculated columns are correct
3. ✅ **Validated Price Relationships**: All high >= low relationships valid
4. ✅ **Ensured Non-negative OI/Volume**: All values are non-negative
5. ✅ **Removed Invalid Dates**: 0 rows with expiry < date (none found)
6. ✅ **Added days_to_expiry**: Calculated column for convenience

## Data Validation Results

### Consistency Checks
- **Combined OI**: Perfect match (0 errors)
- **Combined Volume**: Perfect match (0 errors)
- **Combined Change in OI**: Perfect match (0 errors)

### Price Validation
- **Call prices**: All valid (no high < low)
- **Put prices**: All valid (no high < low)

### Logical Validation
- **Expiry >= Date**: 100% valid
- **OI >= 0**: 100% valid
- **Volume >= 0**: 100% valid

## Recommendations

1. **Keep All Data**: No data removal needed - all values are within acceptable ranges
2. **Missing Values**: Acceptable - represent normal market conditions
3. **Extreme OI Values**: Review the 3 extreme rows manually, but likely valid
4. **Spot Price**: Consider filling missing values from separate spot price data source
5. **Data Ready**: Dataset is clean and ready for analysis

## Files Generated

- **Cleaned Dataset**: `data/processed/banknifty_option_chain_cleaned.parquet`
- **Cleaned CSV**: `data/processed/banknifty_option_chain_cleaned.csv`
- **Original Dataset**: Still available at `data/processed/banknifty_option_chain_combined.parquet`

## Next Steps

✅ Dataset is clean and validated
✅ Ready for Phase 3: Signal Computation
✅ All calculated columns verified
✅ No data quality issues requiring removal

The dataset is **production-ready** for MAX PAIN strategy analysis.

