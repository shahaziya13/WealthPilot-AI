import json
from pathlib import Path
from wealthpilot.stress import StressTestEngine, default_scenarios

ROOT = Path(__file__).resolve().parents[1]

def main():
    portfolio = {"portfolio_id": "WP-STRESS-DEMO-001", "market_value_inr": 10_000_000}
    weights = {
        "indian_equity": 0.34,
        "international_equity": 0.16,
        "indian_fixed_income": 0.20,
        "international_fixed_income": 0.10,
        "alternatives": 0.12,
        "cash": 0.08,
    }
    engine = StressTestEngine(review_loss_pct=0.10, critical_loss_pct=0.20)
    reports = engine.evaluate_many(portfolio, weights, default_scenarios(), "SYNTHETIC_DEMO")
    output = [r.to_dict() for r in reports]
    folder = ROOT / "reports" / "day13"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "stress_test_results.json"
    path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print("WEALTHPILOT AI - DAY 13 STRESS TEST DEMO")
    print(f"Portfolio: {portfolio['portfolio_id']}")
    print(f"Scenarios evaluated: {len(reports)}")
    for report in reports:
        print(
            f"{report.scenario_id}: loss={report.estimated_loss_pct:.2%}, "
            f"loss_inr=₹{report.estimated_loss_inr:,.2f}, "
            f"status={report.status}, largest_contributor={report.largest_loss_contributor}"
        )
    print("Data provenance: SYNTHETIC_DEMO")
    print("Trade execution: DISABLED")
    print(f"Report saved to: {path}")

if __name__ == "__main__":
    main()
