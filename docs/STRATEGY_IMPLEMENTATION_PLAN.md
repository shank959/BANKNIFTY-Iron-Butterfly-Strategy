# MAX PAIN Trading Strategy - Comprehensive Implementation Plan

## Overview
This document outlines the complete implementation plan for the Bank Nifty weekly expiry MAX PAIN straddle trading strategy based on your trading rules.

---

## Phase 3: Signal Generation & Entry Logic

### 3.1 Entry Signal Detection Module

**File**: `src/strategy/signal_generator.py`

**Components**:

1. **OI Clustering Analyzer**
   - Calculate combined OI for all strikes
   - Identify MAX PAIN strike (highest combined OI)
   - Check if MAX PAIN OI is ≥30% higher than next highest strike
   - Verify MAX PAIN strike is a round number (ends in 00 or 50)

2. **Price Proximity Checker**
   - Get spot price at entry time (10:30 AM IST on expiry day)
   - Calculate distance: `abs(spot - max_pain_strike) / max_pain_strike`
   - Signal valid if distance ≤ 1.5%

3. **IV Condition Analyzer**
   - Get ATM call and put IV from option chain
   - Compare current IV to IV from previous 1-2 days
   - Signal valid if IV is decreasing or stable (not increasing)

4. **Signal Aggregator**
   - Combine all conditions
   - Generate entry signal with confidence score
   - Return strike prices for straddle and wings

**Output Structure**:
```python
{
    'signal': True/False,
    'confidence': 0.0-1.0,
    'max_pain_strike': float,
    'spot_price': float,
    'proximity_pct': float,
    'oi_dominance_ratio': float,
    'is_round_number': bool,
    'iv_trend': 'decreasing'/'stable'/'increasing',
    'entry_time': datetime,
    'expiry': datetime,
    'straddle_strike': float,
    'call_wing_strike': float,  # max_pain + 300
    'put_wing_strike': float,   # max_pain - 300
    'reasons': list[str]  # Why signal passed/failed
}
```

### 3.2 Data Requirements for Entry

**Required Data Points** (at 10:30 AM on expiry day):
- Option chain snapshot (all strikes)
- Spot price
- ATM option prices (for IV calculation)
- Historical IV data (last 2 days)

---

## Phase 4: Position Management & Risk Controls

### 4.1 Position Sizing Module

**File**: `src/strategy/position_sizer.py`

**Components**:

1. **Capital Allocation**
   - Define risk per trade (e.g., 2% of capital)
   - Calculate position size based on:
     - Account capital
     - Risk per trade
     - Maximum loss tolerance (wing strikes)
     - Margin requirements

2. **Straddle Premium Calculation**
   - Get bid prices for ATM call and put at MAX PAIN strike
   - Calculate total premium collected
   - Account for slippage and commissions

3. **Wing Cost Calculation**
   - Get ask prices for OTM call (MAX_PAIN + 300)
   - Get ask prices for OTM put (MAX_PAIN - 300)
   - Calculate total cost of wings
   - Net credit = Straddle premium - Wing cost

4. **Risk Metrics**
   - Maximum loss (if both wings hit)
   - Break-even points
   - Profit zones
   - Risk-reward ratio

**Output Structure**:
```python
{
    'position_size': int,  # Number of lots
    'straddle_strike': float,
    'call_wing_strike': float,
    'put_wing_strike': float,
    'premium_collected': float,
    'wing_cost': float,
    'net_credit': float,
    'max_loss': float,
    'break_even_up': float,
    'break_even_down': float,
    'risk_reward_ratio': float,
    'margin_required': float
}
```

---

## Phase 5: Exit Logic & Profit Taking

### 5.1 Exit Signal Generator

**File**: `src/strategy/exit_manager.py`

**Exit Conditions**:
1. **Profit Target**: Exit if `current_pnl >= 0.60 * max_profit`
2. **Time-Based**: Exit 15 minutes before expiry (3:15 PM IST for 3:30 PM expiry)
3. **Emergency**: Stop loss if loss exceeds threshold

**Exit Logic**:
```python
def should_exit(position, current_time, expiry_time, current_pnl, max_profit):
    # Time-based exit
    time_to_expiry = expiry_time - current_time
    if time_to_expiry <= timedelta(minutes=15):
        return True, 'time_based'
    
    # Profit target exit
    if current_pnl >= 0.60 * max_profit:
        return True, 'profit_target'
    
    # Emergency exits
    if current_pnl < -max_loss_threshold:
        return True, 'stop_loss'
    
    return False, None
```

---

## Phase 6: Backtesting Framework

### 6.1 Backtest Engine

**File**: `src/backtesting/backtest_engine.py`

**Components**:

1. **Historical Data Loader**
   - Load option chain snapshots at entry time (10:30 AM)
   - Load spot prices throughout the day
   - Load option prices for P&L calculation

2. **Simulation Engine**
   - Iterate through historical expiries
   - Generate entry signals
   - Simulate position entry
   - Track position P&L throughout the day
   - Execute exits based on rules
   - Calculate final P&L

3. **Performance Metrics**
   - Total trades
   - Win rate
   - Average profit/loss
   - Maximum drawdown
   - Sharpe ratio
   - Profit factor

---

## Phase 7: Performance Analysis & Optimization

### 7.1 Performance Analyzer

**File**: `src/analysis/performance_analyzer.py`

**Metrics to Calculate**:
- Total return
- Win rate
- Average win/loss
- Maximum drawdown
- Sharpe ratio
- Sortino ratio
- Profit factor
- Average holding period

### 7.2 Strategy Optimization

**File**: `src/optimization/strategy_optimizer.py`

**Parameters to Optimize**:
- OI dominance threshold (currently 30%)
- Price proximity threshold (currently 1-1.5%)
- Wing distance (currently ±300)
- Profit target (currently 60%)
- Exit time buffer (currently 15 minutes)

---

## Implementation Priority

### Phase 1 (Immediate): Signal Generation
1. Build `signal_generator.py` with all entry criteria
2. Test on historical data
3. Validate signal quality

### Phase 2 (Next): Position Management
1. Build position sizing logic
2. Calculate risk metrics
3. Test position sizing

### Phase 3: Exit Logic
1. Build exit manager
2. Test exit conditions
3. Validate profit taking logic

### Phase 4: Backtesting
1. Build backtest engine
2. Collect required historical data
3. Run initial backtests
4. Analyze results

### Phase 5: Optimization
1. Optimize parameters
2. Validate optimizations
3. Finalize strategy parameters

---

## File Structure

```
src/
├── strategy/
│   ├── __init__.py
│   ├── signal_generator.py      # Entry signal detection
│   ├── position_sizer.py        # Position sizing & risk
│   ├── order_executor.py        # Order execution logic
│   └── exit_manager.py          # Exit logic
├── backtesting/
│   ├── __init__.py
│   ├── backtest_engine.py       # Main backtest engine
│   └── data_loader.py           # Historical data loading
├── analysis/
│   ├── __init__.py
│   ├── performance_analyzer.py  # Performance metrics
│   ├── trade_analyzer.py        # Trade analysis
│   └── strategy_optimizer.py    # Parameter optimization
└── utils/
    ├── __init__.py
    ├── iv_calculator.py         # IV calculation
    └── option_pricer.py         # Option pricing utilities
```

---

## Success Metrics

- **Win Rate**: Target >60%
- **Risk-Reward**: Target >1:2
- **Sharpe Ratio**: Target >1.5
- **Maximum Drawdown**: Keep <10%
- **Consistency**: Profitable across different market conditions

