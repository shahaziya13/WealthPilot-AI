from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True)
class CompliancePolicy:
    # Illustrative internal controls, not statutory or legal limits.
    max_single_security_weight: float = 0.20
    max_trade_to_portfolio_value: float = 0.10
    require_risk_profile: bool = True
    require_tax_review_status: bool = True
    require_restricted_list_status: bool = True
    require_human_approval: bool = True
    allowed_trade_actions: tuple[str, ...] = ("BUY", "SELL", "HOLD")
    restricted_security_ids: frozenset[str] = frozenset()
    blocked_security_ids: frozenset[str] = frozenset()
    require_positive_portfolio_value: bool = True
    require_portfolio_id: bool = True

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "CompliancePolicy":
        return cls(
            max_single_security_weight=float(data.get("max_single_security_weight", .20)),
            max_trade_to_portfolio_value=float(data.get("max_trade_to_portfolio_value", .10)),
            require_risk_profile=bool(data.get("require_risk_profile", True)),
            require_tax_review_status=bool(data.get("require_tax_review_status", True)),
            require_restricted_list_status=bool(data.get("require_restricted_list_status", True)),
            require_human_approval=bool(data.get("require_human_approval", True)),
            allowed_trade_actions=tuple(str(x).upper() for x in data.get("allowed_trade_actions", ["BUY","SELL","HOLD"])),
            restricted_security_ids=frozenset(map(str, data.get("restricted_security_ids", []))),
            blocked_security_ids=frozenset(map(str, data.get("blocked_security_ids", []))),
            require_positive_portfolio_value=bool(data.get("require_positive_portfolio_value", True)),
            require_portfolio_id=bool(data.get("require_portfolio_id", True)),
        )
