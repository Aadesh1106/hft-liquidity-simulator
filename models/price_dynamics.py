"""
Price Dynamics Models
Implements Geometric Brownian Motion with Stochastic Volatility
"""

import numpy as np
from typing import Tuple


class PriceDynamics:
    """
    Price evolution model combining:
    1. Geometric Brownian Motion (GBM) for price
    2. Stochastic volatility (Heston-like) for realistic vol clustering
    
    dS_t = μ S_t dt + σ_t S_t dW^S_t
    dσ²_t = κ(θ - σ²_t) dt + ξ σ_t dW^σ_t
    
    where:
    - S_t: asset price
    - σ_t: instantaneous volatility
    - μ: drift (typically 0 for intraday)
    - κ: mean reversion speed
    - θ: long-term variance
    - ξ: volatility of volatility
    - W^S, W^σ: correlated Brownian motions
    """
    
    def __init__(
        self,
        initial_price: float,
        drift: float = 0.0,
        base_volatility: float = 0.20,
        vol_of_vol: float = 0.3,
        mean_reversion_speed: float = 2.0,
        long_term_vol: float = 0.20,
        correlation: float = -0.5,  # Price-vol correlation (typically negative)
        dt: float = 0.001
    ):
        """
        Initialize price dynamics
        
        Args:
            initial_price: Starting price
            drift: Annualized drift (μ)
            base_volatility: Initial volatility (σ_0)
            vol_of_vol: Volatility of volatility (ξ)
            mean_reversion_speed: Speed of vol mean reversion (κ)
            long_term_vol: Long-term volatility level (√θ)
            correlation: Correlation between price and vol shocks
            dt: Time step (in years)
        """
        self.S = initial_price
        self.mu = drift
        self.sigma = base_volatility
        self.xi = vol_of_vol
        self.kappa = mean_reversion_speed
        self.theta = long_term_vol ** 2  # Long-term variance
        self.rho = correlation
        self.dt = dt
        
        # For correlated Brownian motions
        self.sqrt_1_minus_rho2 = np.sqrt(1 - correlation ** 2)
    
    def step(self) -> Tuple[float, float]:
        """
        Evolve price and volatility by one time step
        
        Returns:
            (new_price, new_volatility)
        """
        # Generate correlated random shocks
        dW_S = np.random.normal(0, np.sqrt(self.dt))
        dW_sigma_indep = np.random.normal(0, np.sqrt(self.dt))
        
        # Correlated shock for volatility
        dW_sigma = self.rho * dW_S + self.sqrt_1_minus_rho2 * dW_sigma_indep
        
        # Update volatility (using variance process)
        sigma_squared = self.sigma ** 2
        d_sigma_squared = (
            self.kappa * (self.theta - sigma_squared) * self.dt +
            self.xi * self.sigma * dW_sigma
        )
        
        # Ensure non-negative variance (Feller condition)
        sigma_squared = max(sigma_squared + d_sigma_squared, 1e-6)
        self.sigma = np.sqrt(sigma_squared)
        
        # Update price (GBM)
        dS = self.mu * self.S * self.dt + self.sigma * self.S * dW_S
        self.S = max(self.S + dS, 0.01)  # Ensure positive price
        
        return self.S, self.sigma
    
    def get_price(self) -> float:
        """Get current price"""
        return self.S
    
    def get_volatility(self) -> float:
        """Get current volatility"""
        return self.sigma
    
    def reset(self, initial_price: float, base_volatility: float) -> None:
        """Reset to initial state"""
        self.S = initial_price
        self.sigma = base_volatility


class JumpDiffusion(PriceDynamics):
    """
    Extension with jump component (Merton model)
    
    dS_t = μ S_t dt + σ_t S_t dW_t + J_t S_t dN_t
    
    where:
    - N_t: Poisson process with intensity λ
    - J_t: jump size (log-normal)
    """
    
    def __init__(
        self,
        initial_price: float,
        jump_intensity: float = 0.1,  # Jumps per year
        jump_mean: float = 0.0,  # Mean log jump size
        jump_std: float = 0.02,  # Std of log jump size
        **kwargs
    ):
        super().__init__(initial_price, **kwargs)
        self.lambda_jump = jump_intensity
        self.jump_mean = jump_mean
        self.jump_std = jump_std
    
    def step(self) -> Tuple[float, float]:
        """Evolve with jumps"""
        # Standard diffusion step
        S, sigma = super().step()
        
        # Jump component
        if np.random.random() < self.lambda_jump * self.dt:
            # Jump occurs
            log_jump = np.random.normal(self.jump_mean, self.jump_std)
            jump_multiplier = np.exp(log_jump)
            self.S *= jump_multiplier
        
        return self.S, self.sigma
