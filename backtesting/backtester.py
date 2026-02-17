"""
Monte Carlo Backtester
Runs multiple simulations to assess strategy robustness
"""

import numpy as np
from typing import List, Dict, Optional
from tqdm import tqdm
import logging

from engine.simulator import SimulationEngine
from strategy.market_maker import MarketMakerStrategy
from backtesting.metrics import PerformanceMetrics
from utils.config import Config
from utils.logger import setup_logger


class MonteCarloBacktester:
    """
    Monte Carlo backtesting framework
    
    Features:
    - Multiple simulation runs
    - Statistical analysis of results
    - Confidence intervals
    - Robustness testing
    """
    
    def __init__(
        self,
        config: Config,
        num_simulations: int = 10000,
        random_seed: Optional[int] = None
    ):
        """
        Initialize backtester
        
        Args:
            config: Simulation configuration
            num_simulations: Number of Monte Carlo runs
            random_seed: Random seed for reproducibility
        """
        self.config = config
        self.num_simulations = num_simulations
        self.random_seed = random_seed
        
        self.logger = setup_logger("Backtester")
        
        # Results storage
        self.results: List[Dict] = []
        self.summary_stats: Dict = {}
    
    def run(self, verbose: bool = True) -> Dict:
        """
        Run Monte Carlo backtest
        
        Args:
            verbose: Show progress bar
            
        Returns:
            Summary statistics
        """
        self.logger.info(f"Starting Monte Carlo backtest with {self.num_simulations} simulations")
        
        # Set random seed
        if self.random_seed is not None:
            np.random.seed(self.random_seed)
        
        # Run simulations
        iterator = range(self.num_simulations)
        if verbose:
            iterator = tqdm(iterator, desc="Running simulations")
        
        for i in iterator:
            # Run single simulation
            result = self._run_single_simulation(i)
            self.results.append(result)
        
        # Compute summary statistics
        self.summary_stats = self._compute_summary_statistics()
        
        self.logger.info("Backtest complete")
        
        return self.summary_stats
    
    def _run_single_simulation(self, sim_id: int) -> Dict:
        """
        Run a single simulation
        
        Args:
            sim_id: Simulation ID
            
        Returns:
            Simulation results
        """
        # Create fresh simulator
        simulator = SimulationEngine(self.config)
        
        # Create strategy
        strategy = MarketMakerStrategy(self.config, simulator)
        
        # Run simulation
        num_steps = int(
            self.config.simulation.simulation_time / self.config.simulation.dt
        )
        
        for step in range(num_steps):
            # Step simulator
            simulator.step()
            
            # Execute strategy
            strategy.on_step()
        
        # Get final state
        state = simulator.get_state()
        
        # Calculate metrics
        metrics = PerformanceMetrics.calculate_all_metrics(
            pnl=np.array(state.pnl_history),
            inventory=np.array(state.inventory_history),
            num_fills=state.num_fills,
            total_volume=state.total_volume,
            num_quotes=state.num_quotes,
            simulation_time=self.config.simulation.simulation_time
        )
        
        # Add simulation ID
        metrics['sim_id'] = sim_id
        
        return metrics
    
    def _compute_summary_statistics(self) -> Dict:
        """
        Compute summary statistics across all simulations
        
        Returns:
            Summary statistics with confidence intervals
        """
        if not self.results:
            return {}
        
        # Extract key metrics
        metrics_to_summarize = [
            'total_pnl',
            'sharpe_ratio',
            'sortino_ratio',
            'max_drawdown',
            'win_rate',
            'profit_factor',
            'num_fills',
            'fill_ratio',
            'avg_inventory',
            'max_inventory'
        ]
        
        summary = {}
        
        for metric in metrics_to_summarize:
            values = [r[metric] for r in self.results if metric in r]
            
            if not values:
                continue
            
            values = np.array(values)
            
            # Remove inf and nan
            values = values[np.isfinite(values)]
            
            if len(values) == 0:
                continue
            
            summary[metric] = {
                'mean': np.mean(values),
                'median': np.median(values),
                'std': np.std(values),
                'min': np.min(values),
                'max': np.max(values),
                'q25': np.percentile(values, 25),
                'q75': np.percentile(values, 75),
                'q5': np.percentile(values, 5),
                'q95': np.percentile(values, 95)
            }
        
        # Success rate (positive PnL)
        pnl_values = np.array([r['total_pnl'] for r in self.results])
        summary['success_rate'] = np.sum(pnl_values > 0) / len(pnl_values)
        
        # Probability of loss > X%
        initial_capital = self.config.simulation.initial_capital
        loss_thresholds = [0.01, 0.05, 0.10]  # 1%, 5%, 10%
        
        for threshold in loss_thresholds:
            loss_amount = initial_capital * threshold
            prob_loss = np.sum(pnl_values < -loss_amount) / len(pnl_values)
            summary[f'prob_loss_{int(threshold*100)}pct'] = prob_loss
        
        return summary
    
    def get_results_dataframe(self):
        """
        Get results as pandas DataFrame
        
        Returns:
            DataFrame of all simulation results
        """
        try:
            import pandas as pd
            return pd.DataFrame(self.results)
        except ImportError:
            self.logger.warning("Pandas not available, returning raw results")
            return self.results
    
    def print_summary(self):
        """Print summary statistics"""
        if not self.summary_stats:
            print("No results available")
            return
        
        print("\n" + "=" * 60)
        print("MONTE CARLO BACKTEST SUMMARY")
        print(f"Number of simulations: {self.num_simulations}")
        print("=" * 60)
        
        # Success rate
        print(f"\nSuccess Rate: {self.summary_stats['success_rate']:.2%}")
        
        # Key metrics
        key_metrics = [
            ('Total PnL', 'total_pnl'),
            ('Sharpe Ratio', 'sharpe_ratio'),
            ('Sortino Ratio', 'sortino_ratio'),
            ('Max Drawdown', 'max_drawdown'),
            ('Win Rate', 'win_rate'),
            ('Profit Factor', 'profit_factor'),
            ('Fill Ratio', 'fill_ratio')
        ]
        
        print("\nKey Metrics (Mean ± Std) [5th-95th percentile]:")
        print("-" * 60)
        
        for name, key in key_metrics:
            if key in self.summary_stats:
                stats = self.summary_stats[key]
                print(f"{name:20s}: {stats['mean']:10.2f} ± {stats['std']:8.2f} "
                      f"[{stats['q5']:8.2f} - {stats['q95']:8.2f}]")
        
        # Risk metrics
        print("\nRisk Metrics:")
        print("-" * 60)
        
        for threshold in [1, 5, 10]:
            key = f'prob_loss_{threshold}pct'
            if key in self.summary_stats:
                print(f"Probability of >{threshold}% loss: {self.summary_stats[key]:.2%}")
        
        print("=" * 60 + "\n")
