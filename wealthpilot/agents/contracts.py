from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

def now():
    return datetime.now(timezone.utc)

class AgentStatus(str, Enum):
    SUCCESS="success"; WARNING="warning"; FAILED="failed"; TIMED_OUT="timed_out"

class WorkflowStatus(str, Enum):
    COMPLETED="completed"; AWAITING_APPROVAL="awaiting_approval"
    REJECTED="rejected"; FAILED="failed"; BLOCKED="blocked"

@dataclass
class AgentResult:
    agent_name: str
    status: AgentStatus
    summary: str
    data: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    attempts: int = 1
    started_at: datetime = field(default_factory=now)
    finished_at: datetime = field(default_factory=now)
    def to_dict(self):
        return {"agent_name":self.agent_name,"status":self.status.value,
                "summary":self.summary,"data":self.data,"warnings":self.warnings,
                "errors":self.errors,"attempts":self.attempts,
                "started_at":self.started_at.isoformat(),
                "finished_at":self.finished_at.isoformat()}

@dataclass
class WorkflowContext:
    portfolio_id: str
    triggered_by: str
    payload: dict[str, Any]
    workflow_id: str = field(default_factory=lambda:str(uuid4()))
    trace_id: str = field(default_factory=lambda:str(uuid4()))
    prior_results: dict[str, AgentResult] = field(default_factory=dict)
    approval_required: bool = True
    approval_status: str = "pending"
    veto_reasons: list[str] = field(default_factory=list)
    audit_events: list[dict] = field(default_factory=list)
    def audit(self, event, actor, details):
        self.audit_events.append({"timestamp":now().isoformat(),"event_type":event,
            "actor":actor,"workflow_id":self.workflow_id,"trace_id":self.trace_id,
            "portfolio_id":self.portfolio_id,"details":details})
