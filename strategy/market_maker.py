"""
Market Making Strategy
Implements Avellaneda-Stoikov strategy with risk controls
"""

from typing import Optional, Tuple
import numpy as np

from models.avellaneda_stoikov import AvellanedaStoikov
from models.order_book import Side
from engine.simulator import SimulationEngine
from utils.config import Config


class MarketMakerStrategy:
    """
    Market making strategy using Avellaneda-Stoikov model
    
    Features:
    - Optimal quote placement
    - Inventory risk management
    - Dynamic spread adjustment
    - Position limits
    """
    
    def __init__(
        self,
        config: Config,
        simulator: SimulationEngine
    ):
        """
        Initialize market maker strategy
        
        Args:
            config: Strategy configuration
            simulator: Simulation engine
        """
        self.config = config
        self.sim = simulator
        
        # Avellaneda-Stoikov model
        self.as_model = AvellanedaStoikov(
            risk_aversion=config.strategy.risk_aversion,
            position_limit=config.strategy.position_limit,
            terminal_time=config.strategy.terminal_time,
            order_size=config.strategy.order_size,
            min_spread=config.strategy.min_spread,
            spread_multiplier=config.strategy.spread_multiplier
        )
        
        # Volatility estimation
        self.vol_window = 100  # Number of observations
        self.price_changes = []
        
        # Fill tracking for arrival intensity
        self.recent_fills = []
        self.fill_window = 10.0  # seconds
    
    def on_step(self):
        """
        Execute strategy logic for current step
        
        Called every simulation step to:
        1. Update quotes
        2. Manage inventory
        3. Track fills
        """
        state = self.sim.get_state()
        
        # Update volatility estimate
        self._update_volatility_estimate()
        
        # Check if we should quote
        if not self.as_model.should_quote(state.inventory):
            # At position limit: cancel quotes
            self._cancel_all_quotes()
            return
        
        # Compute time remaining
        time_remaining = max(
            self.config.strategy.terminal_time - 
            (state.time / self.config.simulation.simulation_time),
            0.01  # Minimum to avoid division by zero
        )
        
        # Get optimal quotes
        bid_price, ask_price = self.as_model.compute_quotes(
            mid_price=state.mid_price,
            inventory=state.inventory,
            volatility=state.volatility,
            time_remaining=time_remaining,
            tick_size=self.config.market.tick_size
        )
        
        # Get quote sizes (adjusted for inventory)
        bid_size, ask_size = self.as_model.get_quote_sizes(state.inventory)
        
        # Update quotes
        self._update_quotes(bid_price, ask_price, bid_size, ask_size)
        
        # Check for fills
        self._check_fills()
    
    def _update_quotes(
        self,
        bid_price: float,
        ask_price: float,
        bid_size: int,
        ask_size: int
    ):
        """Update market maker quotes"""
        state = self.sim.get_state()
        
        # Cancel existing quotes if prices changed significantly
        current_bid = self.sim.lob.get_best_bid()
        current_ask = self.sim.lob.get_best_ask()
        
        # Check if we need to update bid
        should_update_bid = (
            state.bid_order_id is None or
            (current_bid and abs(current_bid - bid_price) > self.config.market.tick_size)
        )
        
        if should_update_bid:
            self.sim.cancel_mm_order(state.bid_order_id)
            self.sim.submit_mm_limit_order(Side.BID, bid_price, bid_size)
        
        # Check if we need to update ask
        should_update_ask = (
            state.ask_order_id is None or
            (current_ask and abs(current_ask - ask_price) > self.config.market.tick_size)
        )
        
        if should_update_ask:
            self.sim.cancel_mm_order(state.ask_order_id)
            self.sim.submit_mm_limit_order(Side.ASK, ask_price, ask_size)
    
    def _cancel_all_quotes(self):
        """Cancel all active quotes"""
        state = self.sim.get_state()
        self.sim.cancel_mm_order(state.bid_order_id)
        self.sim.cancel_mm_order(state.ask_order_id)
    
    def _check_fills(self):
        """Check for fills and process them"""
        state = self.sim.get_state()
        
        # Check if our orders were filled
        if state.bid_order_id and state.bid_order_id not in self.sim.lob.orders:
            # Bid was filled (we bought)
            self._on_fill(Side.BID)
            state.bid_order_id = None
        
        if state.ask_order_id and state.ask_order_id not in self.sim.lob.orders:
            # Ask was filled (we sold)
            self._on_fill(Side.ASK)
            state.ask_order_id = None
    
    def _on_fill(self, side: Side):
        """
        Handle fill event
        
        Args:
            side: Side that was filled
        """
        state = self.sim.get_state()
        
        # Track fill for arrival intensity estimation
        self.recent_fills.append(state.time)
        
        # Clean old fills
        cutoff_time = state.time - self.fill_window
        self.recent_fills = [t for t in self.recent_fills if t > cutoff_time]
        
        # Update arrival intensity in AS model
        fill_rate = len(self.recent_fills) / self.fill_window
        self.as_model.update_arrival_intensity(fill_rate, self.config.simulation.dt)
    
    def _update_volatility_estimate(self):
        """Update rolling volatility estimate"""
        state = self.sim.get_state()
        
        if len(state.price_history) < 2:
            return
        
        # Compute log return
        if len(state.price_history) >= 2:
            log_return = np.log(
                state.price_history[-1] / state.price_history[-2]
            )
            self.price_changes.append(log_return)
        
        # Keep window
        if len(self.price_changes) > self.vol_window:
            self.price_changes.pop(0)
        
        # Update volatility estimate (annualized)
        if len(self.price_changes) >= 20:
            # Standard deviation of returns
            vol = np.std(self.price_changes)
            
            # Annualize (assuming dt is in years)
            # vol_annual = vol / sqrt(dt)
            vol_annual = vol / np.sqrt(self.config.simulation.dt)
            
            # Smooth update
            alpha = 0.1
            state.volatility = alpha * vol_annual + (1 - alpha) * state.volatility
    
    def get_performance_metrics(self) -> dict:
        """Get strategy performance metrics"""
        state = self.sim.get_state()
        
        if len(state.pnl_history) == 0:
            return {}
        
        pnl_array = np.array(state.pnl_history)
        
        # Sharpe ratio (annualized)
        if len(pnl_array) > 1:
            returns = np.diff(pnl_array)
            if np.std(returns) > 0:
                sharpe = np.mean(returns) / np.std(returns)
                # Annualize: sqrt(steps_per_year)
                steps_per_year = (365 * 24 * 3600) / self.config.simulation.dt
                sharpe_annual = sharpe * np.sqrt(steps_per_year)
            else:
                sharpe_annual = 0.0
        else:
            sharpe_annual = 0.0
        
        # Maximum drawdown
        cummax = np.maximum.accumulate(pnl_array)
        drawdown = cummax - pnl_array
        max_drawdown = np.max(drawdown) if len(drawdown) > 0 else 0.0
        
        # Inventory statistics
        inv_array = np.array(state.inventory_history)
        
        return {
            'final_pnl': state.pnl,
            'sharpe_ratio': sharpe_annual,
            'max_drawdown': max_drawdown,
            'num_fills': state.num_fills,
            'total_volume': state.total_volume,
            'avg_inventory': np.mean(np.abs(inv_array)),
            'max_inventory': np.max(np.abs(inv_array)),
            'final_inventory': state.inventory
        }
