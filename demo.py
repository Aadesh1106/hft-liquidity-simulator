"""
Quick Demo Script
Demonstrates basic usage of the market making simulator
"""

import numpy as np
from utils.config import get_default_config
from engine.simulator import SimulationEngine
from strategy.market_maker import MarketMakerStrategy
from visualization.plotter import Plotter


def quick_demo():
    """Run a quick demonstration"""
    print("=" * 60)
    print("HIGH-FREQUENCY MARKET MAKING SIMULATOR - QUICK DEMO")
    print("=" * 60)
    print()
    
    # Get default configuration
    config = get_default_config()
    
    # Reduce simulation time for quick demo
    config.simulation.simulation_time = 30.0  # 30 seconds
    
    print("Configuration:")
    print(f"  Simulation time: {config.simulation.simulation_time}s")
    print(f"  Risk aversion (γ): {config.strategy.risk_aversion}")
    print(f"  Position limit: {config.strategy.position_limit}")
    print(f"  Initial capital: ${config.simulation.initial_capital:,.0f}")
    print()
    
    # Create simulator and strategy
    print("Initializing simulator...")
    simulator = SimulationEngine(config)
    strategy = MarketMakerStrategy(config, simulator)
    
    # Run simulation
    num_steps = int(config.simulation.simulation_time / config.simulation.dt)
    print(f"Running {num_steps:,} steps...")
    
    for step in range(num_steps):
        simulator.step()
        strategy.on_step()
        
        # Progress updates
        if step % (num_steps // 5) == 0 and step > 0:
            progress = (step / num_steps) * 100
            state = simulator.get_state()
            print(f"  {progress:3.0f}% | PnL: ${state.pnl:8,.2f} | "
                  f"Inventory: {state.inventory:5d} | Fills: {state.num_fills:3d}")
    
    # Get final results
    state = simulator.get_state()
    metrics = strategy.get_performance_metrics()
    
    print()
    print("=" * 60)
    print("RESULTS")
    print("=" * 60)
    print(f"Final PnL:        ${state.pnl:,.2f}")
    print(f"Final Inventory:  {state.inventory}")
    print(f"Total Fills:      {state.num_fills}")
    print(f"Total Volume:     {state.total_volume:,}")
    print(f"Fill Ratio:       {state.num_fills / max(state.num_quotes, 1):.1%}")
    print()
    print(f"Sharpe Ratio:     {metrics['sharpe_ratio']:.2f}")
    print(f"Max Drawdown:     ${metrics['max_drawdown']:,.2f}")
    print(f"Avg Inventory:    {metrics['avg_inventory']:.1f}")
    print(f"Max Inventory:    {metrics['max_inventory']}")
    print("=" * 60)
    print()
    
    # Quick visualization
    print("Generating equity curve...")
    time = np.array(state.time_history)
    pnl = np.array(state.pnl_history)
    
    Plotter.plot_equity_curve(
        time, pnl,
        title="Quick Demo - Equity Curve"
    )
    
    print()
    print("Demo complete! ✓")
    print()
    print("Next steps:")
    print("  1. Run full simulation:     python main.py --mode single")
    print("  2. Run Monte Carlo:         python main.py --mode monte_carlo")
    print("  3. Optimize parameters:     python main.py --mode optimize")
    print()


if __name__ == "__main__":
    quick_demo()
