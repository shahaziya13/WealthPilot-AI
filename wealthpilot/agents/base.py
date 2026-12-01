from abc import ABC, abstractmethod
from datetime import datetime, timezone
from .contracts import AgentResult

class BaseAgent(ABC):
    name="base"
    @abstractmethod
    def run(self, context): ...
    def result(self, status, summary, data=None, warnings=None, errors=None, started=None):
        return AgentResult(self.name,status,summary,data or {},warnings or [],errors or [],
            started_at=started or datetime.now(timezone.utc),
            finished_at=datetime.now(timezone.utc))
