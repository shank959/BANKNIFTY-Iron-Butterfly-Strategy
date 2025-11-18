# Bank Nifty MAX PAIN Trading Strategy

A systematic, rules-based trading strategy for Bank Nifty weekly expiry options that exploits price pinning to the MAX PAIN strike (highest combined Open Interest).

## Strategy Overview

**Core Concept**: Sell premium at the MAX PAIN strike (highest combined Call + Put OI) and hedge with OTM wings, capitalizing on expiry day price pinning behavior.

**Key Entry Criteria**:
- OI Clustering: Dominant strike has ≥30% more combined OI than next strike
- Round Number: Strike ends in 00 or 50 (retail clustering)
- Price Proximity: Spot within 1-1.5% of dominant strike at 10:30 AM IST
- IV Regime: ATM IV flat or declining (retail flow winding down)

**Position Structure**:
- Sell straddle at MAX PAIN strike (K)
- Buy OTM call at K + 300
- Buy OTM put at K - 300

**Exit Rules**:
- Take Profit: 60% of max gain
- Time-based: 15 minutes before expiry (3:15 PM IST)
- Risk Stop: 1.5x net credit

## Quick Start

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Download data** from NSE Archives (see `docs/DATA_SOURCES_GUIDE.md`)

3. **Parse data**:
   ```python
   from src.data_collection import NSEArchivesParser, DataValidator, DataStorage
   
   parser = NSEArchivesParser()
   df = parser.parse_option_chain_file("data/raw/nse_archives/2024/01/file.csv", snapshot_time="10:30")
   
   validator = DataValidator()
   is_valid, errors, warnings = validator.validate_option_chain(df)
   
   storage = DataStorage()
   storage.save_option_chain(df, expiry_date="2024-01-25", snapshot_time="2024-01-25 10:30:00")
   ```

## Current Status

**See `STRATEGY_STATUS.md` for:**
- Current phase and implementation status
- How the strategy works (detailed explanation)
- What's implemented vs. what's missing
- Suggested next steps

## Documentation

- `STRATEGY_STATUS.md` - **Current status, strategy explanation, and next steps**
- `docs/TRADING_RULES.md` - Complete trading rules reference
- `docs/WALK_FORWARD_READY.md` - Walk-forward validation status
- `docs/IMPLEMENTATION_ROADMAP.md` - Implementation roadmap
- `docs/DATA_SOURCES_GUIDE.md` - Where to find and download data
- `docs/SETUP_GUIDE.md` - Setup instructions

## License

Private project for personal trading strategy development.

