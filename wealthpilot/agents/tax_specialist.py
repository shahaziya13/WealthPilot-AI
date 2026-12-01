from datetime import datetime, timezone
from .base import BaseAgent
from .contracts import AgentStatus
class TaxSpecialistAgent(BaseAgent):
    name="tax_specialist"
    def run(self,c):
        t=datetime.now(timezone.utc); d=c.payload.get("tax_assessment",{})
        if not isinstance(d,dict):
            return self.result(AgentStatus.FAILED,"Invalid tax assessment.",errors=["tax_assessment must be a dictionary."],started=t)
        tax=d.get("estimated_tax")
        if tax is not None:
            try:
                tax=float(tax)
                if tax<0: raise ValueError
            except (ValueError,TypeError):
                return self.result(AgentStatus.FAILED,"Invalid tax estimate.",errors=["estimated_tax must be non-negative."],started=t)
        return self.result(AgentStatus.SUCCESS,"Tax impact recorded.",
            {"estimated_tax":tax,"method":d.get("method","unspecified"),
             "lot_selection_summary":d.get("lot_selection_summary"),
             "assumptions":d.get("assumptions",[]),
             "requires_tax_review":bool(d.get("requires_tax_review",True))},
            warnings=["Tax estimate requires investor-specific validation."],started=t)
