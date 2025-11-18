# Data Sources Guide for Bank Nifty Options

This guide provides detailed instructions on where to find and download Bank Nifty options data for the MAX PAIN trading strategy.

## Primary Data Sources

### 1. NSE Archives (RECOMMENDED - Most Reliable Historical Data)

**URL**: https://archives.nseindia.com

**What You'll Find**:
- Historical option chain data (OI, bid-ask, volumes)
- Spot prices for Bank Nifty index
- Settlement prices
- Complete historical records

**How to Download**:

1. **Option Chain Data**:
   - Visit: https://archives.nseindia.com
   - Navigate to: **Historical Data** → **Futures & Options** → **Bank Nifty**
   - Select date range and expiry date
   - Download CSV files
   - **File naming**: Usually contains date in filename (e.g., `BANKNIFTY_OPTIONS_20240125.csv`)

2. **Spot Prices**:
   - Visit: https://archives.nseindia.com
   - Navigate to: **Historical Data** → **Indices** → **Bank Nifty**
   - Download daily OHLC data

3. **Settlement Prices**:
   - Visit: https://archives.nseindia.com
   - Navigate to: **Historical Data** → **Futures & Options** → **Settlement Prices**
   - Select Bank Nifty and expiry date

**Storage Location**: Save files in `data/raw/nse_archives/YYYY/MM/` directory

**Pros**:
- ✅ Official NSE source (most reliable)
- ✅ Complete historical data
- ✅ Free access
- ✅ No API rate limits

**Cons**:
- ❌ Manual download required
- ❌ Not real-time
- ❌ CSV format may vary (parser handles common formats)

---

### 2. NSE India Website (Current Data - Manual Export)

**URL**: https://www.nseindia.com/option-chain

**What You'll Find**:
- Current option chain (real-time during market hours)
- OI, bid-ask, volumes
- IV data

**How to Use**:

1. Visit: https://www.nseindia.com/option-chain
2. Select: **Bank Nifty** from dropdown
3. Select: **Weekly** expiry
4. Click: **Export** button (usually CSV or Excel)
5. Save file with naming: `BANKNIFTY_OPTIONS_YYYYMMDD_HHMM.csv`

**Storage Location**: Save in `data/raw/option_chains/YYYY/MM/`

**Pros**:
- ✅ Current/real-time data
- ✅ Easy to access
- ✅ Standard format

**Cons**:
- ❌ Manual process
- ❌ Limited historical data access
- ❌ Requires market hours access

---

### 3. NSE Indices Historical Data

**URL**: https://www.niftyindices.com/reports/historical-data

**What You'll Find**:
- Bank Nifty index historical prices
- Daily OHLC data
- Index constituents data

**How to Download**:

1. Visit: https://www.niftyindices.com/reports/historical-data
2. Select: **Bank Nifty** index
3. Choose date range
4. Download CSV/Excel file

**Storage Location**: Save in `data/raw/spot_prices/`

---

### 4. Zerodha Kite Connect API (For Real-time + Some Historical)

**URL**: https://kite.trade/docs/connect/v3/

**What You'll Find**:
- Real-time option chain data
- Historical data (limited)
- Spot prices
- IV data

**Setup Requirements**:
1. Zerodha trading account
2. API key and access token
3. Python library: `kiteconnect`

**Pros**:
- ✅ Official API
- ✅ Real-time data
- ✅ Good documentation
- ✅ Automated access

**Cons**:
- ❌ Requires Zerodha account
- ❌ API rate limits
- ❌ Historical data may be limited
- ❌ Not free (requires account)

**Implementation**: See `src/data_collection/kite_connect_fetcher.py` (to be implemented)

---

### 5. NSEPY Python Library (Unofficial - Use with Caution)

**GitHub**: https://github.com/swapniljariwala/nsepy

**Installation**:
```bash
pip install nsepy
```

**What It Provides**:
- Python interface to NSE data
- Historical option chain data
- Spot prices

**Pros**:
- ✅ Automated fetching
- ✅ Python-friendly
- ✅ No account required

**Cons**:
- ❌ Unofficial library (may break)
- ❌ Rate limits
- ❌ May not have all historical data
- ❌ Not officially supported

**Implementation**: See `src/data_collection/nsepy_fetcher.py`

---

## Data Collection Strategy

### For Historical Backtesting (Recommended Approach):

1. **Primary Method**: Manual download from NSE Archives
   - Download 4+ quarters of weekly expiry data
   - Use `NSEArchivesParser` to parse files
   - Most reliable and complete

2. **Secondary Method**: NSEPY library (if available)
   - Use for gaps in manual data
   - Validate against NSE Archives data

### For Real-time Trading (Future):

1. **Primary**: Zerodha Kite Connect API (if you have account)
2. **Secondary**: Manual export from NSE website during market hours

---

## Required Data Fields

### Option Chain Data (Minimum Required):
- Strike Price
- Call Open Interest
- Put Open Interest
- Call Best Bid
- Call Best Ask
- Put Best Bid
- Put Best Ask
- Expiry Date

### Spot Prices (Minimum Required):
- Date/Time
- Open
- High
- Low
- Close

### Settlement Prices:
- Expiry Date
- Settlement Price (official NSE settlement)

---

## Data Collection Checklist

For each expiry week, you need:

- [ ] Option chain snapshot at 10:30 AM IST (entry decision time)
- [ ] Option chain snapshot at end of day (for validation)
- [ ] Spot prices (intraday 1-min or 5-min bars for expiry day)
- [ ] Spot prices (daily OHLC for full week)
- [ ] ATM IV data (can be calculated from option prices)
- [ ] Official settlement price

---

## Data Quality Checks

After downloading data, verify:

1. **Completeness**: All strikes present for the expiry
2. **Accuracy**: OI totals match NSE official data
3. **Timestamps**: All data has accurate IST timestamps
4. **Format**: Data matches expected column structure

Use `DataValidator` class to automatically check data quality.

---

## Troubleshooting

### Issue: NSE Archives website not loading
- **Solution**: Try during Indian market hours or use VPN if outside India
- **Alternative**: Use NSEPY library or manual export from NSE website

### Issue: CSV format doesn't match parser expectations
- **Solution**: Check `nse_archives_parser.py` and adjust column mappings
- **Alternative**: Manually adjust CSV column names to match expected format

### Issue: Missing historical data
- **Solution**: NSE Archives may have gaps, combine with other sources
- **Alternative**: Contact NSE support or use paid data providers

### Issue: NSEPY library not working
- **Solution**: Library may be outdated, check GitHub for updates
- **Alternative**: Use manual download method (more reliable)

---

## Next Steps

1. **Download Sample Data**: Get 1-2 weeks of data to test the parser
2. **Validate Parser**: Run `examples/data_collection_example.py`
3. **Download Full Dataset**: Collect 4+ quarters for backtesting
4. **Proceed to Phase 3**: Signal computation once data is ready

---

## Additional Resources

- **NSE Official Website**: https://www.nseindia.com
- **NSE Archives**: https://archives.nseindia.com
- **NSE Indices**: https://www.niftyindices.com
- **Zerodha Kite Connect Docs**: https://kite.trade/docs/connect/v3/
- **NSEPY GitHub**: https://github.com/swapniljariwala/nsepy

---

## Data Privacy and Usage

- NSE data is publicly available for historical analysis
- Real-time data may require account/subscription
- Respect rate limits and terms of service
- Data is for personal trading strategy development only

