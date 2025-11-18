# Column Retention Summary

## ✅ Columns KEPT in Final Dataset (23 columns total)

### Core Columns (9)
1. **`date`** - Trading date (from "Date")
2. **`expiry`** - Expiry date (from "Expiry")
3. **`strike`** - Strike price (from "Strike Price")
4. **`call_oi`** - Call Open Interest (from "Open Int" in CE files)
5. **`put_oi`** - Put Open Interest (from "Open Int" in PE files)
6. **`combined_oi`** - Combined OI (calculated: call_oi + put_oi)
7. **`call_price`** - Call option price (from "Close"/"LTP" in CE files)
8. **`put_price`** - Put option price (from "Close"/"LTP" in PE files)
9. **`spot_price`** - Bank Nifty spot price ✅ **KEPT** (from "Underlying Value")

### Price Data Columns (8)
10. **`call_open`** - Call opening price (from "Open" in CE files)
11. **`call_high`** - Call high price (from "High" in CE files)
12. **`call_low`** - Call low price (from "Low" in CE files)
13. **`call_settle_price`** - Call settlement price (from "Settle Price" in CE files)
14. **`put_open`** - Put opening price (from "Open" in PE files)
15. **`put_high`** - Put high price (from "High" in PE files)
16. **`put_low`** - Put low price (from "Low" in PE files)
17. **`put_settle_price`** - Put settlement price (from "Settle Price" in PE files)

### Volume & Change Columns (6)
18. **`call_volume`** - Call volume (from "No. of contracts" in CE files)
19. **`put_volume`** - Put volume (from "No. of contracts" in PE files)
20. **`combined_volume`** - Combined volume (calculated: call_volume + put_volume)
21. **`call_change_in_oi`** - Call change in OI (from "Change in OI" in CE files)
22. **`put_change_in_oi`** - Put change in OI (from "Change in OI" in PE files)
23. **`combined_change_in_oi`** - Combined change in OI (calculated)

## ❌ Columns REMOVED

1. **Symbol** - Always "BANKNIFTY", redundant
2. **Option type** - Used for merging, not needed in final
3. **LTP** - Last Traded Price (used as fallback for price, not kept separately)
4. **Turnover * in ₹ Lakhs** - Not needed
5. **Premium Turnover ** in ₹ Lakhs** - Not needed

## Data Coverage

### High Coverage (90%+)
- `date`, `expiry`, `strike` - 100%
- `call_oi`, `put_oi`, `combined_oi` - 100%
- `call_price`, `put_price` - ~97%
- `call_settle_price`, `put_settle_price` - ~97%
- `call_volume`, `put_volume`, `combined_volume` - 100%
- `combined_change_in_oi` - 100%

### Medium Coverage (40-90%)
- `spot_price` - 82.9% (132,299 / 159,560 rows)
- `call_open`, `call_high`, `call_low` - ~47%
- `put_open`, `put_high`, `put_low` - ~48%
- `call_change_in_oi` - 45.1%
- `put_change_in_oi` - 46.4%

**Note**: Open/High/Low prices are only available when there was trading activity. Missing values indicate no trading for that strike on that day.

## Spot Price Status

✅ **`spot_price` column IS PRESENT** in the final dataset
- **Coverage**: 82.9% (132,299 / 159,560 rows)
- **Source**: "Underlying Value" column from original CSV files
- **Missing values**: Can be filled from separate spot price data if needed

## kdb+ Integration Added

The project now supports kdb+/q for efficient time-series data handling:

- **Module**: `src/data_collection/kdb_handler.py`
- **Classes**: `KDBHandler`, `KDBStorage`
- **Installation**: `pip install qpython` (open source) or `pip install pyq` (requires kdb+ license)
- **Usage**: Automatically saves to kdb+ when running `parse_option_data.py` (if kdb+ available)

### Benefits of kdb+:
- Fast time-series queries
- Columnar storage (efficient for financial data)
- Native time-series functions
- In-memory capabilities
- Efficient compression

### Example Usage:
```python
from src.data_collection import KDBStorage

# Save to kdb+
kdb = KDBStorage()
kdb.save_option_chain(df, table_name='option_chain')

# Query by date
df = kdb.load_option_chain(date='2024-06-03')

# Query by expiry
df = kdb.load_option_chain(expiry='2024-06-05')
```

