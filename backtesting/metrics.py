"""
Performance Metrics
Comprehensive performance analysis for trading strategies
"""

import numpy as np
from typing import List, Dict, Optional
from scipy import stats


class PerformanceMetrics:
    """
    Calculate comprehensive performance metrics
    
    Metrics include:
    - Returns-based: Sharpe, Sortino, Calmar
    - Risk: VaR, CVaR, Maximum Drawdown
    - Trading: Win rate, profit factor, fill ratio
    """
    
    @staticmethod
    def sharpe_ratio(
        returns: np.ndarray,
        risk_free_rate: float = 0.0,
        periods_per_year: int = 252
    ) -> float:
        """
        Calculate annualized Sharpe ratio
        
        Args:
            returns: Array of returns
            risk_free_rate: Risk-free rate (annualized)
            periods_per_year: Number of periods per year
            
        Returns:
            Annualized Sharpe ratio
        """
        if len(returns) == 0 or np.std(returns) == 0:
            return 0.0
        
        excess_returns = returns - risk_free_rate / periods_per_year
        sharpe = np.mean(excess_returns) / np.std(excess_returns)
        
        return sharpe * np.sqrt(periods_per_year)
    
    @staticmethod
    def sortino_ratio(
        returns: np.ndarray,
        risk_free_rate: float = 0.0,
        periods_per_year: int = 252
    ) -> float:
        """
        Calculate Sortino ratio (downside deviation)
        
        Args:
            returns: Array of returns
            risk_free_rate: Risk-free rate
            periods_per_year: Number of periods per year
            
        Returns:
            Annualized Sortino ratio
        """
        if len(returns) == 0:
            return 0.0
        
        excess_returns = returns - risk_free_rate / periods_per_year
        
        # Downside deviation (only negative returns)
        downside_returns = returns[returns < 0]
        if len(downside_returns) == 0:
            return np.inf if np.mean(excess_returns) > 0 else 0.0
        
        downside_std = np.std(downside_returns)
        if downside_std == 0:
            return 0.0
        
        sortino = np.mean(excess_returns) / downside_std
        
        return sortino * np.sqrt(periods_per_year)
    
    @staticmethod
    def max_drawdown(pnl: np.ndarray) -> Dict[str, float]:
        """
        Calculate maximum drawdown
        
        Args:
            pnl: Array of cumulative PnL
            
        Returns:
            Dictionary with max_drawdown, peak, trough
        """
        if len(pnl) == 0:
            return {'max_drawdown': 0.0, 'peak': 0.0, 'trough': 0.0}
        
        cummax = np.maximum.accumulate(pnl)
        drawdown = cummax - pnl
        
        max_dd_idx = np.argmax(drawdown)
        max_dd = drawdown[max_dd_idx]
        
        # Find peak before max drawdown
        peak_idx = np.argmax(pnl[:max_dd_idx + 1]) if max_dd_idx > 0 else 0
        peak = pnl[peak_idx]
        trough = pnl[max_dd_idx]
        
        return {
            'max_drawdown': max_dd,
            'peak': peak,
            'trough': trough,
            'peak_idx': peak_idx,
            'trough_idx': max_dd_idx
        }
    
    @staticmethod
    def calmar_ratio(
        returns: np.ndarray,
        pnl: np.ndarray,
        periods_per_year: int = 252
    ) -> float:
        """
        Calculate Calmar ratio (return / max drawdown)
        
        Args:
            returns: Array of returns
            pnl: Array of cumulative PnL
            periods_per_year: Number of periods per year
            
        Returns:
            Calmar ratio
        """
        if len(returns) == 0:
            return 0.0
        
        annual_return = np.mean(returns) * periods_per_year
        max_dd = PerformanceMetrics.max_drawdown(pnl)['max_drawdown']
        
        if max_dd == 0:
            return np.inf if annual_return > 0 else 0.0
        
        return annual_return / max_dd
    
    @staticmethod
    def value_at_risk(
        returns: np.ndarray,
        confidence: float = 0.95
    ) -> float:
        """
        Calculate Value at Risk (VaR)
        
        Args:
            returns: Array of returns
            confidence: Confidence level (e.g., 0.95 for 95%)
            
        Returns:
            VaR (positive number representing potential loss)
        """
        if len(returns) == 0:
            return 0.0
        
        return -np.percentile(returns, (1 - confidence) * 100)
    
    @staticmethod
    def conditional_var(
        returns: np.ndarray,
        confidence: float = 0.95
    ) -> float:
        """
        Calculate Conditional VaR (CVaR / Expected Shortfall)
        
        Args:
            returns: Array of returns
            confidence: Confidence level
            
        Returns:
            CVaR (average loss beyond VaR)
        """
        if len(returns) == 0:
            return 0.0
        
        var = PerformanceMetrics.value_at_risk(returns, confidence)
        
        # Average of returns worse than VaR
        tail_returns = returns[returns < -var]
        
        if len(tail_returns) == 0:
            return var
        
        return -np.mean(tail_returns)
    
    @staticmethod
    def win_rate(returns: np.ndarray) -> float:
        """Calculate win rate (% of positive returns)"""
        if len(returns) == 0:
            return 0.0
        
        return np.sum(returns > 0) / len(returns)
    
    @staticmethod
    def profit_factor(returns: np.ndarray) -> float:
        """
        Calculate profit factor (gross profit / gross loss)
        
        Returns:
            Profit factor (>1 is profitable)
        """
        if len(returns) == 0:
            return 0.0
        
        gross_profit = np.sum(returns[returns > 0])
        gross_loss = -np.sum(returns[returns < 0])
        
        if gross_loss == 0:
            return np.inf if gross_profit > 0 else 0.0
        
        return gross_profit / gross_loss
    
    @staticmethod
    def calculate_all_metrics(
        pnl: np.ndarray,
        inventory: np.ndarray,
        num_fills: int,
        total_volume: int,
        num_quotes: int,
        simulation_time: float
    ) -> Dict:
        """
        Calculate all performance metrics
        
        Args:
            pnl: PnL history
            inventory: Inventory history
            num_fills: Number of fills
            total_volume: Total volume traded
            num_quotes: Number of quotes submitted
            simulation_time: Total simulation time
            
        Returns:
            Dictionary of all metrics
        """
        if len(pnl) < 2:
            return {}
        
        # Calculate returns
        returns = np.diff(pnl)
        
        # Periods per year (assuming simulation_time is in seconds)
        # For intraday: use steps per day
        steps_per_second = len(pnl) / simulation_time
        steps_per_day = steps_per_second * 6.5 * 3600  # 6.5 hour trading day
        
        # Drawdown analysis
        dd_info = PerformanceMetrics.max_drawdown(pnl)
        
        metrics = {
            # Returns
            'total_pnl': pnl[-1],
            'mean_pnl': np.mean(pnl),
            'std_pnl': np.std(pnl),
            
            # Risk-adjusted returns
            'sharpe_ratio': PerformanceMetrics.sharpe_ratio(
                returns, periods_per_year=int(steps_per_day)
            ),
            'sortino_ratio': PerformanceMetrics.sortino_ratio(
                returns, periods_per_year=int(steps_per_day)
            ),
            'calmar_ratio': PerformanceMetrics.calmar_ratio(
                returns, pnl, periods_per_year=int(steps_per_day)
            ),
            
            # Risk metrics
            'max_drawdown': dd_info['max_drawdown'],
            'var_95': PerformanceMetrics.value_at_risk(returns, 0.95),
            'cvar_95': PerformanceMetrics.conditional_var(returns, 0.95),
            
            # Trading metrics
            'win_rate': PerformanceMetrics.win_rate(returns),
            'profit_factor': PerformanceMetrics.profit_factor(returns),
            'num_fills': num_fills,
            'total_volume': total_volume,
            'fill_ratio': num_fills / num_quotes if num_quotes > 0 else 0.0,
            
            # Inventory metrics
            'avg_inventory': np.mean(np.abs(inventory)),
            'max_inventory': np.max(np.abs(inventory)),
            'final_inventory': inventory[-1],
            'inventory_std': np.std(inventory),
            
            # Additional
            'simulation_time': simulation_time,
            'num_steps': len(pnl)
        }
        
        return metrics
