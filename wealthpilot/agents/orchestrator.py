import hashlib, json, time
from dataclasses import dataclass
from datetime import datetime, timezone
from .contracts import AgentResult, AgentStatus, WorkflowStatus
from .portfolio_analyst import PortfolioAnalystAgent
from .risk_manager import RiskManagerAgent
from .tax_specialist import TaxSpecialistAgent
from .compliance_officer import ComplianceOfficerAgent
from .explanation_writer import ExplanationWriterAgent

@dataclass(frozen=True)
class OrchestrationConfig:
    max_retries:int=1
    agent_timeout_seconds:float=10.0
    require_human_approval:bool=True
    def __post_init__(self):
        if self.max_retries<0: raise ValueError("max_retries cannot be negative")
        if self.agent_timeout_seconds<=0: raise ValueError("timeout must be positive")

class MultiAgentOrchestrator:
    def __init__(self,agents=None,config=None):
        self.config=config or OrchestrationConfig()
        self.agents=list(agents) if agents is not None else [
            PortfolioAnalystAgent(),RiskManagerAgent(),TaxSpecialistAgent(),
            ComplianceOfficerAgent(),ExplanationWriterAgent()]
        names=[a.name for a in self.agents]
        if len(names)!=len(set(names)): raise ValueError("Agent names must be unique")

    def run(self,c):
        fingerprint=hashlib.sha256(json.dumps(c.payload,sort_keys=True,default=str).encode()).hexdigest()
        c.audit("workflow_started","orchestrator",{"input_sha256":fingerprint})
        failed=False
        for agent in self.agents:
            result=None
            for attempt in range(1,self.config.max_retries+2):
                started=time.monotonic()
                try:
                    result=agent.run(c)
                    if not isinstance(result,AgentResult): raise TypeError("Agent must return AgentResult")
                    result.attempts=attempt
                    if time.monotonic()-started>self.config.agent_timeout_seconds:
                        result.status=AgentStatus.TIMED_OUT
                        result.errors.append("Soft timeout exceeded after agent returned.")
                except Exception as e:
                    result=AgentResult(agent.name,AgentStatus.FAILED,"Agent raised exception.",
                        errors=[f"{type(e).__name__}: {e}"],attempts=attempt)
                if result.status not in (AgentStatus.FAILED,AgentStatus.TIMED_OUT): break
            c.prior_results[agent.name]=result
            c.audit("agent_completed",agent.name,result.to_dict())
            if result.status in (AgentStatus.FAILED,AgentStatus.TIMED_OUT):
                failed=True; c.veto_reasons.append(f"{agent.name} failed or timed out."); break
            if agent.name in ("risk_manager","compliance_officer") and result.data.get("veto"):
                c.veto_reasons.extend(result.data.get("violations",[]))
                c.veto_reasons.append(f"{agent.name} veto.")
                break

        # Always attempt the explanation step after a veto so the audit trail
        # contains a human-readable reason for the blocked workflow.
        if c.veto_reasons and not failed and "explanation_writer" not in c.prior_results:
            writer = next((a for a in self.agents if a.name == "explanation_writer"), None)
            if writer is not None:
                try:
                    explanation_result = writer.run(c)
                    if isinstance(explanation_result, AgentResult):
                        c.prior_results[writer.name] = explanation_result
                        c.audit("agent_completed", writer.name, explanation_result.to_dict())
                except Exception as e:
                    c.audit("agent_failed", writer.name, {"error": f"{type(e).__name__}: {e}"})

        if failed: status=WorkflowStatus.FAILED
        elif c.veto_reasons: status=WorkflowStatus.BLOCKED
        else:
            c.approval_required=self.config.require_human_approval
            status=WorkflowStatus.AWAITING_APPROVAL if c.approval_required else WorkflowStatus.COMPLETED
        c.audit("workflow_finished","orchestrator",{"status":status.value,
            "approval_required":c.approval_required,"execution_performed":False,
            "veto_reasons":c.veto_reasons})
        audit_hash=hashlib.sha256(json.dumps(c.audit_events,sort_keys=True,default=str).encode()).hexdigest()
        return {"workflow_id":c.workflow_id,"trace_id":c.trace_id,"portfolio_id":c.portfolio_id,
            "status":status.value,"approval_required":c.approval_required,
            "approval_status":c.approval_status,"veto_reasons":c.veto_reasons,
            "agent_results":{n:r.to_dict() for n,r in c.prior_results.items()},
            "audit_events":c.audit_events,"audit_sha256":audit_hash,"execution_performed":False}
