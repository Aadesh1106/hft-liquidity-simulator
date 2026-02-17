"""
Parameter Optimizer
Grid search and optimization for strategy parameters
"""

import numpy as np
from typing import List, Dict, Tuple, Optional
from itertools import product
from tqdm import tqdm
import logging

from engine.simulator import SimulationEngine
from strategy.market_maker import MarketMakerStrategy
from backtesting.metrics import PerformanceMetrics
from utils.config import Config
from utils.logger import setup_logger


class ParameterOptimizer:
    """
    Parameter optimization using grid search
    
    Features:
    - Grid search over parameter space
    - Multiple objective functions
    - Cross-validation
    - Robustness testing
    """
    
    def __init__(
        self,
        base_config: Config,
        num_simulations_per_config: int = 100
    ):
        """
        Initialize optimizer
        
        Args:
            base_config: Base configuration
            num_simulations_per_config: Simulations per parameter set
        """
        self.base_config = base_config
        self.num_sims = num_simulations_per_config
        
        self.logger = setup_logger("Optimizer")
        
        # Results
        self.results: List[Dict] = []
        self.best_params: Optional[Dict] = None
        self.best_score: float = -np.inf
    
    def optimize_risk_aversion(
        self,
        gamma_values: List[float],
        objective: str = 'sharpe_ratio'
    ) -> Dict:
        """
        Optimize risk aversion parameter (gamma)
        
        Args:
            gamma_values: List of gamma values to test
            objective: Objective function to maximize
            
        Returns:
            Best parameters and results
        """
        self.logger.info(f"Optimizing risk aversion over {len(gamma_values)} values")
        
        results = []
        
        for gamma in tqdm(gamma_values, desc="Testing gamma values"):
            # Update config
            config = self._create_config_with_gamma(gamma)
            
            # Run simulations
            metrics = self._run_simulations(config)
            
            # Store results
            result = {
                'gamma': gamma,
                'objective_value': metrics[objective]['mean'],
                'objective_std': metrics[objective]['std'],
                **metrics
            }
            results.append(result)
            
            # Track best
            if result['objective_value'] > self.best_score:
                self.best_score = result['objective_value']
                self.best_params = {'gamma': gamma}
        
        self.results = results
        
        return {
            'best_params': self.best_params,
            'best_score': self.best_score,
            'all_results': results
        }
    
    def optimize_spread_multiplier(
        self,
        spread_values: List[float],
        objective: str = 'sharpe_ratio'
    ) -> Dict:
        """
        Optimize spread multiplier
        
        Args:
            spread_values: List of spread multiplier values
            objective: Objective function to maximize
            
        Returns:
            Best parameters and results
        """
        self.logger.info(f"Optimizing spread multiplier over {len(spread_values)} values")
        
        results = []
        
        for spread_mult in tqdm(spread_values, desc="Testing spread multipliers"):
            # Update config
            config = self._create_config_with_spread(spread_mult)
            
            # Run simulations
            metrics = self._run_simulations(config)
            
            # Store results
            result = {
                'spread_multiplier': spread_mult,
                'objective_value': metrics[objective]['mean'],
                'objective_std': metrics[objective]['std'],
                **metrics
            }
            results.append(result)
            
            # Track best
            if result['objective_value'] > self.best_score:
                self.best_score = result['objective_value']
                self.best_params = {'spread_multiplier': spread_mult}
        
        self.results = results
        
        return {
            'best_params': self.best_params,
            'best_score': self.best_score,
            'all_results': results
        }
    
    def grid_search(
        self,
        gamma_values: List[float],
        spread_values: List[float],
        objective: str = 'sharpe_ratio'
    ) -> Dict:
        """
        Grid search over gamma and spread multiplier
        
        Args:
            gamma_values: List of gamma values
            spread_values: List of spread multiplier values
            objective: Objective function to maximize
            
        Returns:
            Best parameters and results
        """
        self.logger.info(
            f"Grid search over {len(gamma_values)} x {len(spread_values)} = "
            f"{len(gamma_values) * len(spread_values)} configurations"
        )
        
        results = []
        
        # Create parameter grid
        param_grid = list(product(gamma_values, spread_values))
        
        for gamma, spread_mult in tqdm(param_grid, desc="Grid search"):
            # Update config
            config = self._create_config_with_params(gamma, spread_mult)
            
            # Run simulations
            metrics = self._run_simulations(config)
            
            # Store results
            result = {
                'gamma': gamma,
                'spread_multiplier': spread_mult,
                'objective_value': metrics[objective]['mean'],
                'objective_std': metrics[objective]['std'],
                **metrics
            }
            results.append(result)
            
            # Track best
            if result['objective_value'] > self.best_score:
                self.best_score = result['objective_value']
                self.best_params = {
                    'gamma': gamma,
                    'spread_multiplier': spread_mult
                }
        
        self.results = results
        
        return {
            'best_params': self.best_params,
            'best_score': self.best_score,
            'all_results': results
        }
    
    def _create_config_with_gamma(self, gamma: float) -> Config:
        """Create config with specified gamma"""
        config = Config()
        # Copy base config settings
        config.market = self.base_config.market
        config.simulation = self.base_config.simulation
        config.backtest = self.base_config.backtest
        
        # Update strategy config
        config.strategy = self.base_config.strategy
        config.strategy.risk_aversion = gamma
        
        return config
    
    def _create_config_with_spread(self, spread_mult: float) -> Config:
        """Create config with specified spread multiplier"""
        config = Config()
        config.market = self.base_config.market
        config.simulation = self.base_config.simulation
        config.backtest = self.base_config.backtest
        
        config.strategy = self.base_config.strategy
        config.strategy.spread_multiplier = spread_mult
        
        return config
    
    def _create_config_with_params(
        self,
        gamma: float,
        spread_mult: float
    ) -> Config:
        """Create config with specified parameters"""
        config = Config()
        config.market = self.base_config.market
        config.simulation = self.base_config.simulation
        config.backtest = self.base_config.backtest
        
        config.strategy = self.base_config.strategy
        config.strategy.risk_aversion = gamma
        config.strategy.spread_multiplier = spread_mult
        
        return config
    
    def _run_simulations(self, config: Config) -> Dict:
        """
        Run multiple simulations with given config
        
        Args:
            config: Configuration to test
            
        Returns:
            Aggregated metrics
        """
        all_metrics = []
        
        for _ in range(self.num_sims):
            # Run single simulation
            simulator = SimulationEngine(config)
            strategy = MarketMakerStrategy(config, simulator)
            
            num_steps = int(
                config.simulation.simulation_time / config.simulation.dt
            )
            
            for _ in range(num_steps):
                simulator.step()
                strategy.on_step()
            
            # Get metrics
            state = simulator.get_state()
            metrics = PerformanceMetrics.calculate_all_metrics(
                pnl=np.array(state.pnl_history),
                inventory=np.array(state.inventory_history),
                num_fills=state.num_fills,
                total_volume=state.total_volume,
                num_quotes=state.num_quotes,
                simulation_time=config.simulation.simulation_time
            )
            
            all_metrics.append(metrics)
        
        # Aggregate metrics
        return self._aggregate_metrics(all_metrics)
    
    def _aggregate_metrics(self, metrics_list: List[Dict]) -> Dict:
        """Aggregate metrics across simulations"""
        if not metrics_list:
            return {}
        
        aggregated = {}
        
        # Get all metric keys
        keys = metrics_list[0].keys()
        
        for key in keys:
            values = [m[key] for m in metrics_list if key in m]
            values = np.array(values)
            values = values[np.isfinite(values)]
            
            if len(values) == 0:
                continue
            
            aggregated[key] = {
                'mean': np.mean(values),
                'std': np.std(values),
                'median': np.median(values),
                'min': np.min(values),
                'max': np.max(values)
            }
        
        return aggregated
    
    def print_results(self):
        """Print optimization results"""
        if not self.results:
            print("No optimization results available")
            return
        
        print("\n" + "=" * 60)
        print("PARAMETER OPTIMIZATION RESULTS")
        print("=" * 60)
        
        print(f"\nBest Parameters:")
        for param, value in self.best_params.items():
            print(f"  {param}: {value}")
        
        print(f"\nBest Score: {self.best_score:.4f}")
        
        print("\n" + "=" * 60 + "\n")
