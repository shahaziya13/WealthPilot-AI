# Day 13 — Stress Testing and Resilience Engineering

## Delivered
- Deterministic asset-class shock engine for six portfolio asset classes.
- Four illustrative adverse scenarios: global equity sell-off, inflation/rate shock, liquidity crunch, and currency/global-risk shock.
- Portfolio-level P&L estimate, stressed value, percentage loss, asset-class contribution and largest loss contributor.
- Configurable review and critical-loss thresholds.
- Fail-closed validation for portfolio identity/value, missing weights/shocks, non-finite inputs, invalid ranges and non-fully-invested portfolios.
- Batch scenario evaluation, synthetic demo output, and automated tests.

## Run
```powershell
python -m pytest tests\test_stress_engine.py -v
python scripts\run_stress_demo.py
```

## Interpretation and limitations
- Scenario shocks are illustrative assumptions, not forecasts or reconstructions of actual historical crises.
- This is deterministic scenario analysis, not VaR, expected shortfall, Monte Carlo simulation, or a probability estimate.
- The model operates at six asset-class level; it does not model individual securities, correlations changing under stress, derivatives, leverage, counterparty risk, liquidity haircuts, margin calls, taxes, or execution costs.
- Loss thresholds are configurable engineering review thresholds, not regulatory limits or client suitability advice.
- A scenario result is not a prediction of what a portfolio will earn or lose.
- Synthetic demo inputs only. No broker connection or trade execution.
