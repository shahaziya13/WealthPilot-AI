import json
from pathlib import Path
import pandas as pd
import yaml
from wealthpilot.backtesting import BacktestConfig, BacktestEngine

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "generated"
OUT = ROOT / "reports" / "day10"

def main():
    settings = yaml.safe_load((ROOT/"config"/"settings.yaml").read_text(encoding="utf-8"))
    cfg = BacktestConfig(**yaml.safe_load((ROOT/"config"/"backtesting.yaml").read_text(encoding="utf-8")))
    returns = pd.read_parquet(DATA/"asset_class_returns.parquet")
    portfolios = pd.read_parquet(DATA/"portfolios.parquet")
    targets = {k:v["allocation"] for k,v in settings["risk_categories"].items()}
    result = BacktestEngine(cfg, targets).run(returns, portfolios, synthetic_data=True)
    OUT.mkdir(parents=True, exist_ok=True)
    result.summary.to_csv(OUT/"strategy_summary.csv", index=False)
    result.daily_nav.to_parquet(OUT/"daily_nav.parquet", index=False)
    comparison = result.summary.groupby("strategy").agg(
        portfolios=("portfolio_id","nunique"), mean_cagr=("cagr","mean"),
        mean_sharpe=("sharpe_ratio","mean"), mean_max_drawdown=("max_drawdown","mean"),
        mean_turnover=("total_one_way_turnover","mean"),
        mean_transaction_cost_inr=("transaction_cost_inr","mean"),
        total_constraint_violations=("constraint_violation_count","sum"),
        mean_rebalances=("rebalance_count","mean")).reset_index()
    comparison.to_csv(OUT/"strategy_comparison.csv", index=False)
    (OUT/"manifest.json").write_text(json.dumps(result.provenance, indent=2), encoding="utf-8")
    print("WEALTHPILOT AI - DAY 10 BACKTEST")
    print("Data provenance:", result.provenance["data_provenance"])
    print("Portfolios:", result.provenance["portfolio_count_backtested"])
    print("Trading days:", result.provenance["trading_days"])
    print(comparison.to_string(index=False))
    print("Tax efficiency: NOT_MODELLED; trade execution: DISABLED")
    print("Reports:", OUT)

if __name__ == "__main__":
    main()
