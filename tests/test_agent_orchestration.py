import pytest
from wealthpilot.agents.contracts import WorkflowContext, AgentResult, AgentStatus
from wealthpilot.agents.orchestrator import MultiAgentOrchestrator, OrchestrationConfig

def context():
    return WorkflowContext("TEST-001","threshold",{
      "drift_result":{"drift_score":.042,"threshold":.03,"breached":True},
      "risk_assessment":{"approved":True,"violations":[]},
      "tax_assessment":{"estimated_tax":1250,"method":"illustrative"},
      "compliance_assessment":{"approved":True,"checks_complete":True,"violations":[]}
    })

def test_success_requires_approval():
    r=MultiAgentOrchestrator().run(context())
    assert r["status"]=="awaiting_approval" and r["approval_required"]
    assert r["execution_performed"] is False and len(r["agent_results"])==5

def test_risk_veto_stops_pipeline():
    c=context(); c.payload["risk_assessment"]["violations"]=["limit"]
    r=MultiAgentOrchestrator().run(c)
    assert r["status"]=="blocked" and "tax_specialist" not in r["agent_results"]

def test_compliance_veto_still_generates_explanation():
    c=context(); c.payload["compliance_assessment"]["approved"]=False
    r=MultiAgentOrchestrator().run(c)
    assert r["status"]=="blocked" and "explanation_writer" in r["agent_results"]

def test_missing_drift_fails_closed():
    c=context(); del c.payload["drift_result"]
    assert MultiAgentOrchestrator().run(c)["status"]=="failed"

def test_invalid_tax_fails_closed():
    c=context(); c.payload["tax_assessment"]["estimated_tax"]=-1
    assert MultiAgentOrchestrator().run(c)["status"]=="failed"

def test_audit_hash_and_events():
    r=MultiAgentOrchestrator().run(context())
    assert len(r["audit_sha256"])==64
    assert r["audit_events"][0]["event_type"]=="workflow_started"

def test_config_validation():
    with pytest.raises(ValueError): OrchestrationConfig(max_retries=-1)
    with pytest.raises(ValueError): OrchestrationConfig(agent_timeout_seconds=0)

class BrokenAgent:
    name="broken"
    def __init__(self): self.calls=0
    def run(self,c): self.calls+=1; raise RuntimeError("temporary")

def test_retry_then_fail():
    a=BrokenAgent()
    r=MultiAgentOrchestrator([a],OrchestrationConfig(max_retries=1)).run(context())
    assert a.calls==2 and r["status"]=="failed"

class BadContract:
    name="bad_contract"
    def run(self,c): return {"status":"success"}

def test_bad_agent_contract_fails():
    r=MultiAgentOrchestrator([BadContract()],OrchestrationConfig(max_retries=0)).run(context())
    assert r["status"]=="failed"

def test_missing_risk_approval_fails_closed():
    c=context()
    c.payload["risk_assessment"]={}
    r=MultiAgentOrchestrator().run(c)
    assert r["status"]=="blocked"
