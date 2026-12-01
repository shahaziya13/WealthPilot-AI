from datetime import datetime, timezone
from .base import BaseAgent
from .contracts import AgentStatus
class ComplianceOfficerAgent(BaseAgent):
    name="compliance_officer"
    def run(self,c):
        t=datetime.now(timezone.utc); d=c.payload.get("compliance_assessment",{})
        if not isinstance(d,dict) or not isinstance(d.get("violations",[]),list):
            return self.result(AgentStatus.FAILED,"Invalid compliance assessment.",errors=["Expected dictionary and list of violations."],started=t)
        violations=[str(x) for x in d.get("violations",[])]
        passed=bool(d.get("approved",False)) and bool(d.get("checks_complete",False)) and not violations
        return self.result(AgentStatus.SUCCESS if passed else AgentStatus.WARNING,
            "Compliance checks passed." if passed else "Compliance veto raised.",
            {"approved":passed,"veto":not passed,"checks_complete":bool(d.get("checks_complete",False)),
             "violations":violations,"policy_version":d.get("policy_version","unspecified")},
            warnings=[] if passed else ["Compliance approval missing or checks failed."],started=t)
