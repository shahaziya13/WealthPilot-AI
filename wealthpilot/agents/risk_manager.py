from datetime import datetime, timezone
from .base import BaseAgent
from .contracts import AgentStatus
class RiskManagerAgent(BaseAgent):
    name="risk_manager"
    def run(self,c):
        t=datetime.now(timezone.utc); d=c.payload.get("risk_assessment",{})
        if not isinstance(d,dict) or not isinstance(d.get("violations",[]),list):
            return self.result(AgentStatus.FAILED,"Invalid risk assessment.",errors=["risk_assessment and violations must be dictionaries/list."],started=t)
        violations=[str(x) for x in d.get("violations",[])]
        veto=bool(violations) or not bool(d.get("approved",False))
        return self.result(AgentStatus.WARNING if veto else AgentStatus.SUCCESS,
            "Risk veto raised." if veto else "Risk checks passed.",
            {"risk_level":d.get("risk_level","not_assessed"),"approved":not veto,
             "veto":veto,"violations":violations,"checks_performed":d.get("checks_performed",[])},
            warnings=["Risk manager veto."] if veto else [],started=t)
