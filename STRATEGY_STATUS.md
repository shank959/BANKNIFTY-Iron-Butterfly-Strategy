# MAX PAIN Trading Strategy - Current Status & Strategy Explanation

## Current Phase: **Phase 4 Complete → Phase 5 Next**

### ✅ Completed Phases

**Phase 1-2: Data Collection & Exploration** ✅
- Data parsing from NSE archives
- Data cleaning and validation
- MAX PAIN calculation and visualization
- Data leakage fixes applied

**Phase 3: Signal Generation** ✅
- Entry signal detection system implemented
- OI clustering check (≥30% dominance + round number)
- Price proximity check (within 1-1.5% of MAX PAIN)
- IV condition check (stubbed - needs implementation)
- Signal confidence scoring
- Walk-forward validation ready (no data leakage)

**Phase 4: Position Sizing** ✅
- Position size calculation based on 2% risk per trade
- Premium calculation (straddle + wings)
- Risk metrics (max profit, max loss, break-even, R:R)
- Margin requirements
- Slippage and commission handling

### ⏭️ Next Phase: Phase 5 - Exit Logic

**Not Yet Implemented:**
- Exit manager module (`src/strategy/exit_manager.py`)
- Profit target exit (60% of max gain)
- Time-based exit (15 minutes before expiry)
- Emergency stop loss logic

---

## How The Strategy Works (Current Implementation)

### 1. Entry Signal Generation (`signal_generator.py`)

The strategy identifies high-probability setups where Bank Nifty is likely to pin to a MAX PAIN strike at expiry.

**Entry Criteria (ALL must pass):**

1. **OI Clustering** (`_check_oi_clustering`)
   - Finds strike with highest combined OI (call + put)
   - Verifies this strike has ≥30% more OI than next highest strike
   - Ensures strike is a "round number" (ends in 00 or 50)
   - Rationale: High OI concentration creates dealer hedging pressure

2. **Price Proximity** (`_check_price_proximity`)
   - Checks if spot price is within 1-1.5% of MAX PAIN strike
   - Uses data from entry time (10:30 AM on expiry day)
   - Rationale: Spot must be close to MAX PAIN for pinning to occur

3. **IV Condition** (`_check_iv_condition`)
   - Currently stubbed (returns neutral)
   - Should check if ATM IV is decreasing or stable
   - Rationale: Declining IV means retail flow winding down, dealer hedging dominates

**Signal Output:**
- `signal`: Boolean (True if all criteria pass)
- `confidence`: 0.0-1.0 score based on signal strength
- `max_pain_strike`: Strike with highest OI
- `straddle_strike`: Same as MAX PAIN strike
- `call_wing_strike`: MAX_PAIN + 300 points
- `put_wing_strike`: MAX_PAIN - 300 points
- `reasons`: List of why signal passed/failed

### 2. Position Sizing (`position_sizer.py`)

Once a signal is generated, the position sizer calculates:
- How many lots to trade
- Risk metrics
- Profit/loss scenarios

**Position Structure:**
- **Sell straddle** at MAX PAIN strike (collect premium)
- **Buy OTM wings** at ±300 points (hedge tail risk)
- Net position: Short straddle + Long wings (iron condor-like structure)

**Position Sizing Logic:**

1. **Get Option Prices** (`_get_option_prices`)
   - Retrieves call/put prices at entry time (10:30 AM)
   - Gets prices for straddle strikes and wing strikes
   - Only uses data from expiry day (no future data)

2. **Calculate Premiums** (`_calculate_premiums`)
   - Straddle premium = Call price + Put price (at MAX PAIN)
   - Wing cost = OTM Call price + OTM Put price
   - Net credit = Straddle premium - Wing cost
   - Accounts for slippage (0.1%)

3. **Size Position** (`_calculate_position_size`)
   - Risk per trade: 2% of capital (default)
   - Max loss per lot = Wing distance - Net credit
   - Position size = Risk amount / Max loss per lot
   - Minimum 1 lot

4. **Risk Metrics** (`_calculate_risk_metrics`)
   - **Max Profit**: Net credit (if expires exactly at MAX PAIN)
   - **Max Loss**: Wing distance - Net credit (if price moves beyond wings)
   - **Break-even**: MAX_PAIN ± Net credit per lot
   - **Profit Target**: 60% of max profit
   - **Risk-Reward Ratio**: Max profit / Max loss

**Example Position:**
```
MAX PAIN Strike: 22,000
Spot: 21,950 (within 1.5%)
Position: 1 lot

Sell 22,000 Call @ ₹150
Sell 22,000 Put @ ₹140
Buy 22,300 Call @ ₹30 (wing)
Buy 21,700 Put @ ₹25 (wing)

Net Credit: ₹235/lot
Max Profit: ₹235 (if expires at 22,000)
Max Loss: ₹65/lot (if moves beyond wings)
Break-even: 21,765 - 22,235
```

### 3. Walk-Forward Validation (`walk_forward_validator.py`)

Ensures no data leakage when testing on historical data:

**Key Principles:**
- For each expiry, only use data from dates ≤ expiry
- Entry signals use expiry day data only
- Position sizing uses entry time prices only
- No future data can leak through

**Validation Process:**
1. Iterate through expiries chronologically
2. For each expiry, filter data to `date <= expiry`
3. Generate signal using only available data
4. Size position if signal exists
5. Check for data leakage (verify no future dates used)

---

## Current Limitations & Gaps

### 1. Exit Logic Missing ⚠️
- No exit manager implemented
- Cannot track P&L during trade
- Cannot execute profit target exits
- Cannot execute time-based exits

### 2. IV Calculation Missing ⚠️
- IV condition check is stubbed
- Need to calculate ATM IV from option prices
- Need to track IV trend over lookback period

### 3. Backtesting Incomplete ⚠️
- Walk-forward validator exists but doesn't:
  - Track intraday P&L
  - Execute exits
  - Calculate final trade P&L
  - Generate performance metrics

### 4. Data Limitations ⚠️
- Using daily closing prices (not 10:30 AM snapshots)
- Need intraday option prices for accurate entry
- Premiums would be higher at entry time

---

## Suggested Next Steps

### Immediate Priority: Phase 5 - Exit Manager

**1. Create `src/strategy/exit_manager.py`**

```python
class ExitManager:
    def should_exit(self, position, current_time, expiry_time, 
                    current_pnl, max_profit, max_loss):
        """
        Check if position should be exited.
        
        Exit conditions:
        1. Profit target: current_pnl >= 0.60 * max_profit
        2. Time-based: 15 minutes before expiry
        3. Stop loss: current_pnl <= -1.5 * net_credit (emergency)
        """
```

**2. Implement IV Calculation**
- Add IV calculation to `signal_generator.py`
- Use Black-Scholes or market prices to infer IV
- Track IV trend over 2-day lookback period

**3. Build Full Backtesting Engine**
- Extend `walk_forward_validator.py` or create `backtest_engine.py`
- Track P&L throughout expiry day
- Execute exits based on exit manager rules
- Calculate performance metrics:
  - Win rate
  - Average profit/loss
  - Sharpe ratio
  - Maximum drawdown
  - Profit factor

**4. Data Collection**
- Get intraday option prices (10:30 AM snapshots)
- Collect spot prices throughout expiry day
- Store option prices for P&L calculation

**5. Testing & Validation**
- Test exit logic on historical data
- Validate IV calculation accuracy
- Run full backtest on all expiries
- Analyze performance metrics

---

## File Structure

```
MAX PAIN Trading Strategy/
├── src/
│   ├── strategy/
│   │   ├── signal_generator.py      ✅ Entry signals
│   │   ├── position_sizer.py        ✅ Position sizing
│   │   └── exit_manager.py           ❌ NOT IMPLEMENTED
│   ├── backtesting/
│   │   └── walk_forward_validator.py ✅ Validation framework
│   │   └── backtest_engine.py        ❌ NOT IMPLEMENTED
│   └── utils/
│       └── data_leakage_checker.py   ✅ Leakage detection
├── tests/
│   ├── test_signal_generator.py      ✅ Tests
│   └── test_position_sizer.py       ✅ Tests
├── data/processed/
│   ├── banknifty_option_chain_cleaned.parquet ✅ Clean data
│   ├── signals_generated.csv         ✅ Signal results
│   └── positions_sized.csv           ✅ Position results
└── docs/
    ├── TRADING_RULES.md              ✅ Strategy rules
    ├── WALK_FORWARD_READY.md         ✅ Current status
    └── IMPLEMENTATION_ROADMAP.md     ✅ Roadmap
```

---

## Running The Strategy

**1. Generate Signals:**
```bash
python tests/test_signal_generator.py
```

**2. Size Positions:**
```bash
python tests/test_position_sizer.py
```

**3. Walk-Forward Validation:**
```bash
python run_walk_forward_validation.py
```

---

## Key Metrics (From Testing)

**Signal Generation:**
- Signal rate: ~37.5% of expiries
- Average confidence: ~72%
- Average OI dominance: ~1.79x

**Position Sizing:**
- Average position: 1 lot
- Average net credit: ~₹28/lot
- Average max profit: ~₹28 per trade
- Average max loss: ~₹4,472 per trade
- **Note**: Low R:R due to using closing prices, not entry prices

---

## Summary

**What Works:**
- ✅ Entry signal generation (OI clustering + price proximity)
- ✅ Position sizing and risk management
- ✅ Walk-forward validation framework
- ✅ Data leakage prevention

**What's Missing:**
- ❌ Exit logic (profit target + time-based)
- ❌ IV calculation and trend analysis
- ❌ Full backtesting with P&L tracking
- ❌ Intraday option price data

**Next Step:** Build exit manager to complete the trading loop, then implement full backtesting to validate strategy performance.


