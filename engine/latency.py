"""
Latency and Slippage Modeling
Simulates realistic market microstructure effects
"""

import numpy as np
from typing import Optional


class LatencyModel:
    """
    Models order execution latency
    
    Components:
    - Network latency (variable)
    - Processing latency (fixed + variable)
    - Queue delays
    """
    
    def __init__(
        self,
        mean_latency: float = 0.0001,  # 100 microseconds
        latency_std: float = 0.00005,  # 50 microseconds std
        min_latency: float = 0.00001  # 10 microseconds minimum
    ):
        """
        Initialize latency model
        
        Args:
            mean_latency: Mean latency (seconds)
            latency_std: Standard deviation of latency
            min_latency: Minimum possible latency
        """
        self.mean = mean_latency
        self.std = latency_std
        self.min = min_latency
    
    def get_latency(self) -> float:
        """
        Sample latency from distribution
        
        Returns:
            Latency in seconds
        """
        # Log-normal distribution (latency is always positive)
        mu = np.log(self.mean ** 2 / np.sqrt(self.mean ** 2 + self.std ** 2))
        sigma = np.sqrt(np.log(1 + self.std ** 2 / self.mean ** 2))
        
        latency = np.random.lognormal(mu, sigma)
        
        return max(latency, self.min)
    
    def get_round_trip_latency(self) -> float:
        """Get round-trip latency (send + receive)"""
        return self.get_latency() + self.get_latency()


class SlippageModel:
    """
    Models price slippage for market orders
    
    Slippage increases with:
    - Order size
    - Volatility
    - Spread width
    """
    
    def __init__(
        self,
        base_slippage_bps: float = 0.5,  # Base slippage (0.5 bp)
        size_impact_factor: float = 0.1,  # Impact per lot
        volatility_factor: float = 1.0  # Vol multiplier
    ):
        """
        Initialize slippage model
        
        Args:
            base_slippage_bps: Base slippage in basis points
            size_impact_factor: Additional slippage per lot
            volatility_factor: Volatility multiplier
        """
        self.base_bps = base_slippage_bps
        self.size_factor = size_impact_factor
        self.vol_factor = volatility_factor
    
    def compute_slippage(
        self,
        price: float,
        quantity: int,
        volatility: float,
        spread: float,
        lot_size: int = 100
    ) -> float:
        """
        Compute slippage for a market order
        
        Args:
            price: Reference price
            quantity: Order quantity
            volatility: Current volatility
            spread: Current spread
            lot_size: Standard lot size
            
        Returns:
            Slippage amount (absolute)
        """
        # Base slippage
        base = price * (self.base_bps / 10000)
        
        # Size impact (square root to model market depth)
        num_lots = quantity / lot_size
        size_impact = price * (self.size_factor / 10000) * np.sqrt(num_lots)
        
        # Volatility impact
        vol_impact = price * volatility * self.vol_factor * 0.01
        
        # Spread impact (crossing the spread costs)
        spread_impact = spread / 2
        
        total_slippage = base + size_impact + vol_impact + spread_impact
        
        return total_slippage
    
    def apply_slippage(
        self,
        execution_price: float,
        is_buy: bool,
        slippage: float
    ) -> float:
        """
        Apply slippage to execution price
        
        Args:
            execution_price: Original execution price
            is_buy: True if buy order
            slippage: Slippage amount
            
        Returns:
            Adjusted execution price
        """
        if is_buy:
            # Buy: pay more
            return execution_price + slippage
        else:
            # Sell: receive less
            return execution_price - slippage


class TransactionCostModel:
    """
    Models transaction costs
    
    Components:
    - Exchange fees (maker/taker)
    - Clearing fees
    - Regulatory fees
    """
    
    def __init__(
        self,
        maker_fee_bps: float = -0.1,  # Maker rebate (-1 bp)
        taker_fee_bps: float = 0.2,  # Taker fee (2 bp)
        clearing_fee_bps: float = 0.05,  # Clearing fee
        regulatory_fee_bps: float = 0.02  # Regulatory fee
    ):
        """
        Initialize transaction cost model
        
        Args:
            maker_fee_bps: Maker fee in basis points (negative = rebate)
            taker_fee_bps: Taker fee in basis points
            clearing_fee_bps: Clearing fee
            regulatory_fee_bps: Regulatory fee
        """
        self.maker_fee = maker_fee_bps / 10000
        self.taker_fee = taker_fee_bps / 10000
        self.clearing_fee = clearing_fee_bps / 10000
        self.regulatory_fee = regulatory_fee_bps / 10000
    
    def compute_cost(
        self,
        notional: float,
        is_maker: bool
    ) -> float:
        """
        Compute transaction cost
        
        Args:
            notional: Trade notional value
            is_maker: True if maker (passive), False if taker (aggressive)
            
        Returns:
            Total transaction cost
        """
        # Exchange fee
        if is_maker:
            exchange_fee = notional * self.maker_fee
        else:
            exchange_fee = notional * self.taker_fee
        
        # Other fees (always positive)
        other_fees = notional * (self.clearing_fee + self.regulatory_fee)
        
        total_cost = exchange_fee + other_fees
        
        return total_cost
