# Phase 6: Backtesting Framework - Implementation Plan

## Overview

Build a comprehensive backtesting engine that simulates trading the MAX PAIN strategy on historical data, holding positions till expiry (no exit logic).

## Current Status

✅ **Completed:**
- Phase 1-2: Data Collection & Exploration
- Phase 3: Signal Generation (day-before-expiry)
- Phase 4: Position Sizing
- Walk-forward validation framework

⏭️ **Skipped:**
- Phase 5: Exit Logic (holding till expiry instead)

🎯 **Next:**
- Phase 6: Backtesting Engine

---

## Phase 6: Backtesting Engine

### Goal
Build a backtesting engine that:
1. Generates signals using day-before-expiry data
2. Enters positions at day-before-expiry prices
3. Holds till expiry (no exits)
4. Calculates P&L at expiry using settlement price
5. Tracks performance metrics

### Components to Build

#### 1. Backtest Engine (`src/backtesting/backtest_engine.py`)

**Main Class: `BacktestEngine`**

**Key Methods:**

```python
class BacktestEngine:
    def __init__(self, capital, risk_per_trade, proximity_threshold):
        """Initialize backtest engine"""
    
    def run_backtest(self, df, expiries):
        """
        Run backtest on all expiries.
        
        For each expiry:
        1. Generate signal using day-before-expiry data
        2. Size position if signal exists
        3. Enter position at day-before-expiry prices
        4. Hold till expiry
        5. Calculate P&L at expiry
        6. Track results
        """
    
    def calculate_expiry_pnl(self, position, expiry, settlement_price):
        """
        Calculate P&L at expiry.
        
        Position structure:
        - Short straddle at MAX PAIN strike
        - Long call wing at MAX_PAIN + 300
        - Long put wing at MAX_PAIN - 300
        
        P&L Calculation:
        - Premium collected (straddle) - Premium paid (wings)
        - Minus intrinsic value at expiry:
          * Short call: max(0, settlement - strike) * lots * lot_size
          * Short put: max(0, strike - settlement) * lots * lot_size
          * Long call wing: max(0, settlement - wing_strike) * lots * lot_size
          * Long put wing: max(0, wing_strike - settlement) * lots * lot_size
        """
    
    def calculate_performance_metrics(self, results_df):
        """
        Calculate performance metrics:
        - Total trades
        - Win rate
        - Average profit/loss
        - Total return
        - Sharpe ratio
        - Maximum drawdown
        - Profit factor
        - Risk-reward ratio
        """
```

#### 2. P&L Calculation Logic

**At Expiry:**
- Settlement price = Spot price on expiry day (or settlement price from data)
- For each option leg:
  - Intrinsic value = max(0, settlement - strike) for calls
  - Intrinsic value = max(0, strike - settlement) for puts

**P&L Formula:**
```
Entry:
  Premium collected = (Call straddle price + Put straddle price) * lots * lot_size
  Premium paid = (Call wing price + Put wing price) * lots * lot_size
  Net credit = Premium collected - Premium paid

Exit (at expiry):
  Short call P&L = -max(0, settlement - straddle_strike) * lots * lot_size
  Short put P&L = -max(0, straddle_strike - settlement) * lots * lot_size
  Long call wing P&L = max(0, settlement - call_wing_strike) * lots * lot_size
  Long put wing P&L = max(0, put_wing_strike - settlement) * lots * lot_size

Total P&L = Net credit + Short call P&L + Short put P&L + Long call wing P&L + Long put wing P&L
```

#### 3. Performance Metrics

**Trade-Level Metrics:**
- P&L per trade
- Win/Loss flag
- Return percentage
- Risk-reward ratio

**Portfolio-Level Metrics:**
- Total trades
- Win rate (%)
- Total return (%)
- Average win
- Average loss
- Largest win
- Largest loss
- Profit factor (total wins / total losses)
- Sharpe ratio (annualized)
- Maximum drawdown (%)
- Average holding period (days)

#### 4. Data Requirements

**Input Data:**
- Option chain data with:
  - Day-before-expiry prices (entry)
  - Expiry day settlement prices (exit)
  - Spot prices

**Settlement Price:**
- Use `spot_price` on expiry day as settlement
- Fallback to `call_settle_price` or `put_settle_price` if available

---

## Implementation Steps

### Step 1: Create Backtest Engine Module
- Create `src/backtesting/backtest_engine.py`
- Implement `BacktestEngine` class
- Implement `calculate_expiry_pnl` method
- Implement `run_backtest` method

### Step 2: Implement P&L Calculation
- Calculate intrinsic values for all option legs
- Calculate net P&L at expiry
- Handle edge cases (missing data, etc.)

### Step 3: Implement Performance Metrics
- Calculate trade-level metrics
- Calculate portfolio-level metrics
- Generate summary statistics

### Step 4: Create Backtest Runner Script
- Create `run_backtest.py` script
- Load data
- Run backtest
- Display results
- Save results to CSV

### Step 5: Analysis & Reporting
- Generate performance report
- Create visualizations (equity curve, P&L distribution)
- Analyze win/loss patterns

---

## Expected Deliverables

1. **`src/backtesting/backtest_engine.py`**
   - Main backtest engine class
   - P&L calculation logic
   - Performance metrics calculation

2. **`run_backtest.py`**
   - Script to run backtests
   - Results display
   - CSV export

3. **`data/processed/backtest_results.csv`**
   - Trade-by-trade results
   - Performance metrics

4. **Performance Report**
   - Summary statistics
   - Win rate analysis
   - Risk metrics
   - Recommendations

---

## Key Considerations

### Settlement Price
- For index options, settlement = spot price at expiry
- Need to ensure we have expiry day spot prices
- Handle missing settlement data gracefully

### Position Entry
- Use day-before-expiry prices (already implemented)
- Ensure prices are available for all legs

### Commission & Slippage
- Already accounted for in position sizer
- May need to refine estimates

### Data Quality
- Handle missing expiry day data
- Handle missing option prices
- Validate settlement prices

---

## Success Criteria

- Backtest runs successfully on all expiries
- P&L calculations are accurate
- Performance metrics are meaningful
- Results are reproducible
- Code is well-documented

---

## Next Steps After Phase 6

1. **Phase 7: Optimization**
   - Optimize proximity threshold
   - Optimize wing distance
   - Test parameter sensitivity

2. **Phase 8: Paper Trading** (if backtest results are positive)
   - Real-time signal generation
   - Position tracking
   - Performance monitoring


