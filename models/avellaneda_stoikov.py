"""
Avellaneda-Stoikov Market Making Model

Reference:
Avellaneda, M., & Stoikov, S. (2008). 
"High-frequency trading in a limit order book."
Quantitative Finance, 8(3), 217-224.

Model:
- Optimal bid/ask quotes based on inventory risk
- Reservation price adjusts with inventory
- Spread widens with volatility and risk aversion
"""

import numpy as np
from typing import Tuple


class AvellanedaStoikov:
    """
    Avellaneda-Stoikov optimal market making model
    
    Key equations:
    
    1. Reservation price:
       r(t) = s(t) - q * γ * σ² * (T - t)
       
       where:
       - s(t): mid price
       - q: inventory position
       - γ: risk aversion parameter
       - σ: volatility
       - T - t: time to horizon
    
    2. Optimal spread:
       δ^a + δ^b = γ * σ² * (T - t) + (2/γ) * ln(1 + γ/κ)
       
       where:
       - δ^a, δ^b: half-spreads (ask and bid)
       - κ: order arrival intensity
    
    3. Optimal quotes:
       p^b = r(t) - δ^b
       p^a = r(t) + δ^a
    """
    
    def __init__(
        self,
        risk_aversion: float = 0.1,
        position_limit: int = 1000,
        terminal_time: float = 1.0,
        order_size: int = 100,
        min_spread: float = 0.02,
        spread_multiplier: float = 1.0
    ):
        """
        Initialize Avellaneda-Stoikov model
        
        Args:
            risk_aversion: Risk aversion parameter γ (higher = more conservative)
            position_limit: Maximum inventory position
            terminal_time: Time horizon T (fraction of day)
            order_size: Size of each quote
            min_spread: Minimum spread to maintain
            spread_multiplier: Adjustment factor for spread
        """
        self.gamma = risk_aversion
        self.position_limit = position_limit
        self.T = terminal_time
        self.order_size = order_size
        self.min_spread = min_spread
        self.spread_multiplier = spread_multiplier
        
        # Order arrival intensity (estimated from market)
        self.kappa = 1.0  # Will be updated based on observed fills
    
    def compute_reservation_price(
        self,
        mid_price: float,
        inventory: int,
        volatility: float,
        time_remaining: float
    ) -> float:
        """
        Compute reservation price r(t)
        
        The reservation price is the indifference price at which
        the market maker is neutral to buying or selling.
        
        Args:
            mid_price: Current mid price s(t)
            inventory: Current position q
            volatility: Estimated volatility σ
            time_remaining: Time to terminal (T - t)
            
        Returns:
            Reservation price
        """
        # Inventory risk adjustment
        inventory_adjustment = (
            inventory * self.gamma * (volatility ** 2) * time_remaining
        )
        
        reservation_price = mid_price - inventory_adjustment
        
        return reservation_price
    
    def compute_optimal_spread(
        self,
        volatility: float,
        time_remaining: float
    ) -> float:
        """
        Compute optimal spread δ^a + δ^b
        
        Args:
            volatility: Estimated volatility σ
            time_remaining: Time to terminal (T - t)
            
        Returns:
            Total optimal spread
        """
        # Risk component
        risk_component = self.gamma * (volatility ** 2) * time_remaining
        
        # Order flow component
        # ln(1 + γ/κ) ≈ γ/κ for small γ/κ
        if self.kappa > 0:
            flow_component = (2 / self.gamma) * np.log(1 + self.gamma / self.kappa)
        else:
            flow_component = 0.0
        
        spread = risk_component + flow_component
        
        # Apply multiplier and minimum
        spread = max(spread * self.spread_multiplier, self.min_spread)
        
        return spread
    
    def compute_quotes(
        self,
        mid_price: float,
        inventory: int,
        volatility: float,
        time_remaining: float,
        tick_size: float = 0.01
    ) -> Tuple[float, float]:
        """
        Compute optimal bid and ask quotes
        
        Args:
            mid_price: Current mid price
            inventory: Current position
            volatility: Estimated volatility
            time_remaining: Time to terminal
            tick_size: Minimum price increment
            
        Returns:
            (bid_price, ask_price)
        """
        # Compute reservation price
        reservation_price = self.compute_reservation_price(
            mid_price, inventory, volatility, time_remaining
        )
        
        # Compute optimal spread
        spread = self.compute_optimal_spread(volatility, time_remaining)
        
        # Symmetric spread around reservation price
        half_spread = spread / 2
        
        bid_price = reservation_price - half_spread
        ask_price = reservation_price + half_spread
        
        # Round to tick size
        bid_price = np.floor(bid_price / tick_size) * tick_size
        ask_price = np.ceil(ask_price / tick_size) * tick_size
        
        # Ensure minimum spread
        if ask_price - bid_price < self.min_spread:
            mid = (bid_price + ask_price) / 2
            bid_price = mid - self.min_spread / 2
            ask_price = mid + self.min_spread / 2
            bid_price = np.floor(bid_price / tick_size) * tick_size
            ask_price = np.ceil(ask_price / tick_size) * tick_size
        
        return bid_price, ask_price
    
    def update_arrival_intensity(self, fill_rate: float, dt: float):
        """
        Update order arrival intensity κ based on observed fills
        
        Args:
            fill_rate: Recent fill rate (fills per second)
            dt: Time step
        """
        # Exponential moving average
        alpha = 0.1  # Smoothing factor
        self.kappa = alpha * fill_rate + (1 - alpha) * self.kappa
    
    def should_quote(self, inventory: int) -> bool:
        """
        Determine if market maker should quote
        
        Args:
            inventory: Current position
            
        Returns:
            True if should quote both sides
        """
        # Don't quote if at position limit
        return abs(inventory) < self.position_limit
    
    def get_quote_sizes(self, inventory: int) -> Tuple[int, int]:
        """
        Determine bid and ask quote sizes based on inventory
        
        Args:
            inventory: Current position
            
        Returns:
            (bid_size, ask_size)
        """
        bid_size = self.order_size
        ask_size = self.order_size
        
        # Reduce quote size when approaching limits
        inventory_ratio = abs(inventory) / self.position_limit
        
        if inventory_ratio > 0.8:
            # Near limit: reduce size
            size_multiplier = max(0.5, 1 - inventory_ratio)
            bid_size = int(bid_size * size_multiplier)
            ask_size = int(ask_size * size_multiplier)
        
        # Skew quotes based on inventory
        if inventory > 0:
            # Long inventory: prefer to sell
            ask_size = int(ask_size * 1.5)
            bid_size = int(bid_size * 0.5)
        elif inventory < 0:
            # Short inventory: prefer to buy
            bid_size = int(bid_size * 1.5)
            ask_size = int(ask_size * 0.5)
        
        return max(bid_size, self.order_size // 2), max(ask_size, self.order_size // 2)
