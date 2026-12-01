import json
from pathlib import Path
from wealthpilot.agents.contracts import WorkflowContext
from wealthpilot.agents.orchestrator import MultiAgentOrchestrator

def main():
    c=WorkflowContext("SYNTHETIC-PORTFOLIO-0001","threshold_drift",{
      "data_provenance":"synthetic_demo_data",
      "drift_result":{"drift_score":.042,"threshold":.03,"breached":True,
                      "largest_drift_asset":"equity","source":"synthetic_demo"},
      "risk_assessment":{"risk_level":"moderate","approved":True,"violations":[],
                         "checks_performed":["volatility","concentration","drawdown"]},
      "tax_assessment":{"estimated_tax":1250,"method":"illustrative",
                        "assumptions":["synthetic demo"],"requires_tax_review":True},
      "compliance_assessment":{"approved":True,"checks_complete":True,
                               "violations":[],"policy_version":"demo-1.0"}
    })
    result=MultiAgentOrchestrator().run(c)
    out=Path("reports/day08/orchestration_demo.json")
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2,default=str),encoding="utf-8")
    print("WEALTHPILOT AI - DAY 08 MULTI-AGENT ORCHESTRATION")
    print("Workflow status:",result["status"])
    print("Agents:",", ".join(result["agent_results"]))
    print("Human approval required:",result["approval_required"])
    print("Trade execution:",result["execution_performed"])
    print("Audit SHA-256:",result["audit_sha256"])
    print("Saved:",out.resolve())
    print("Data provenance: SYNTHETIC")

if __name__=="__main__": main()
