# MAX PAIN Trading Strategy - Trading Rules

## Security of Interest
**Bank Nifty weekly expiry options**
- Frequency: Every expiry (typically Thursday)

---

## Entry Criteria

### 1. Max OI Strike (with Dominance Threshold)
- Max OI = Strike with **maximum combined OI** (call + put)
- **Requires ≥20% dominance**: Max OI must be at least 20% higher than next highest OI strike
- Uses data from **day before expiry** (daily data only)
- **Note**: After analysis, Max OI performs much better than MAX PAIN (financial loss method) for predicting settlement

### 2. Price Proximity
- Spot Index should be **within 1-1.5%** of the Max OI strike
- Uses spot price from day before expiry

### 3. Implied Volatility Condition
- IV for ATM options **decreasing or stable**
- We want this because it means retail flow is winding down, meaning dealer hedging is more likely to guide price into the OI cluster as expiry grows closer

---

## The Play

Since we are expecting the expiry price to pin to the Max OI strike (when it has ≥20% dominance), we can sell a straddle around this point, pick up the premiums, and hedge our tail risk by buying cheaper OTM wings.

**Concretely**:
- **Sell a straddle** (call and put) at strike price **K = Max OI strike** (e.g., K = 22,000)
- **Buy OTM call** at **Max_OI + 300** and **OTM put** at **Max_OI - 300** (e.g., 22,300 call and 21,700 put)

---

## Exit Conditions

Exit when **either** condition is met (whichever comes first):

1. **60% of max gain earned**
2. **15 minutes before expiry**

**Rationale**: We do not want to be holding our straddle till expiry because:
- Vol spikes in the last few minutes of the contract's life
- Gamma peaks out
- Theta premiums would have mostly been collected already
- **Get out while the getting's good**

---

## Risk Management

- Maximum risk per trade: **2% of capital**
- Position sizing based on:
  - Account capital
  - Risk per trade
  - Maximum loss tolerance (wing strikes)
  - Margin requirements

---

## Example Trade

**Entry**:
- Max OI strike: 22,000
- Spot price: 21,950 (within 1.5% of Max OI)
- OI dominance: 25% higher than next strike (meets ≥20% threshold)
- IV trend: Decreasing

**Position**:
- Sell 22,000 Call @ ₹150
- Sell 22,000 Put @ ₹140
- Buy 22,300 Call @ ₹30 (wing)
- Buy 21,700 Put @ ₹25 (wing)
- Net credit: ₹235 per lot

**Exit**:
- When P&L reaches 60% of max profit, OR
- At 3:15 PM (15 min before 3:30 PM expiry)

---

## Key Considerations

1. **Entry Timing**: Uses day-before-expiry data (daily data only)
2. **OI Dominance**: Max OI strike must be ≥20% higher than next highest OI strike
3. **Price Proximity**: Spot must be within 1-1.5% of Max OI strike
4. **Round Numbers**: Optional - Max OI strike ending in 00 or 50 may be preferred
5. **IV Trend**: Optional - ATM IV decreasing or stable preferred
6. **Exit**: Hold till expiry (no intraday exit logic with daily data)

