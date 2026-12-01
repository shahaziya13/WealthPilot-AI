from datetime import datetime, timezone
from .base import BaseAgent
from .contracts import AgentStatus
class PortfolioAnalystAgent(BaseAgent):
    name="portfolio_analyst"
    def run(self,c):
        t=datetime.now(timezone.utc); d=c.payload.get("drift_result")
        if not isinstance(d,dict) or not all(k in d for k in ("drift_score","threshold","breached")):
            return self.result(AgentStatus.FAILED,"Drift input missing or incomplete.",
                errors=["Expected drift_result with drift_score, threshold and breached."],started=t)
        try: score=float(d["drift_score"]); threshold=float(d["threshold"])
        except (TypeError,ValueError):
            return self.result(AgentStatus.FAILED,"Invalid drift values.",errors=["Drift values must be numeric."],started=t)
        if score<0 or threshold<0:
            return self.result(AgentStatus.FAILED,"Negative drift values.",errors=["Drift cannot be negative."],started=t)
        return self.result(AgentStatus.SUCCESS,"Portfolio drift assessed.",
            {"drift_score":score,"threshold":threshold,"breached":bool(d["breached"]),
             "largest_drift_asset":d.get("largest_drift_asset"),"source":d.get("source","caller_supplied")},started=t)
