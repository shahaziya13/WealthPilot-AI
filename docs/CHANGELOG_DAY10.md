# Changelog — Day 10

- Added an asset-class-level chronological backtesting engine.
- Added WealthPilot AI hybrid, legacy periodic, threshold-only and buy-and-hold policies.
- Added configurable linear transaction costs and a reproducible risk-category-stratified sample.
- Added CAGR, volatility, Sharpe, drawdown, tracking error, turnover, cost, rebalance and constraint metrics.
- Added synthetic-data provenance and explicit execution-disabled reporting.
- Tax metrics are marked NOT_MODELLED rather than incorrectly represented as zero.
- Added a command-line runner and automated tests.

Limitations: no tax-lot integration, market impact, partial fills, security-level execution, live trading, or full 50,000-portfolio backtest.
