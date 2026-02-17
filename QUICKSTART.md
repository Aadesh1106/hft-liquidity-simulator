# QUICK START GUIDE

## Installation & Setup (2 minutes)

### Step 1: Install Dependencies
```bash
cd "high frequency market marking simulator"
pip install -r requirements.txt
```

This installs:
- numpy (numerical computing)
- pandas (data analysis)
- scipy (scientific computing)
- matplotlib (plotting)
- seaborn (statistical visualization)
- tqdm (progress bars)

### Step 2: Verify Installation
```bash
python -c "import numpy, pandas, scipy, matplotlib, seaborn, tqdm; print('All dependencies installed!')"
```

---

## Running Simulations (3 modes)

### Mode 1: Quick Demo (30 seconds)
**Best for:** First-time users, quick overview

```bash
python demo.py
```

**What it does:**
- Runs a 30-second simulation
- Shows real-time progress
- Displays final metrics
- Generates equity curve plot

**Expected output:**
```
Final PnL: ~$1,200
Sharpe Ratio: ~2.0
Max Drawdown: ~$300
Total Fills: ~80-100
```

---

### Mode 2: Single Simulation (1 minute)
**Best for:** Detailed analysis, parameter testing

```bash
python main.py --mode single
```

**What it does:**
- Runs a 60-second simulation
- Generates comprehensive visualizations:
  - `output/equity_curve.png`
  - `output/inventory.png`
  - `output/risk_summary.png`
- Displays detailed metrics

**Custom parameters:**
```bash
# Higher risk aversion (more conservative)
python main.py --mode single --gamma 0.5

# Wider spreads
python main.py --mode single --spread 2.0

# Longer simulation (5 minutes)
python main.py --mode single --sim_time 300
```

---

### Mode 3: Monte Carlo Backtest (5-10 minutes)
**Best for:** Statistical analysis, robustness testing

```bash
python main.py --mode monte_carlo --num_sims 10000
```

**What it does:**
- Runs 10,000 independent simulations
- Computes statistical summaries
- Generates PnL distribution plot
- Shows confidence intervals

**Expected output:**
```
Success Rate: ~65-70%
Mean PnL: $1,000-1,500 ± $800
Sharpe Ratio: 1.8-2.2 ± 0.5
Probability of >5% loss: ~2-3%
```

**Faster testing (1,000 sims):**
```bash
python main.py --mode monte_carlo --num_sims 1000
```

---

### Mode 4: Parameter Optimization (15-30 minutes)
**Best for:** Finding optimal parameters

```bash
python main.py --mode optimize
```

**What it does:**
- Grid search over risk aversion (γ) and spread multiplier
- Tests 25 parameter combinations (5x5 grid)
- Runs 100 simulations per combination
- Generates sensitivity plots

**Expected output:**
```
Best Parameters:
  gamma: 0.1
  spread_multiplier: 1.2
Best Sharpe Ratio: ~2.3
```

---

## Understanding the Output

### Console Output

```
==========================================
SIMULATION COMPLETE
==========================================
Final PnL:        $1,247.32
Final Inventory:  -50
Total Fills:      87
Total Volume:     8,700
Fill Ratio:       23.4%

Sharpe Ratio:     2.14
Max Drawdown:     $312.45
==========================================
```

**Key Metrics:**
- **PnL**: Profit/Loss in dollars
- **Inventory**: Current position (positive = long, negative = short)
- **Fills**: Number of times our quotes were hit
- **Fill Ratio**: Fills / Total quotes (higher = more aggressive)
- **Sharpe Ratio**: Risk-adjusted returns (>2 is excellent)
- **Max Drawdown**: Largest peak-to-trough decline

### Visualizations

**1. Equity Curve** (`output/equity_curve.png`)
- Shows PnL over time
- Green area = profit, Red line = break-even
- Should trend upward for profitable strategy

**2. Inventory** (`output/inventory.png`)
- Shows position over time
- Should oscillate around zero (market maker doesn't accumulate)
- Red lines = position limits

**3. Risk Summary** (`output/risk_summary.png`)
- Drawdown: Shows risk periods
- Returns distribution: Should be centered around zero
- Inventory distribution: Should be symmetric
- Rolling Sharpe: Shows consistency

**4. PnL Distribution** (`output/pnl_distribution.png`)
- Histogram of final PnLs from Monte Carlo
- Should be right-skewed (more wins than losses)
- Shows win rate and statistics

---

## Customization

### Configuration File: `utils/config.py`

**Common adjustments:**

```python
# More conservative (wider spreads, lower risk)
config.strategy.risk_aversion = 0.5  # Default: 0.1
config.strategy.spread_multiplier = 2.0  # Default: 1.0

# More aggressive (tighter spreads, higher risk)
config.strategy.risk_aversion = 0.05
config.strategy.spread_multiplier = 0.8

# Larger position limits
config.strategy.position_limit = 2000  # Default: 1000

# Different market conditions
config.market.base_volatility = 0.30  # Default: 0.20 (20%)
config.market.market_order_arrival_rate = 20.0  # Default: 10.0
```

---

## Troubleshooting

### Issue: Import errors
```
ModuleNotFoundError: No module named 'numpy'
```
**Solution:** Install dependencies
```bash
pip install -r requirements.txt
```

### Issue: Plots not showing
**Solution:** Running in headless environment
```bash
# Disable visualizations
python main.py --mode single --no_viz
```

### Issue: Slow performance
**Solution:** Reduce simulation parameters
```python
# In utils/config.py
config.simulation.simulation_time = 30.0  # Shorter simulation
config.backtest.num_simulations = 1000  # Fewer Monte Carlo runs
```

### Issue: Memory errors
**Solution:** Reduce history tracking
```python
# In engine/simulator.py, comment out history tracking
# self.state.pnl_history.append(self.state.pnl)
```

---

## Next Steps

### 1. Understand the Theory
Read `TECHNICAL.md` for mathematical foundations:
- Avellaneda-Stoikov model
- Stochastic processes
- Performance metrics

### 2. Explore the Code
Start with:
1. `models/avellaneda_stoikov.py` - Core strategy
2. `engine/simulator.py` - Simulation orchestration
3. `strategy/market_maker.py` - Strategy implementation

### 3. Experiment
Try different parameters:
- Risk aversion (γ): 0.01 to 1.0
- Spread multiplier: 0.5 to 3.0
- Volatility: 0.1 to 0.5
- Order arrival rates: 5 to 50

### 4. Extend
Add new features:
- Multi-level quoting
- Adverse selection detection
- Machine learning for parameters
- Real market data integration

---

## Performance Benchmarks

**Hardware:** Standard laptop (Intel i5, 8GB RAM)

| Mode | Time | Output |
|------|------|--------|
| Demo | 30s | Console + 1 plot |
| Single | 1min | Console + 3 plots |
| Monte Carlo (1K) | 2min | Console + 1 plot |
| Monte Carlo (10K) | 10min | Console + 1 plot |
| Optimize | 30min | Console + 2 plots |

---

## Tips for Best Results

1. **Start with demo**: Get familiar with output
2. **Run single simulation**: Understand behavior
3. **Try different parameters**: See sensitivity
4. **Run Monte Carlo**: Assess robustness
5. **Optimize**: Find best parameters
6. **Read documentation**: Understand theory

---

## Common Questions

**Q: What's a good Sharpe ratio?**
A: >1.5 is good, >2.0 is excellent, >3.0 is exceptional

**Q: Why is my PnL negative?**
A: Market making can lose money in trending markets. Try:
- Wider spreads (increase spread_multiplier)
- Higher risk aversion (increase gamma)
- Lower volatility environment

**Q: How do I make it more profitable?**
A: Balance risk and return:
- Tighter spreads → more fills but more risk
- Wider spreads → fewer fills but safer
- Optimal is usually in between (use optimizer)

**Q: Can I use this for real trading?**
A: No! This is educational. Real trading requires:
- Real market data calibration
- Extensive backtesting
- Risk controls
- Regulatory compliance
- Production infrastructure

---

## Support

For issues or questions:
1. Check `README.md` for overview
2. Check `TECHNICAL.md` for theory
3. Check `PROJECT_SUMMARY.md` for details
4. Review code comments

---

**Ready to start? Run the demo!**

```bash
python demo.py
```

**Happy trading! 🚀📈**
