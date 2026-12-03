from dataclasses import asdict, dataclass
from typing import Any

@dataclass(frozen=True)
class StressScenario:
    scenario_id: str
    name: str
    description: str
    asset_shocks: dict[str, float]
    severity: str = "HIGH"

@dataclass(frozen=True)
class StressFinding:
    code: str
    severity: str
    message: str
    evidence: dict[str, Any]

@dataclass
class StressReport:
    portfolio_id: str
    scenario_id: str
    scenario_name: str
    portfolio_value_inr: float
    estimated_loss_inr: float
    estimated_loss_pct: float
    stressed_value_inr: float
    largest_loss_contributor: str | None
    asset_loss_contributions_inr: dict[str, float]
    findings: list[StressFinding]
    status: str
    data_provenance: str = "UNSPECIFIED"
    execution_enabled: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
