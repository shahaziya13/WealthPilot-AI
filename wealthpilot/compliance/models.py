from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

class ComplianceStatus(str, Enum):
    PASS = "PASS"
    REVIEW = "REVIEW"
    BLOCKED = "BLOCKED"

@dataclass(frozen=True)
class ComplianceFinding:
    code: str
    title: str
    severity: str
    status: str
    message: str
    evidence: dict[str, Any] = field(default_factory=dict)
    remediation: str = ""

@dataclass
class ComplianceReport:
    report_id: str
    portfolio_id: str
    status: ComplianceStatus
    findings: list[ComplianceFinding]
    checks_performed: int
    checks_passed: int
    checks_review: int
    checks_blocked: int
    execution_eligible: bool
    execution_enabled: bool = False
    data_provenance: str = "UNSPECIFIED"

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["status"] = self.status.value
        result["findings"] = [asdict(x) for x in self.findings]
        return result
