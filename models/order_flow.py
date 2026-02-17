"""
Order Flow Models
Simulates realistic order arrivals using Poisson processes
"""

import numpy as np
from typing import Tuple, Optional
from models.order_book import Side, OrderType


class OrderFlowGenerator:
    """
    Generates realistic order flow using Poisson processes
    
    Features:
    - Market order arrivals (Poisson)
    - Limit order arrivals (Poisson)
    - Order cancellations (Poisson)
    - Price-dependent order placement
    """
    
    def __init__(
        self,
        market_order_rate: float = 10.0,  # Orders per second
        limit_order_rate: float = 50.0,  # Orders per second
        cancellation_rate: float = 20.0,  # Cancellations per second
        dt: float = 0.001,  # Time step (seconds)
        lot_size: int = 100,
        tick_size: float = 0.01
    ):
        """
        Initialize order flow generator
        
        Args:
            market_order_rate: Intensity of market order arrivals (λ_m)
            limit_order_rate: Intensity of limit order arrivals (λ_l)
            cancellation_rate: Intensity of cancellations (λ_c)
            dt: Time step
            lot_size: Standard lot size
            tick_size: Minimum price increment
        """
        self.lambda_market = market_order_rate
        self.lambda_limit = limit_order_rate
        self.lambda_cancel = cancellation_rate
        self.dt = dt
        self.lot_size = lot_size
        self.tick_size = tick_size
        
        # Probabilities per time step
        self.p_market = 1 - np.exp(-self.lambda_market * dt)
        self.p_limit = 1 - np.exp(-self.lambda_limit * dt)
        self.p_cancel = 1 - np.exp(-self.lambda_cancel * dt)
    
    def generate_market_order(self) -> Optional[Tuple[Side, int]]:
        """
        Generate market order if arrival occurs
        
        Returns:
            (side, quantity) or None
        """
        if np.random.random() < self.p_market:
            side = Side.BID if np.random.random() < 0.5 else Side.ASK
            
            # Quantity: geometric distribution (most orders are small)
            # P(size = k) ∝ exp(-k/k_0)
            k_0 = 2  # Mean number of lots
            num_lots = 1 + np.random.geometric(1 / (1 + k_0))
            quantity = num_lots * self.lot_size
            
            return side, quantity
        
        return None
    
    def generate_limit_order(
        self,
        mid_price: float,
        spread: float
    ) -> Optional[Tuple[Side, float, int]]:
        """
        Generate limit order if arrival occurs
        
        Args:
            mid_price: Current mid price
            spread: Current spread
            
        Returns:
            (side, price, quantity) or None
        """
        if np.random.random() < self.p_limit:
            side = Side.BID if np.random.random() < 0.5 else Side.ASK
            
            # Price placement: exponentially distributed distance from mid
            # More orders placed close to mid price
            distance_ticks = np.random.exponential(scale=3.0)  # Mean 3 ticks away
            distance = distance_ticks * self.tick_size
            
            if side == Side.BID:
                price = mid_price - spread / 2 - distance
            else:
                price = mid_price + spread / 2 + distance
            
            # Round to tick size
            price = round(price / self.tick_size) * self.tick_size
            
            # Quantity
            num_lots = 1 + np.random.geometric(0.3)  # Slightly larger than market orders
            quantity = num_lots * self.lot_size
            
            return side, price, quantity
        
        return None
    
    def should_cancel(self) -> bool:
        """Check if a cancellation should occur"""
        return np.random.random() < self.p_cancel
    
    def generate_informed_order(
        self,
        mid_price: float,
        signal: float,  # Positive = bullish, negative = bearish
        spread: float
    ) -> Optional[Tuple[OrderType, Side, Optional[float], int]]:
        """
        Generate informed order based on signal
        
        Args:
            mid_price: Current mid price
            signal: Information signal (-1 to 1)
            spread: Current spread
            
        Returns:
            (order_type, side, price, quantity) or None
        """
        # Informed traders more likely to trade when signal is strong
        trade_prob = abs(signal) * self.p_market * 2
        
        if np.random.random() < trade_prob:
            # Strong signal → market order
            # Weak signal → limit order
            if abs(signal) > 0.5:
                order_type = OrderType.MARKET
                side = Side.BID if signal > 0 else Side.ASK
                price = None
            else:
                order_type = OrderType.LIMIT
                side = Side.BID if signal > 0 else Side.ASK
                
                # Place limit order aggressively
                if side == Side.BID:
                    price = mid_price - spread / 4
                else:
                    price = mid_price + spread / 4
                
                price = round(price / self.tick_size) * self.tick_size
            
            # Informed traders trade larger sizes
            num_lots = 1 + np.random.geometric(0.2)
            quantity = num_lots * self.lot_size
            
            return order_type, side, price, quantity
        
        return None


class AdaptiveOrderFlow(OrderFlowGenerator):
    """
    Order flow that adapts to market conditions
    
    Features:
    - Higher activity during volatile periods
    - Reduced activity during wide spreads
    - Clustering of order arrivals
    """
    
    def __init__(
        self,
        base_market_rate: float = 10.0,
        base_limit_rate: float = 50.0,
        **kwargs
    ):
        super().__init__(
            market_order_rate=base_market_rate,
            limit_order_rate=base_limit_rate,
            **kwargs
        )
        self.base_market_rate = base_market_rate
        self.base_limit_rate = base_limit_rate
    
    def update_rates(self, volatility: float, spread: float, base_spread: float):
        """
        Adapt order flow rates based on market conditions
        
        Args:
            volatility: Current volatility
            spread: Current spread
            base_spread: Normal spread level
        """
        # Higher volatility → more market orders
        vol_multiplier = 1 + volatility * 2
        
        # Wider spread → fewer limit orders
        spread_multiplier = base_spread / max(spread, base_spread * 0.5)
        
        self.lambda_market = self.base_market_rate * vol_multiplier
        self.lambda_limit = self.base_limit_rate * spread_multiplier
        
        # Update probabilities
        self.p_market = 1 - np.exp(-self.lambda_market * self.dt)
        self.p_limit = 1 - np.exp(-self.lambda_limit * self.dt)
