
from datetime import timedelta
from pathlib import Path
import json

from wealthpilot.approval import (
    ApprovalDecision,
    ApprovalService,
    Role,
)
from wealthpilot.approval.models import utc_now


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "day09"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

service = ApprovalService(REPORT_DIR / "approval_audit.jsonl")

proposal = {
    "portfolio_id": "DEMO-PORTFOLIO-001",
    "data_provenance": "SYNTHETIC_DEMO_DATA",
    "recommended_trades": [
        {"symbol": "DEMO-EQUITY-001", "side": "SELL", "quantity": 5},
        {"symbol": "DEMO-DEBT-001", "side": "BUY", "quantity": 5},
    ],
    "trade_execution": False,
}

request = service.submit(
    portfolio_id="DEMO-PORTFOLIO-001",
    proposal_id="DEMO-PROPOSAL-001",
    proposal=proposal,
    submitted_by="demo-advisor",
    role=Role.ADVISOR,
    expires_at=utc_now() + timedelta(hours=2),
)

decision = service.decide(
    request_id=request.request_id,
    actor="demo-advisor-reviewer",
    role=Role.ADVISOR,
    decision=ApprovalDecision.APPROVE,
    reason="Demonstration approval after review of the synthetic proposal.",
)

eligibility = service.authorize_for_execution(request.request_id)
history = service.history(request.request_id)

report = {
    "workflow": "WealthPilot AI Day 09",
    "data_provenance": "SYNTHETIC",
    "request_id": request.request_id,
    "proposal_hash": request.proposal_hash,
    "approval_status": decision.status.value,
    "decision_by": decision.decision_by,
    "decision": decision.decision.value,
    "audit_chain_valid": service.audit.verify(),
    "audit_event_count": len(history),
    "eligible_for_execution": eligibility.eligible_for_execution,
    "execution_enabled": eligibility.execution_enabled,
    "trade_execution_performed": False,
}

output_path = REPORT_DIR / "approval_demo.json"
output_path.write_text(
    json.dumps(report, indent=2),
    encoding="utf-8",
)

print("WEALTHPILOT AI - DAY 09 APPROVAL DEMO")
print(json.dumps(report, indent=2))
print(f"\nReport saved to: {output_path}")
