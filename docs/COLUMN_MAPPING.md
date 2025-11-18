# Column Mapping: Original NSE Files → Processed Dataset

## Original CSV Columns

From NSE option chain files (CE and PE):
1. **Symbol** - Removed (always BANKNIFTY)
2. **Date** → **`date`** ✅ KEPT
3. **Expiry** → **`expiry`** ✅ KEPT
4. **Option type** - Used for merging, not kept in final
5. **Strike Price** → **`strike`** ✅ KEPT
6. **Open** - Removed (not needed for strategy)
7. **High** - Removed (not needed for strategy)
8. **Low** - Removed (not needed for strategy)
9. **Close** → **`call_price`** or **`put_price`** ✅ KEPT
10. **LTP** - Used as fallback for price, not kept separately
11. **Settle Price** - Removed (can add if needed)
12. **No. of contracts** - Removed (volume, not needed)
13. **Turnover * in ₹ Lakhs** - Removed (not needed)
14. **Premium Turnover ** in ₹ Lakhs** - Removed (not needed)
15. **Open Int** → **`call_oi`** or **`put_oi`** ✅ KEPT
16. **Change in OI** - Removed (can calculate if needed)
17. **Underlying Value** → **`spot_price`** ✅ KEPT

## Final Processed Dataset Columns

1. **`date`** - Trading date
2. **`expiry`** - Expiry date
3. **`strike`** - Strike price
4. **`call_oi`** - Call Open Interest
5. **`put_oi`** - Put Open Interest
6. **`combined_oi`** - Combined OI (call_oi + put_oi) - **CALCULATED**
7. **`call_price`** - Call option price (Close/LTP)
8. **`put_price`** - Put option price (Close/LTP)
9. **`spot_price`** - Bank Nifty spot price (Underlying Value) ✅ **KEPT**

## Notes

- **Spot Price Coverage**: 82.9% (132,299 / 159,560 rows have spot_price)
- Missing spot_price can be filled from separate spot price data if needed
- All essential columns for MAX PAIN strategy are preserved
- Removed columns were either redundant or not needed for the strategy

## Columns That Could Be Added Back

If needed, we can add:
- **Volume** (No. of contracts)
- **Change in OI** (daily change)
- **Settle Price** (for settlement analysis)
- **Open/High/Low** (for intraday analysis)

