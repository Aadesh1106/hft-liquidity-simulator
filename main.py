"""
High-Frequency Market Making Simulator
Main entry point for running simulations and backtests

Author: Quantitative Research Team
Date: 2026
"""

import numpy as np
import argparse
import logging
from pathlib import Path

from utils.config import get_default_config, Config
from utils.logger import setup_logger
from engine.simulator import SimulationEngine
from strategy.market_maker import MarketMakerStrategy
from backtesting.backtester import MonteCarloBacktester
from backtesting.optimizer import ParameterOptimizer
from visualization.plotter import Plotter


def run_single_simulation(config: Config, visualize: bool = True):
    """
    Run a single simulation
    
    Args:
        config: Simulation configuration
        visualize: Whether to plot results
    """
    logger = setup_logger("Main")
    logger.info("Starting single simulation")
    
    # Create simulator and strategy
    simulator = SimulationEngine(config)
    strategy = MarketMakerStrategy(config, simulator)
    
    # Run simulation
    num_steps = int(config.simulation.simulation_time / config.simulation.dt)
    
    logger.info(f"Running {num_steps} steps ({config.simulation.simulation_time}s)")
    
    for step in range(num_steps):
        simulator.step()
        strategy.on_step()
        
        # Log progress
        if step % (num_steps // 10) == 0:
            progress = (step / num_steps) * 100
            state = simulator.get_state()
            logger.info(
                f"Progress: {progress:.0f}% | "
                f"PnL: ${state.pnl:,.2f} | "
                f"Inventory: {state.inventory} | "
                f"Fills: {state.num_fills}"
            )
    
    # Get final state
    state = simulator.get_state()
    
    # Print results
    logger.info("=" * 60)
    logger.info("SIMULATION COMPLETE")
    logger.info("=" * 60)
    logger.info(f"Final PnL: ${state.pnl:,.2f}")
    logger.info(f"Final Inventory: {state.inventory}")
    logger.info(f"Total Fills: {state.num_fills}")
    logger.info(f"Total Volume: {state.total_volume}")
    logger.info(f"Fill Ratio: {state.num_fills / state.num_quotes:.2%}")
    
    # Get performance metrics
    metrics = strategy.get_performance_metrics()
    logger.info(f"Sharpe Ratio: {metrics['sharpe_ratio']:.2f}")
    logger.info(f"Max Drawdown: ${metrics['max_drawdown']:,.2f}")
    logger.info("=" * 60)
    
    # Visualize
    if visualize:
        logger.info("Generating visualizations...")
        
        time = np.array(state.time_history)
        pnl = np.array(state.pnl_history)
        inventory = np.array(state.inventory_history)
        
        # Create output directory
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        
        # Plot equity curve
        Plotter.plot_equity_curve(
            time, pnl,
            title="Market Making Strategy - Equity Curve",
            save_path=output_dir / "equity_curve.png"
        )
        
        # Plot inventory
        Plotter.plot_inventory(
            time, inventory,
            position_limit=config.strategy.position_limit,
            title="Inventory Management",
            save_path=output_dir / "inventory.png"
        )
        
        # Plot risk summary
        Plotter.plot_risk_summary(
            pnl, inventory,
            title="Risk Analysis",
            save_path=output_dir / "risk_summary.png"
        )
        
        logger.info(f"Visualizations saved to {output_dir}/")


def run_monte_carlo(config: Config, num_simulations: int = 10000):
    """
    Run Monte Carlo backtest
    
    Args:
        config: Simulation configuration
        num_simulations: Number of simulations
    """
    logger = setup_logger("Main")
    logger.info(f"Starting Monte Carlo backtest with {num_simulations} simulations")
    
    # Create backtester
    backtester = MonteCarloBacktester(
        config=config,
        num_simulations=num_simulations,
        random_seed=config.backtest.random_seed
    )
    
    # Run backtest
    summary = backtester.run(verbose=True)
    
    # Print summary
    backtester.print_summary()
    
    # Get results
    results = backtester.get_results_dataframe()
    
    # Visualize
    logger.info("Generating visualizations...")
    
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    
    # Plot PnL distribution
    if hasattr(results, 'total_pnl'):
        pnl_values = results['total_pnl'].values
    else:
        pnl_values = [r['total_pnl'] for r in results]
    
    Plotter.plot_pnl_distribution(
        pnl_values,
        title=f"Monte Carlo PnL Distribution ({num_simulations} simulations)",
        save_path=output_dir / "pnl_distribution.png"
    )
    
    logger.info(f"Results saved to {output_dir}/")
    
    return summary, results


def run_optimization(config: Config):
    """
    Run parameter optimization
    
    Args:
        config: Base configuration
    """
    logger = setup_logger("Main")
    logger.info("Starting parameter optimization")
    
    # Create optimizer
    optimizer = ParameterOptimizer(
        base_config=config,
        num_simulations_per_config=100
    )
    
    # Grid search
    gamma_values = config.backtest.gamma_grid
    spread_values = config.backtest.spread_grid
    
    logger.info(f"Testing {len(gamma_values)} gamma values: {gamma_values}")
    logger.info(f"Testing {len(spread_values)} spread values: {spread_values}")
    
    results = optimizer.grid_search(
        gamma_values=gamma_values,
        spread_values=spread_values,
        objective='sharpe_ratio'
    )
    
    # Print results
    optimizer.print_results()
    
    # Visualize
    logger.info("Generating visualizations...")
    
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    
    # Plot gamma sensitivity
    gamma_results = [r for r in results['all_results'] 
                     if r['spread_multiplier'] == spread_values[len(spread_values)//2]]
    
    Plotter.plot_parameter_sensitivity(
        gamma_results,
        param_name='gamma',
        metric_name='sharpe_ratio',
        title='Risk Aversion (γ) Sensitivity Analysis',
        save_path=output_dir / "gamma_sensitivity.png"
    )
    
    # Plot spread sensitivity
    spread_results = [r for r in results['all_results'] 
                      if r['gamma'] == gamma_values[len(gamma_values)//2]]
    
    Plotter.plot_parameter_sensitivity(
        spread_results,
        param_name='spread_multiplier',
        metric_name='sharpe_ratio',
        title='Spread Multiplier Sensitivity Analysis',
        save_path=output_dir / "spread_sensitivity.png"
    )
    
    logger.info(f"Results saved to {output_dir}/")
    
    return results


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="High-Frequency Market Making Simulator"
    )
    
    parser.add_argument(
        '--mode',
        type=str,
        choices=['single', 'monte_carlo', 'optimize'],
        default='single',
        help='Simulation mode'
    )
    
    parser.add_argument(
        '--num_sims',
        type=int,
        default=10000,
        help='Number of Monte Carlo simulations'
    )
    
    parser.add_argument(
        '--no_viz',
        action='store_true',
        help='Disable visualizations'
    )
    
    parser.add_argument(
        '--gamma',
        type=float,
        default=None,
        help='Risk aversion parameter (overrides config)'
    )
    
    parser.add_argument(
        '--spread',
        type=float,
        default=None,
        help='Spread multiplier (overrides config)'
    )
    
    parser.add_argument(
        '--sim_time',
        type=float,
        default=None,
        help='Simulation time in seconds (overrides config)'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    logger = setup_logger("Main", level=logging.INFO)
    
    logger.info("=" * 60)
    logger.info("HIGH-FREQUENCY MARKET MAKING SIMULATOR")
    logger.info("=" * 60)
    
    # Load configuration
    config = get_default_config()
    
    # Override config with command line args
    if args.gamma is not None:
        config.strategy.risk_aversion = args.gamma
        logger.info(f"Using gamma = {args.gamma}")
    
    if args.spread is not None:
        config.strategy.spread_multiplier = args.spread
        logger.info(f"Using spread multiplier = {args.spread}")
    
    if args.sim_time is not None:
        config.simulation.simulation_time = args.sim_time
        logger.info(f"Using simulation time = {args.sim_time}s")
    
    # Run simulation based on mode
    if args.mode == 'single':
        run_single_simulation(config, visualize=not args.no_viz)
    
    elif args.mode == 'monte_carlo':
        run_monte_carlo(config, num_simulations=args.num_sims)
    
    elif args.mode == 'optimize':
        run_optimization(config)
    
    logger.info("Done!")


if __name__ == "__main__":
    main()
