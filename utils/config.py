"""
Configuration module for HF Market Making Simulator
Centralizes all simulation parameters and constants
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class MarketConfig:
    """Market microstructure parameters"""
    tick_size: float = 0.01  # Minimum price increment
    lot_size: int = 100  # Minimum order size
    num_levels: int = 5  # Number of price levels in LOB
    initial_mid_price: float = 100.0  # Starting mid price
    
    # Price dynamics (GBM)
    drift: float = 0.0  # Annualized drift (typically 0 for intraday)
    base_volatility: float = 0.20  # Annualized volatility (20%)
    
    # Stochastic volatility (Heston-like)
    vol_of_vol: float = 0.3  # Volatility of volatility
    mean_reversion_speed: float = 2.0  # Speed of vol mean reversion
    long_term_vol: float = 0.20  # Long-term volatility level
    
    # Order flow (Poisson arrivals)
    market_order_arrival_rate: float = 10.0  # Orders per second
    limit_order_arrival_rate: float = 50.0  # Orders per second
    cancellation_rate: float = 20.0  # Cancellations per second


@dataclass
class StrategyConfig:
    """Avellaneda-Stoikov market making parameters"""
    risk_aversion: float = 0.1  # Gamma (inventory risk aversion)
    position_limit: int = 1000  # Maximum inventory (lots)
    order_size: int = 100  # Quote size per level
    num_quote_levels: int = 1  # Number of levels to quote
    
    # Spread adjustment
    min_spread: float = 0.02  # Minimum spread (2 ticks)
    spread_multiplier: float = 1.0  # Spread adjustment factor
    
    # Time decay
    terminal_time: float = 1.0  # Time horizon (fraction of day)


@dataclass
class SimulationConfig:
    """Simulation engine parameters"""
    dt: float = 0.001  # Time step (seconds) - 1ms
    simulation_time: float = 60.0  # Total simulation time (seconds)
    
    # Latency modeling
    mean_latency: float = 0.0001  # 100 microseconds
    latency_std: float = 0.00005  # 50 microseconds std
    
    # Transaction costs
    maker_fee: float = -0.0001  # Maker rebate (-1 bp)
    taker_fee: float = 0.0002  # Taker fee (2 bp)
    slippage_bps: float = 0.5  # Slippage (0.5 bp)
    
    # Capital constraints
    initial_capital: float = 1_000_000.0  # $1M
    margin_requirement: float = 0.1  # 10% margin


@dataclass
class BacktestConfig:
    """Backtesting parameters"""
    num_simulations: int = 10_000  # Monte Carlo runs
    random_seed: Optional[int] = 42  # For reproducibility
    
    # Optimization grid
    gamma_grid: list = None  # Risk aversion values
    spread_grid: list = None  # Spread multiplier values
    
    def __post_init__(self):
        if self.gamma_grid is None:
            self.gamma_grid = [0.01, 0.05, 0.1, 0.2, 0.5]
        if self.spread_grid is None:
            self.spread_grid = [0.8, 1.0, 1.2, 1.5, 2.0]


@dataclass
class Config:
    """Master configuration"""
    market: MarketConfig = None
    strategy: StrategyConfig = None
    simulation: SimulationConfig = None
    backtest: BacktestConfig = None
    
    def __post_init__(self):
        if self.market is None:
            self.market = MarketConfig()
        if self.strategy is None:
            self.strategy = StrategyConfig()
        if self.simulation is None:
            self.simulation = SimulationConfig()
        if self.backtest is None:
            self.backtest = BacktestConfig()


def get_default_config() -> Config:
    """Returns default configuration"""
    return Config()
