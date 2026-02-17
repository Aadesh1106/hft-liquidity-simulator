"""
Main Simulation Engine
Orchestrates all components for market making simulation
"""

import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from models.order_book import LimitOrderBook, Side, Trade
from models.price_dynamics import PriceDynamics
from models.order_flow import OrderFlowGenerator
from engine.matching_engine import MatchingEngine
from engine.latency import LatencyModel, SlippageModel, TransactionCostModel
from utils.config import Config


@dataclass
class SimulationState:
    """Current state of simulation"""
    time: float = 0.0
    mid_price: float = 100.0
    volatility: float = 0.20
    
    # Market maker state
    inventory: int = 0
    cash: float = 0.0
    pnl: float = 0.0
    
    # Active quotes
    bid_order_id: Optional[int] = None
    ask_order_id: Optional[int] = None
    
    # Statistics
    num_fills: int = 0
    num_quotes: int = 0
    total_volume: int = 0
    
    # History
    pnl_history: List[float] = field(default_factory=list)
    inventory_history: List[int] = field(default_factory=list)
    price_history: List[float] = field(default_factory=list)
    time_history: List[float] = field(default_factory=list)


class SimulationEngine:
    """
    Main simulation engine
    
    Orchestrates:
    - Price dynamics
    - Order flow
    - Market making strategy
    - Order book
    - Matching engine
    """
    
    def __init__(self, config: Config):
        """
        Initialize simulation engine
        
        Args:
            config: Simulation configuration
        """
        self.config = config
        
        # Initialize components
        self.lob = LimitOrderBook(
            tick_size=config.market.tick_size,
            num_levels=config.market.num_levels
        )
        
        self.price_dynamics = PriceDynamics(
            initial_price=config.market.initial_mid_price,
            drift=config.market.drift,
            base_volatility=config.market.base_volatility,
            vol_of_vol=config.market.vol_of_vol,
            mean_reversion_speed=config.market.mean_reversion_speed,
            long_term_vol=config.market.long_term_vol,
            dt=config.simulation.dt
        )
        
        self.order_flow = OrderFlowGenerator(
            market_order_rate=config.market.market_order_arrival_rate,
            limit_order_rate=config.market.limit_order_arrival_rate,
            cancellation_rate=config.market.cancellation_rate,
            dt=config.simulation.dt,
            lot_size=config.market.lot_size,
            tick_size=config.market.tick_size
        )
        
        self.matching_engine = MatchingEngine(
            order_book=self.lob,
            latency_model=LatencyModel(
                mean_latency=config.simulation.mean_latency,
                latency_std=config.simulation.latency_std
            ),
            slippage_model=SlippageModel(
                base_slippage_bps=config.simulation.slippage_bps
            ),
            cost_model=TransactionCostModel(
                maker_fee_bps=config.simulation.maker_fee * 10000,
                taker_fee_bps=config.simulation.taker_fee * 10000
            )
        )
        
        # Simulation state
        self.state = SimulationState(
            mid_price=config.market.initial_mid_price,
            volatility=config.market.base_volatility,
            cash=config.simulation.initial_capital
        )
        
        # Initialize order book with some liquidity
        self._initialize_book()
    
    def _initialize_book(self):
        """Initialize order book with background liquidity"""
        mid = self.state.mid_price
        tick = self.config.market.tick_size
        
        # Add background orders at multiple levels
        for i in range(1, self.config.market.num_levels + 1):
            bid_price = mid - i * tick
            ask_price = mid + i * tick
            
            # Decreasing size at further levels
            size = self.config.market.lot_size * (self.config.market.num_levels - i + 1)
            
            self.lob.submit_limit_order(Side.BID, bid_price, size, 0.0)
            self.lob.submit_limit_order(Side.ASK, ask_price, size, 0.0)
    
    def step(self) -> Dict:
        """
        Execute one simulation step
        
        Returns:
            Step statistics
        """
        # Update time
        self.state.time += self.config.simulation.dt
        
        # Update price dynamics
        new_price, new_vol = self.price_dynamics.step()
        self.state.mid_price = new_price
        self.state.volatility = new_vol
        
        # Generate background order flow
        self._process_background_flow()
        
        # Record state
        self.state.price_history.append(self.state.mid_price)
        self.state.time_history.append(self.state.time)
        self.state.inventory_history.append(self.state.inventory)
        self.state.pnl_history.append(self.state.pnl)
        
        # Return step statistics
        return {
            'time': self.state.time,
            'mid_price': self.state.mid_price,
            'volatility': self.state.volatility,
            'inventory': self.state.inventory,
            'pnl': self.state.pnl,
            'spread': self.lob.get_spread(),
            'num_fills': self.state.num_fills
        }
    
    def _process_background_flow(self):
        """Process background market order flow"""
        spread = self.lob.get_spread() or self.config.market.tick_size
        
        # Market orders
        market_order = self.order_flow.generate_market_order()
        if market_order:
            side, quantity = market_order
            _, trades = self.lob.submit_market_order(side, quantity, self.state.time)
            
            # Replenish liquidity at touched levels
            if trades:
                for trade in trades:
                    self._replenish_liquidity(trade.price, side)
        
        # Limit orders
        limit_order = self.order_flow.generate_limit_order(
            self.state.mid_price,
            spread
        )
        if limit_order:
            side, price, quantity = limit_order
            self.lob.submit_limit_order(side, price, quantity, self.state.time)
        
        # Cancellations (remove random orders)
        if self.order_flow.should_cancel() and self.lob.orders:
            order_ids = list(self.lob.orders.keys())
            # Don't cancel market maker's orders
            mm_orders = {self.state.bid_order_id, self.state.ask_order_id}
            cancelable = [oid for oid in order_ids if oid not in mm_orders]
            
            if cancelable:
                cancel_id = np.random.choice(cancelable)
                self.lob.cancel_order(cancel_id)
    
    def _replenish_liquidity(self, price: float, aggressor_side: Side):
        """Replenish liquidity after a trade"""
        # Add new order at the same level
        passive_side = Side.ASK if aggressor_side == Side.BID else Side.BID
        quantity = self.config.market.lot_size * np.random.randint(1, 4)
        
        self.lob.submit_limit_order(
            passive_side,
            price,
            quantity,
            self.state.time
        )
    
    def submit_mm_limit_order(
        self,
        side: Side,
        price: float,
        quantity: int
    ) -> int:
        """
        Submit market maker limit order
        
        Returns:
            order_id
        """
        order_id, _ = self.lob.submit_limit_order(
            side, price, quantity, self.state.time
        )
        
        self.state.num_quotes += 1
        
        # Track order
        if side == Side.BID:
            self.state.bid_order_id = order_id
        else:
            self.state.ask_order_id = order_id
        
        return order_id
    
    def cancel_mm_order(self, order_id: Optional[int]) -> bool:
        """Cancel market maker order"""
        if order_id is None:
            return False
        
        success = self.lob.cancel_order(order_id)
        
        if success:
            if order_id == self.state.bid_order_id:
                self.state.bid_order_id = None
            elif order_id == self.state.ask_order_id:
                self.state.ask_order_id = None
        
        return success
    
    def process_fill(self, trade: Trade, is_maker: bool = True):
        """
        Process a fill for the market maker
        
        Args:
            trade: Executed trade
            is_maker: True if market maker was passive
        """
        # Update inventory
        if trade.aggressor_side == Side.BID:
            # Someone bought from us (we sold)
            self.state.inventory -= trade.quantity
            self.state.cash += trade.price * trade.quantity
        else:
            # Someone sold to us (we bought)
            self.state.inventory += trade.quantity
            self.state.cash -= trade.price * trade.quantity
        
        # Transaction costs
        cost = self.matching_engine.get_fill_cost(trade, is_maker)
        self.state.cash -= cost
        
        # Update statistics
        self.state.num_fills += 1
        self.state.total_volume += trade.quantity
        
        # Update PnL (mark-to-market)
        self._update_pnl()
    
    def _update_pnl(self):
        """Update mark-to-market PnL"""
        # PnL = cash + inventory * mid_price
        inventory_value = self.state.inventory * self.state.mid_price
        total_value = self.state.cash + inventory_value
        
        # PnL relative to initial capital
        self.state.pnl = total_value - self.config.simulation.initial_capital
    
    def get_state(self) -> SimulationState:
        """Get current simulation state"""
        return self.state
    
    def reset(self):
        """Reset simulation to initial state"""
        self.state = SimulationState(
            mid_price=self.config.market.initial_mid_price,
            volatility=self.config.market.base_volatility,
            cash=self.config.simulation.initial_capital
        )
        
        self.lob = LimitOrderBook(
            tick_size=self.config.market.tick_size,
            num_levels=self.config.market.num_levels
        )
        
        self.price_dynamics.reset(
            self.config.market.initial_mid_price,
            self.config.market.base_volatility
        )
        
        self._initialize_book()
