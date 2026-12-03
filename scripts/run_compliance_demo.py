import json
from pathlib import Path
from wealthpilot.compliance import ComplianceEngine

ROOT = Path(__file__).resolve().parents[1]

def main():
    proposal = {
        "data_provenance":"SYNTHETIC_DEMO",
        "portfolio":{"portfolio_id":"WP-DEMO-0001","market_value_inr":1000000,"risk_category":"Balanced"},
        "trade":{"action":"BUY","notional_inr":50000,"post_trade_security_weight":0.08},
        "security":{"security_id":"DEMO-EQ-001"},
        "restricted_list_checked":True,
        "tax_review_status":"CLEARED",
        "human_approval_status":"APPROVED",
    }
    report = ComplianceEngine().evaluate(proposal)
    out = ROOT / "reports" / "day12"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "compliance_demo.json"
    path.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
    print("WEALTHPILOT AI - DAY 12 COMPLIANCE DEMO")
    print(json.dumps(report.to_dict(), indent=2))
    print(f"Report saved to: {path}")
    print("Trade execution: DISABLED")

if __name__ == "__main__":
    main()
