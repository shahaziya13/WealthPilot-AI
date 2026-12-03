# Day 10 — Backtesting and Strategy Evaluation

## Strategies
1. WealthPilot AI hybrid: rebalance when maximum absolute asset-class drift exceeds 75% of the portfolio drift band, or at a 21-session review when drift exceeds 50% of the band.
2. Legacy: rebalance to strategic allocation every 21 trading sessions.
3. Threshold-only: rebalance when maximum absolute drift exceeds the configured portfolio drift band.
4. Buy-and-hold: no rebalancing after initial allocation.

## Timing and look-ahead control
Each day's return is earned using start-of-day weights. Closing weights are then marked to market. A trigger is evaluated only after that day's return; a rebalance occurs at the close and its cost is deducted after the gross return. The current day's return is not used to choose a trade before it is earned.

## Metrics
Total return, CAGR, annualised volatility, Sharpe ratio, maximum drawdown, tracking error versus static strategic allocation, one-way turnover, transaction costs, rebalance count and constraint-violation count.

## Limitations
The run uses the 252-day synthetic asset-class return series and a reproducible risk-category-stratified sample of portfolios. Synthetic returns are not actual NSE/BSE observations. The current WealthPilot AI hybrid is a transparent rule-based trigger policy, not a learned model and not a direct call to the CVXPY optimiser. Tax efficiency and tax drag are NOT_MODELLED (missing values, not zero). Market impact, partial fills, liquidity constraints, security-level execution and live trading are not modelled. This is not investment advice.

## Run
```powershell
python -m pytest tests\test_backtesting.py -v
python scripts\run_backtest.py
```

Outputs: `reports/day10/strategy_summary.csv`, `strategy_comparison.csv`, `daily_nav.parquet`, and `manifest.json`.
