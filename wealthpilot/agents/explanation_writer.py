from datetime import datetime, timezone
from .base import BaseAgent
from .contracts import AgentStatus
class ExplanationWriterAgent(BaseAgent):
    name="explanation_writer"
    def run(self,c):
        t=datetime.now(timezone.utc)
        summaries=[{"agent":n,"status":r.status.value,"summary":r.summary,
                    "warnings":r.warnings,"errors":r.errors} for n,r in c.prior_results.items()]
        msg=f"Portfolio {c.portfolio_id} workflow triggered by {c.triggered_by}. {len(summaries)} specialist assessments recorded. No trade executed."
        if c.veto_reasons: msg += " Workflow blocked: "+"; ".join(c.veto_reasons)
        return self.result(AgentStatus.SUCCESS,"Human-readable explanation generated.",
            {"explanation":msg,"assessment_summary":summaries,
             "human_approval_required":True,"execution_performed":False},started=t)
