"""
MAX PAIN Trading Strategy - Position Sizer

This module calculates position size and risk metrics for MAX PAIN straddle trades.
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional
from datetime import datetime


class PositionSizer:
    """
    Calculates position size and risk metrics for MAX PAIN straddle trades.
    """
    
    def __init__(
        self,
        capital: float = 100000,  # Account capital
        risk_per_trade: float = 0.02,  # 2% risk per trade
        lot_size: int = 15,  # Bank Nifty lot size
        commission_per_lot: float = 20,  # Commission per lot
        slippage_pct: float = 0.001  # 0.1% slippage
    ):
        """
        Initialize position sizer.
        
        Args:
            capital: Total account capital
            risk_per_trade: Risk percentage per trade (default 2%)
            lot_size: Lot size for Bank Nifty (default 15)
            commission_per_lot: Commission per lot in rupees
            slippage_pct: Slippage percentage (default 0.1%)
        """
        self.capital = capital
        self.risk_per_trade = risk_per_trade
        self.lot_size = lot_size
        self.commission_per_lot = commission_per_lot
        self.slippage_pct = slippage_pct
    
    def size_position(
        self,
        signal: Dict,
        df: pd.DataFrame,
        expiry: datetime
    ) -> Dict:
        """
        Calculate position size and risk metrics for a signal.
        
        Args:
            signal: Signal dictionary from signal generator
            df: Option chain dataframe
            expiry: Expiry date
        
        Returns:
            Dictionary with position details and risk metrics
        """
        if not signal.get('signal', False):
            return self._create_no_position_result(signal, reason="No signal")
        
        # Get option prices
        prices = self._get_option_prices(df, signal, expiry)
        
        if prices is None:
            return self._create_no_position_result(signal, reason="Option prices not available")
        
        # Calculate premiums
        premium_calc = self._calculate_premiums(prices, signal)
        
        # Calculate position size
        position_size = self._calculate_position_size(premium_calc, signal)
        
        # Calculate risk metrics
        risk_metrics = self._calculate_risk_metrics(
            premium_calc, position_size, signal
        )
        
        # Combine results
        position = {
            **signal,
            **premium_calc,
            **position_size,
            **risk_metrics,
            'expiry': expiry
        }
        
        return position
    
    def _get_option_prices(
        self,
        df: pd.DataFrame,
        signal: Dict,
        expiry: datetime
    ) -> Optional[Dict]:
        """
        Get option prices for straddle and wings from day before expiry.
        
        CRITICAL: Only uses data BEFORE expiry - NO FUTURE DATA.
        This ensures no look-ahead bias for walk-forward validation.
        
        Returns:
            Dictionary with option prices or None if not available
        """
        # Filter for expiry
        expiry_data = df[df['expiry'] == expiry].copy()
        
        if len(expiry_data) == 0:
            return None
        
        # CRITICAL: Only use data BEFORE expiry (never future or expiry day)
        # Filter to only include dates strictly before expiry
        expiry_data = expiry_data[expiry_data['date'] < expiry].copy()
        
        if len(expiry_data) == 0:
            return None
        
        # Get latest available date before expiry (day before expiry)
        available_dates = expiry_data['date'].unique()
        if len(available_dates) == 0:
            return None
        
        latest_date = pd.Timestamp(available_dates.max())
        day_before_data = expiry_data[expiry_data['date'] == latest_date].copy()
        
        latest_data = day_before_data
        
        prices = {}
        
        # Get straddle prices (MAX PAIN strike)
        straddle_strike = signal['straddle_strike']
        straddle_data = latest_data[latest_data['strike'] == straddle_strike]
        
        if len(straddle_data) == 0:
            return None
        
        # Use call_price and put_price (or LTP if available)
        prices['call_straddle_price'] = straddle_data['call_price'].iloc[0] if 'call_price' in straddle_data.columns else None
        prices['put_straddle_price'] = straddle_data['put_price'].iloc[0] if 'put_price' in straddle_data.columns else None
        
        # Get call wing price (MAX_PAIN + 300)
        call_wing_strike = signal['call_wing_strike']
        call_wing_data = latest_data[latest_data['strike'] == call_wing_strike]
        
        if len(call_wing_data) > 0:
            prices['call_wing_price'] = call_wing_data['call_price'].iloc[0] if 'call_price' in call_wing_data.columns else None
        else:
            prices['call_wing_price'] = None
        
        # Get put wing price (MAX_PAIN - 300)
        put_wing_strike = signal['put_wing_strike']
        put_wing_data = latest_data[latest_data['strike'] == put_wing_strike]
        
        if len(put_wing_data) > 0:
            prices['put_wing_price'] = put_wing_data['put_price'].iloc[0] if 'put_price' in put_wing_data.columns else None
        else:
            prices['put_wing_price'] = None
        
        # Check if all prices available
        if any(v is None or pd.isna(v) for v in prices.values()):
            return None
        
        return prices
    
    def _calculate_premiums(
        self,
        prices: Dict,
        signal: Dict
    ) -> Dict:
        """
        Calculate premiums collected and paid.
        """
        # Premiums collected (selling straddle)
        call_premium = prices['call_straddle_price']
        put_premium = prices['put_straddle_price']
        straddle_premium = call_premium + put_premium
        
        # Premiums paid (buying wings)
        call_wing_cost = prices['call_wing_price']
        put_wing_cost = prices['put_wing_price']
        wing_cost = call_wing_cost + put_wing_cost
        
        # Net credit per lot
        net_credit_per_lot = straddle_premium - wing_cost
        
        # Account for slippage
        slippage_cost = net_credit_per_lot * self.slippage_pct
        net_credit_after_slippage = net_credit_per_lot - slippage_cost
        
        return {
            'call_straddle_premium': call_premium,
            'put_straddle_premium': put_premium,
            'straddle_premium_per_lot': straddle_premium,
            'call_wing_cost': call_wing_cost,
            'put_wing_cost': put_wing_cost,
            'wing_cost_per_lot': wing_cost,
            'net_credit_per_lot': net_credit_per_lot,
            'net_credit_after_slippage': net_credit_after_slippage,
            'slippage_cost_per_lot': slippage_cost
        }
    
    def _calculate_position_size(
        self,
        premium_calc: Dict,
        signal: Dict
    ) -> Dict:
        """
        Calculate position size based on risk.
        
        Risk = Maximum loss if both wings are hit
        Max loss = (Call wing strike - Straddle strike) + (Straddle strike - Put wing strike)
                 = Wing distance * 2
        """
        # Maximum loss per lot occurs when price moves beyond wing strikes
        # Max loss = wing_distance - net_credit_per_lot (in points)
        # We need net credit first, so calculate approximate
        wing_distance = signal['call_wing_strike'] - signal['straddle_strike']
        
        # Estimate net credit (will be refined after premium calculation)
        # For now, use wing distance as worst case
        # Actual max loss = wing_distance - net_credit_per_lot_points
        # But we need net_credit first, so we'll calculate this in risk_metrics
        max_loss_per_lot_points_estimate = wing_distance  # Worst case before credit
        
        # Convert to rupees (multiply by lot size)
        max_loss_per_lot_rupees_estimate = max_loss_per_lot_points_estimate * self.lot_size
        
        # Risk per trade in rupees
        risk_amount = self.capital * self.risk_per_trade
        
        # Calculate number of lots based on estimated max loss
        if max_loss_per_lot_rupees_estimate > 0:
            lots = int(risk_amount / max_loss_per_lot_rupees_estimate)
            lots = max(1, lots)  # Minimum 1 lot
        else:
            lots = 1
        
        # Calculate actual risk (will be refined in risk_metrics after net credit)
        actual_risk_estimate = lots * max_loss_per_lot_rupees_estimate
        actual_risk_pct = (actual_risk_estimate / self.capital) * 100
        
        # Calculate margin (approximate - would need broker API for exact)
        # Rough estimate: 20% of notional value
        notional_value = signal['straddle_strike'] * self.lot_size * lots
        margin_required = notional_value * 0.20
        
        return {
            'position_size_lots': lots,
            'wing_distance': wing_distance,
            'max_loss_per_lot_points_estimate': max_loss_per_lot_points_estimate,
            'max_loss_per_lot_rupees_estimate': max_loss_per_lot_rupees_estimate,
            'risk_percentage_estimate': actual_risk_pct,
            'margin_required': margin_required,
            'notional_value': notional_value
        }
    
    def _calculate_risk_metrics(
        self,
        premium_calc: Dict,
        position_size: Dict,
        signal: Dict
    ) -> Dict:
        """
        Calculate risk metrics: break-even, profit zones, risk-reward.
        """
        lots = position_size['position_size_lots']
        net_credit = premium_calc['net_credit_after_slippage'] * lots
        
        # Break-even points
        # Upper break-even: Straddle strike + net credit per lot
        # Lower break-even: Straddle strike - net credit per lot
        straddle_strike = signal['straddle_strike']
        net_credit_per_lot_points = premium_calc['net_credit_per_lot'] / self.lot_size
        
        break_even_up = straddle_strike + net_credit_per_lot_points
        break_even_down = straddle_strike - net_credit_per_lot_points
        
        # Maximum profit (if expires at MAX PAIN)
        max_profit_points = net_credit_per_lot_points
        max_profit_rupees = net_credit
        
        # Maximum loss = wing_distance - net_credit_per_lot (in points)
        # This is the loss if price moves beyond wing strikes
        wing_distance = position_size['wing_distance']
        max_loss_per_lot_points = wing_distance - net_credit_per_lot_points
        max_loss_per_lot_points = max(0, max_loss_per_lot_points)  # Can't be negative
        
        # Convert to rupees
        lots = position_size['position_size_lots']
        max_loss_per_lot_rupees = max_loss_per_lot_points * self.lot_size
        max_loss_total_rupees = max_loss_per_lot_rupees * lots
        
        # Actual risk percentage
        actual_risk_pct = (max_loss_total_rupees / self.capital) * 100
        
        # Risk-reward ratio
        if max_loss_total_rupees > 0:
            risk_reward_ratio = max_profit_rupees / max_loss_total_rupees
        else:
            risk_reward_ratio = np.inf
        
        # Profit target (60% of max profit)
        profit_target_points = max_profit_points * 0.60
        profit_target_rupees = max_profit_rupees * 0.60
        
        return {
            'break_even_up': break_even_up,
            'break_even_down': break_even_down,
            'max_profit_points': max_profit_points,
            'max_profit_rupees': max_profit_rupees,
            'max_loss_per_lot_points': max_loss_per_lot_points,
            'max_loss_per_lot_rupees': max_loss_per_lot_rupees,
            'max_loss_total_points': max_loss_per_lot_points * lots,
            'max_loss_total_rupees': max_loss_total_rupees,
            'risk_percentage': actual_risk_pct,
            'risk_reward_ratio': risk_reward_ratio,
            'profit_target_points': profit_target_points,
            'profit_target_rupees': profit_target_rupees,
            'profit_target_pct': 0.60
        }
    
    def _create_no_position_result(
        self,
        signal: Dict,
        reason: str
    ) -> Dict:
        """
        Create result dictionary for no position case.
        """
        return {
            **signal,
            'position_size_lots': 0,
            'reason': reason
        }

