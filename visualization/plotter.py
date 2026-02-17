"""
Visualization Tools
Plotting and analysis utilities
"""

import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from typing import List, Dict, Optional
import os


# Set style
sns.set_style("darkgrid")
plt.rcParams['figure.figsize'] = (12, 8)
plt.rcParams['font.size'] = 10


class Plotter:
    """
    Visualization tools for backtesting results
    
    Features:
    - Equity curves
    - Inventory tracking
    - PnL distributions
    - Risk analysis
    - Parameter sensitivity
    """
    
    @staticmethod
    def plot_equity_curve(
        time: np.ndarray,
        pnl: np.ndarray,
        title: str = "Equity Curve",
        save_path: Optional[str] = None
    ):
        """
        Plot equity curve
        
        Args:
            time: Time array
            pnl: PnL array
            title: Plot title
            save_path: Optional path to save figure
        """
        fig, ax = plt.subplots(figsize=(14, 6))
        
        ax.plot(time, pnl, linewidth=1.5, color='#2E86AB', alpha=0.8)
        ax.fill_between(time, 0, pnl, alpha=0.3, color='#2E86AB')
        
        ax.axhline(y=0, color='red', linestyle='--', alpha=0.5, linewidth=1)
        
        ax.set_xlabel('Time (seconds)', fontsize=12)
        ax.set_ylabel('PnL ($)', fontsize=12)
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3)
        
        # Add final PnL annotation
        final_pnl = pnl[-1]
        color = 'green' if final_pnl > 0 else 'red'
        ax.text(
            0.98, 0.95,
            f'Final PnL: ${final_pnl:,.2f}',
            transform=ax.transAxes,
            fontsize=11,
            verticalalignment='top',
            horizontalalignment='right',
            bbox=dict(boxstyle='round', facecolor=color, alpha=0.2)
        )
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        
        plt.show()
    
    @staticmethod
    def plot_inventory(
        time: np.ndarray,
        inventory: np.ndarray,
        position_limit: int,
        title: str = "Inventory Over Time",
        save_path: Optional[str] = None
    ):
        """
        Plot inventory over time
        
        Args:
            time: Time array
            inventory: Inventory array
            position_limit: Position limit for reference
            title: Plot title
            save_path: Optional path to save figure
        """
        fig, ax = plt.subplots(figsize=(14, 6))
        
        ax.plot(time, inventory, linewidth=1.5, color='#A23B72', alpha=0.8)
        ax.fill_between(time, 0, inventory, alpha=0.3, color='#A23B72')
        
        # Position limits
        ax.axhline(y=position_limit, color='red', linestyle='--', 
                   alpha=0.5, linewidth=1, label=f'Position Limit (±{position_limit})')
        ax.axhline(y=-position_limit, color='red', linestyle='--', 
                   alpha=0.5, linewidth=1)
        ax.axhline(y=0, color='black', linestyle='-', alpha=0.3, linewidth=1)
        
        ax.set_xlabel('Time (seconds)', fontsize=12)
        ax.set_ylabel('Inventory (shares)', fontsize=12)
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.legend(loc='upper right')
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        
        plt.show()
    
    @staticmethod
    def plot_pnl_distribution(
        pnl_values: List[float],
        title: str = "PnL Distribution",
        save_path: Optional[str] = None
    ):
        """
        Plot PnL distribution histogram
        
        Args:
            pnl_values: List of final PnL values from simulations
            title: Plot title
            save_path: Optional path to save figure
        """
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        
        pnl_array = np.array(pnl_values)
        
        # Histogram
        ax1.hist(pnl_array, bins=50, color='#18A558', alpha=0.7, edgecolor='black')
        ax1.axvline(x=0, color='red', linestyle='--', linewidth=2, label='Break-even')
        ax1.axvline(x=np.mean(pnl_array), color='blue', linestyle='-', 
                    linewidth=2, label=f'Mean: ${np.mean(pnl_array):,.2f}')
        ax1.axvline(x=np.median(pnl_array), color='orange', linestyle='-', 
                    linewidth=2, label=f'Median: ${np.median(pnl_array):,.2f}')
        
        ax1.set_xlabel('Final PnL ($)', fontsize=12)
        ax1.set_ylabel('Frequency', fontsize=12)
        ax1.set_title('PnL Distribution', fontsize=13, fontweight='bold')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Box plot
        bp = ax2.boxplot(pnl_array, vert=True, patch_artist=True,
                         boxprops=dict(facecolor='#18A558', alpha=0.7),
                         medianprops=dict(color='red', linewidth=2),
                         whiskerprops=dict(linewidth=1.5),
                         capprops=dict(linewidth=1.5))
        
        ax2.axhline(y=0, color='red', linestyle='--', linewidth=1, alpha=0.5)
        ax2.set_ylabel('Final PnL ($)', fontsize=12)
        ax2.set_title('PnL Box Plot', fontsize=13, fontweight='bold')
        ax2.grid(True, alpha=0.3, axis='y')
        
        # Statistics
        stats_text = (
            f"Mean: ${np.mean(pnl_array):,.2f}\n"
            f"Std: ${np.std(pnl_array):,.2f}\n"
            f"Min: ${np.min(pnl_array):,.2f}\n"
            f"Max: ${np.max(pnl_array):,.2f}\n"
            f"Win Rate: {np.sum(pnl_array > 0) / len(pnl_array):.1%}"
        )
        
        ax2.text(
            1.15, 0.5, stats_text,
            transform=ax2.transAxes,
            fontsize=10,
            verticalalignment='center',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5)
        )
        
        plt.suptitle(title, fontsize=14, fontweight='bold', y=1.02)
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        
        plt.show()
    
    @staticmethod
    def plot_risk_summary(
        pnl: np.ndarray,
        inventory: np.ndarray,
        title: str = "Risk Summary",
        save_path: Optional[str] = None
    ):
        """
        Plot comprehensive risk summary
        
        Args:
            pnl: PnL array
            inventory: Inventory array
            title: Plot title
            save_path: Optional path to save figure
        """
        fig = plt.figure(figsize=(16, 10))
        gs = fig.add_gridspec(3, 2, hspace=0.3, wspace=0.3)
        
        # 1. Drawdown
        ax1 = fig.add_subplot(gs[0, :])
        cummax = np.maximum.accumulate(pnl)
        drawdown = cummax - pnl
        
        ax1.fill_between(range(len(drawdown)), 0, drawdown, 
                         color='red', alpha=0.5, label='Drawdown')
        ax1.plot(drawdown, color='darkred', linewidth=1.5)
        ax1.set_ylabel('Drawdown ($)', fontsize=11)
        ax1.set_title('Drawdown Over Time', fontsize=12, fontweight='bold')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 2. Returns distribution
        ax2 = fig.add_subplot(gs[1, 0])
        returns = np.diff(pnl)
        ax2.hist(returns, bins=50, color='purple', alpha=0.7, edgecolor='black')
        ax2.axvline(x=0, color='red', linestyle='--', linewidth=2)
        ax2.set_xlabel('Returns ($)', fontsize=11)
        ax2.set_ylabel('Frequency', fontsize=11)
        ax2.set_title('Returns Distribution', fontsize=12, fontweight='bold')
        ax2.grid(True, alpha=0.3)
        
        # 3. Inventory distribution
        ax3 = fig.add_subplot(gs[1, 1])
        ax3.hist(inventory, bins=50, color='teal', alpha=0.7, edgecolor='black')
        ax3.axvline(x=0, color='red', linestyle='--', linewidth=2)
        ax3.set_xlabel('Inventory (shares)', fontsize=11)
        ax3.set_ylabel('Frequency', fontsize=11)
        ax3.set_title('Inventory Distribution', fontsize=12, fontweight='bold')
        ax3.grid(True, alpha=0.3)
        
        # 4. Rolling Sharpe
        ax4 = fig.add_subplot(gs[2, 0])
        window = min(100, len(returns) // 10)
        if window > 10:
            rolling_sharpe = []
            for i in range(window, len(returns)):
                window_returns = returns[i-window:i]
                if np.std(window_returns) > 0:
                    sharpe = np.mean(window_returns) / np.std(window_returns)
                    rolling_sharpe.append(sharpe)
                else:
                    rolling_sharpe.append(0)
            
            ax4.plot(rolling_sharpe, color='green', linewidth=1.5)
            ax4.axhline(y=0, color='red', linestyle='--', linewidth=1, alpha=0.5)
            ax4.set_ylabel('Rolling Sharpe', fontsize=11)
            ax4.set_title(f'Rolling Sharpe Ratio (window={window})', 
                         fontsize=12, fontweight='bold')
            ax4.grid(True, alpha=0.3)
        
        # 5. PnL vs Inventory scatter
        ax5 = fig.add_subplot(gs[2, 1])
        scatter = ax5.scatter(inventory, pnl, c=range(len(inventory)), 
                             cmap='viridis', alpha=0.5, s=10)
        ax5.axhline(y=0, color='red', linestyle='--', linewidth=1, alpha=0.5)
        ax5.axvline(x=0, color='red', linestyle='--', linewidth=1, alpha=0.5)
        ax5.set_xlabel('Inventory (shares)', fontsize=11)
        ax5.set_ylabel('PnL ($)', fontsize=11)
        ax5.set_title('PnL vs Inventory', fontsize=12, fontweight='bold')
        ax5.grid(True, alpha=0.3)
        plt.colorbar(scatter, ax=ax5, label='Time Step')
        
        plt.suptitle(title, fontsize=14, fontweight='bold')
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        
        plt.show()
    
    @staticmethod
    def plot_parameter_sensitivity(
        results: List[Dict],
        param_name: str,
        metric_name: str = 'sharpe_ratio',
        title: Optional[str] = None,
        save_path: Optional[str] = None
    ):
        """
        Plot parameter sensitivity analysis
        
        Args:
            results: List of optimization results
            param_name: Parameter name to plot
            metric_name: Metric to plot
            title: Plot title
            save_path: Optional path to save figure
        """
        if not results:
            print("No results to plot")
            return
        
        param_values = [r[param_name] for r in results]
        metric_values = [r[metric_name]['mean'] if isinstance(r[metric_name], dict) 
                        else r[metric_name] for r in results]
        metric_stds = [r[metric_name]['std'] if isinstance(r[metric_name], dict) 
                      else 0 for r in results]
        
        fig, ax = plt.subplots(figsize=(12, 6))
        
        ax.plot(param_values, metric_values, 'o-', linewidth=2, 
               markersize=8, color='#2E86AB', label=metric_name)
        
        # Error bars
        if any(metric_stds):
            ax.fill_between(param_values, 
                           np.array(metric_values) - np.array(metric_stds),
                           np.array(metric_values) + np.array(metric_stds),
                           alpha=0.3, color='#2E86AB')
        
        # Mark best
        best_idx = np.argmax(metric_values)
        ax.plot(param_values[best_idx], metric_values[best_idx], 
               'r*', markersize=20, label='Best')
        
        ax.set_xlabel(param_name.replace('_', ' ').title(), fontsize=12)
        ax.set_ylabel(metric_name.replace('_', ' ').title(), fontsize=12)
        
        if title is None:
            title = f'{metric_name.replace("_", " ").title()} vs {param_name.replace("_", " ").title()}'
        ax.set_title(title, fontsize=14, fontweight='bold')
        
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        
        plt.show()
