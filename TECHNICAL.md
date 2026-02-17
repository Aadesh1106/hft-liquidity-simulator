# Technical Documentation

## Mathematical Foundations

### 1. Avellaneda-Stoikov Model

The Avellaneda-Stoikov model provides a rigorous framework for optimal market making under inventory risk.

#### Problem Formulation

A market maker seeks to maximize expected utility of terminal wealth while managing inventory risk:

```
max E[U(X_T + q_T·S_T)]
```

where:
- `X_t`: cash position at time t
- `q_t`: inventory at time t
- `S_t`: asset price at time t
- `U(·)`: utility function (CARA: U(x) = -exp(-γx))

#### Optimal Quotes

The optimal bid and ask prices are derived using dynamic programming (HJB equation):

**Reservation Price:**
```
r(t) = s(t) - q·γ·σ²·(T-t)
```

This represents the indifference price - the market maker is neutral to buying or selling at this price.

**Optimal Spread:**
```
δ^a + δ^b = γ·σ²·(T-t) + (2/γ)·ln(1 + γ/κ)
```

Components:
1. `γ·σ²·(T-t)`: Risk premium (increases with volatility and time)
2. `(2/γ)·ln(1 + γ/κ)`: Order flow component (decreases with arrival rate)

**Bid/Ask Quotes:**
```
p^b = r(t) - δ^b
p^a = r(t) + δ^a
```

For symmetric spreads: `δ^a = δ^b = δ/2`

#### Key Insights

1. **Inventory Skewing**: Long inventory → lower reservation price → prefer to sell
2. **Volatility Widening**: Higher vol → wider spreads (more risk)
3. **Time Decay**: Approaching terminal time → tighter spreads (urgency to close)
4. **Risk Aversion**: Higher γ → wider spreads, more aggressive inventory management

---

### 2. Price Dynamics

#### Geometric Brownian Motion (GBM)

```
dS_t = μ·S_t·dt + σ·S_t·dW_t
```

Discrete approximation:
```
S_{t+Δt} = S_t·exp((μ - σ²/2)·Δt + σ·√Δt·Z)
```
where `Z ~ N(0,1)`

#### Stochastic Volatility (Heston-like)

```
dσ²_t = κ(θ - σ²_t)dt + ξ·σ_t·dW^σ_t
```

Parameters:
- `κ`: Mean reversion speed (how fast vol returns to long-term level)
- `θ`: Long-term variance
- `ξ`: Volatility of volatility (vol clustering)

Correlation structure:
```
dW^S_t·dW^σ_t = ρ·dt
```

Typically `ρ < 0` (leverage effect: price drops → vol increases)

---

### 3. Order Flow

#### Poisson Arrivals

Market orders arrive according to a Poisson process:
```
P(N(t) = k) = (λt)^k·exp(-λt) / k!
```

For small `Δt`:
```
P(arrival in Δt) ≈ λ·Δt
```

#### Order Placement

Limit orders are placed at distance `d` from mid price, where:
```
d ~ Exponential(λ_d)
```

This creates realistic order book shape (more orders near mid).

---

### 4. Performance Metrics

#### Sharpe Ratio

```
SR = (E[R] - R_f) / σ_R
```

Annualized:
```
SR_annual = SR_period · √(periods_per_year)
```

#### Sortino Ratio

```
Sortino = (E[R] - R_f) / σ_downside
```

where `σ_downside` only considers negative returns.

#### Maximum Drawdown

```
MDD = max_t (max_{s≤t} X_s - X_t)
```

#### Value at Risk (VaR)

95% VaR is the 5th percentile of the return distribution:
```
VaR_0.95 = -F^{-1}(0.05)
```

#### Conditional VaR (CVaR)

Expected loss beyond VaR:
```
CVaR_α = E[L | L > VaR_α]
```

---

## Implementation Details

### Order Book Structure

**Data Structure:**
```
bids: {price: PriceLevel}
asks: {price: PriceLevel}

PriceLevel:
  - price: float
  - orders: deque[Order]  # FIFO queue
  - total_quantity: int
```

**Time Complexity:**
- Submit order: O(1) amortized
- Cancel order: O(n) where n = orders at price level
- Get best bid/ask: O(1)
- Match order: O(k) where k = number of levels crossed

### Latency Modeling

Latency follows log-normal distribution:
```
latency ~ LogNormal(μ, σ)
```

where:
```
μ = ln(mean² / √(mean² + std²))
σ = √(ln(1 + std²/mean²))
```

### Slippage Model

Total slippage:
```
slippage = base + size_impact + vol_impact + spread_impact
```

Components:
1. **Base**: Fixed slippage (0.5 bp)
2. **Size**: `√(quantity) · factor`
3. **Volatility**: `volatility · factor`
4. **Spread**: Half the bid-ask spread

---

## Performance Optimization

### NumPy Vectorization

Instead of:
```python
for i in range(n):
    result[i] = compute(data[i])
```

Use:
```python
result = np.vectorize_compute(data)
```

### Memory Efficiency

Pre-allocate arrays:
```python
pnl_history = np.zeros(num_steps)
```

### Profiling

Use `cProfile` for bottleneck identification:
```bash
python -m cProfile -o profile.prof main.py
```

---

## Testing Strategy

### Unit Tests

Test individual components:
- Order book matching logic
- Price dynamics evolution
- Strategy quote calculation

### Integration Tests

Test component interactions:
- Simulator + Strategy
- Matching engine + Order book

### Statistical Tests

Verify distributional properties:
- Price returns normality
- Order arrival Poisson
- Volatility mean reversion

---

## Calibration

### Volatility Estimation

Rolling window estimator:
```python
returns = np.diff(np.log(prices))
vol = np.std(returns) / np.sqrt(dt)
```

### Arrival Intensity

Exponential moving average:
```python
κ_t = α·fill_rate_t + (1-α)·κ_{t-1}
```

---

## Extensions

### 1. Multi-Level Quoting

Quote at multiple price levels:
```python
for i in range(num_levels):
    bid_price = reservation - (i+1)·tick_size
    ask_price = reservation + (i+1)·tick_size
    submit_quote(bid_price, ask_price, size[i])
```

### 2. Adverse Selection

Model informed traders:
```python
if signal > threshold:
    # Informed trader detected
    widen_spread()
    reduce_size()
```

### 3. Machine Learning

Use ML for parameter adaptation:
```python
optimal_gamma = model.predict(market_features)
```

---

## Production Considerations

### 1. Risk Controls

- **Pre-trade checks**: Position limits, capital constraints
- **Real-time monitoring**: PnL, inventory, drawdown
- **Circuit breakers**: Auto-halt on limit breach

### 2. Latency

- **Co-location**: Minimize network latency
- **Optimized code**: C++/Rust for critical path
- **Hardware**: FPGA for ultra-low latency

### 3. Monitoring

- **Metrics**: Fill rates, adverse selection, PnL attribution
- **Alerts**: Anomaly detection, limit breaches
- **Logging**: Full audit trail

---

## References

### Core Papers

1. **Avellaneda & Stoikov (2008)**
   - "High-frequency trading in a limit order book"
   - Quantitative Finance, 8(3), 217-224
   - [Foundation of the model]

2. **Guéant, Lehalle & Fernandez-Tapia (2013)**
   - "Dealing with the inventory risk"
   - Mathematics and Financial Economics, 7(4), 477-507
   - [Extensions and generalizations]

3. **Cartea, Jaimungal & Penalva (2015)**
   - "Algorithmic and High-Frequency Trading"
   - Cambridge University Press
   - [Comprehensive textbook]

### Market Microstructure

4. **Cont, Stoikov & Talreja (2010)**
   - "A stochastic model for order book dynamics"
   - Operations Research, 58(3), 549-563

5. **Gould et al. (2013)**
   - "Limit order books"
   - Quantitative Finance, 13(11), 1709-1742

---

## Glossary

- **CARA**: Constant Absolute Risk Aversion
- **CVaR**: Conditional Value at Risk
- **FIFO**: First In First Out
- **GBM**: Geometric Brownian Motion
- **HJB**: Hamilton-Jacobi-Bellman
- **LOB**: Limit Order Book
- **PnL**: Profit and Loss
- **VaR**: Value at Risk
- **VWAP**: Volume-Weighted Average Price
