"""
Risk Manager
Implements risk controls and position limits
"""

import numpy as np
from typing import Optional, Dict
from dataclasses import dataclass


@dataclass
class RiskLimits:
    """Risk limit parameters"""
    max_position: int = 1000  # Maximum inventory
    max_loss: float = 10000.0  # Maximum loss
    max_drawdown: float = 5000.0  # Maximum drawdown
    var_limit: float = 2000.0  # Value at Risk limit (95%)
    
    # Intraday limits
    max_position_pct: float = 0.8  # Max % of limit to use
    loss_limit_pct: float = 0.5  # Stop at 50% of max loss


class RiskManager:
    """
    Risk management system
    
    Features:
    - Position limits
    - Loss limits
    - Drawdown monitoring
    - Value at Risk (VaR)
    - Circuit breakers
    """
    
    def __init__(self, limits: RiskLimits):
        """
        Initialize risk manager
        
        Args:
            limits: Risk limit parameters
        """
        self.limits = limits
        
        # State tracking
        self.peak_pnl = 0.0
        self.current_drawdown = 0.0
        
        # Circuit breaker
        self.trading_halted = False
        self.halt_reason = None
        
        # VaR calculation
        self.pnl_history = []
        self.var_window = 100
    
    def check_limits(
        self,
        inventory: int,
        pnl: float,
        volatility: float,
        mid_price: float
    ) -> Dict[str, bool]:
        """
        Check all risk limits
        
        Args:
            inventory: Current position
            pnl: Current PnL
            volatility: Current volatility
            mid_price: Current mid price
            
        Returns:
            Dictionary of limit checks
        """
        checks = {
            'position_ok': self._check_position(inventory),
            'loss_ok': self._check_loss(pnl),
            'drawdown_ok': self._check_drawdown(pnl),
            'var_ok': self._check_var(inventory, volatility, mid_price)
        }
        
        # Update circuit breaker
        if not all(checks.values()):
            self._trigger_halt(checks)
        
        return checks
    
    def _check_position(self, inventory: int) -> bool:
        """Check position limit"""
        max_allowed = int(self.limits.max_position * self.limits.max_position_pct)
        return abs(inventory) <= max_allowed
    
    def _check_loss(self, pnl: float) -> bool:
        """Check loss limit"""
        max_loss = self.limits.max_loss * self.limits.loss_limit_pct
        return pnl > -max_loss
    
    def _check_drawdown(self, pnl: float) -> bool:
        """Check drawdown limit"""
        # Update peak
        if pnl > self.peak_pnl:
            self.peak_pnl = pnl
        
        # Calculate drawdown
        self.current_drawdown = self.peak_pnl - pnl
        
        return self.current_drawdown <= self.limits.max_drawdown
    
    def _check_var(
        self,
        inventory: int,
        volatility: float,
        mid_price: float
    ) -> bool:
        """
        Check Value at Risk limit
        
        VaR estimates potential loss at 95% confidence
        """
        if inventory == 0:
            return True
        
        # Portfolio value volatility
        position_value = abs(inventory) * mid_price
        
        # Daily VaR (95% confidence ≈ 1.65 std devs)
        # Assuming 1 day holding period
        daily_vol = volatility / np.sqrt(252)  # Annualized to daily
        var_95 = 1.65 * daily_vol * position_value
        
        return var_95 <= self.limits.var_limit
    
    def _trigger_halt(self, failed_checks: Dict[str, bool]):
        """Trigger trading halt"""
        self.trading_halted = True
        
        # Identify reason
        for check, passed in failed_checks.items():
            if not passed:
                self.halt_reason = check
                break
    
    def should_reduce_position(
        self,
        inventory: int,
        pnl: float
    ) -> bool:
        """
        Determine if position should be reduced
        
        Args:
            inventory: Current position
            pnl: Current PnL
            
        Returns:
            True if should reduce position
        """
        # Reduce if approaching limits
        position_ratio = abs(inventory) / self.limits.max_position
        
        # Reduce if position > 70% of limit
        if position_ratio > 0.7:
            return True
        
        # Reduce if in drawdown
        if self.current_drawdown > self.limits.max_drawdown * 0.5:
            return True
        
        return False
    
    def get_max_order_size(
        self,
        inventory: int,
        side: str  # 'BID' or 'ASK'
    ) -> int:
        """
        Get maximum allowed order size
        
        Args:
            inventory: Current position
            side: Order side
            
        Returns:
            Maximum order size
        """
        max_pos = int(self.limits.max_position * self.limits.max_position_pct)
        
        if side == 'BID':
            # Buying: check how much we can buy
            available = max_pos - inventory
        else:
            # Selling: check how much we can sell
            available = max_pos + inventory
        
        return max(0, available)
    
    def update_pnl(self, pnl: float):
        """Update PnL history for VaR calculation"""
        self.pnl_history.append(pnl)
        
        # Keep window
        if len(self.pnl_history) > self.var_window:
            self.pnl_history.pop(0)
    
    def get_risk_metrics(self) -> Dict:
        """Get current risk metrics"""
        return {
            'current_drawdown': self.current_drawdown,
            'peak_pnl': self.peak_pnl,
            'trading_halted': self.trading_halted,
            'halt_reason': self.halt_reason
        }
    
    def reset(self):
        """Reset risk manager state"""
        self.peak_pnl = 0.0
        self.current_drawdown = 0.0
        self.trading_halted = False
        self.halt_reason = None
        self.pnl_history = []


class PositionManager:
    """
    Position management utilities
    
    Features:
    - Inventory tracking
    - VWAP calculation
    - Realized/unrealized PnL
    """
    
    def __init__(self):
        self.inventory = 0
        self.vwap = 0.0  # Volume-weighted average price
        self.total_bought = 0
        self.total_sold = 0
        self.realized_pnl = 0.0
    
    def add_fill(
        self,
        side: str,
        price: float,
        quantity: int
    ):
        """
        Add a fill to position
        
        Args:
            side: 'BID' (buy) or 'ASK' (sell)
            price: Fill price
            quantity: Fill quantity
        """
        if side == 'BID':
            # Bought
            old_inventory = self.inventory
            self.inventory += quantity
            self.total_bought += quantity
            
            # Update VWAP
            if self.inventory > 0:
                total_cost = old_inventory * self.vwap + quantity * price
                self.vwap = total_cost / self.inventory
            else:
                # Closed position
                self.realized_pnl += quantity * (self.vwap - price)
                self.vwap = 0.0
        else:
            # Sold
            old_inventory = self.inventory
            self.inventory -= quantity
            self.total_sold += quantity
            
            # Realize PnL if reducing position
            if old_inventory > 0:
                realized_qty = min(quantity, old_inventory)
                self.realized_pnl += realized_qty * (price - self.vwap)
            
            # Update VWAP for short position
            if self.inventory < 0:
                if old_inventory <= 0:
                    # Adding to short
                    total_proceeds = abs(old_inventory) * self.vwap + quantity * price
                    self.vwap = total_proceeds / abs(self.inventory)
                else:
                    # Went from long to short
                    self.vwap = price
    
    def get_unrealized_pnl(self, mid_price: float) -> float:
        """Calculate unrealized PnL"""
        if self.inventory == 0:
            return 0.0
        
        return self.inventory * (mid_price - self.vwap)
    
    def get_total_pnl(self, mid_price: float) -> float:
        """Calculate total PnL (realized + unrealized)"""
        return self.realized_pnl + self.get_unrealized_pnl(mid_price)
