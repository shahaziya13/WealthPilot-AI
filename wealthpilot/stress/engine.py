import math
from collections.abc import Mapping

from .models import StressFinding, StressReport, StressScenario

REQUIRED_ASSET_CLASSES = (
    "indian_equity",
    "international_equity",
    "indian_fixed_income",
    "international_fixed_income",
    "alternatives",
    "cash",
)

class StressTestEngine:
    """Deterministic portfolio shock engine; estimates scenario P&L, not VaR."""
    def __init__(self, review_loss_pct: float = 0.10, critical_loss_pct: float = 0.20):
        if not (0 <= review_loss_pct < critical_loss_pct <= 1):
            raise ValueError("Require 0 <= review_loss_pct < critical_loss_pct <= 1")
        self.review_loss_pct = float(review_loss_pct)
        self.critical_loss_pct = float(critical_loss_pct)

    @staticmethod
    def _finite_number(value, field: str) -> float:
        try:
            result = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{field} must be a finite number") from None
        if not math.isfinite(result):
            raise ValueError(f"{field} must be a finite number")
        return result

    def evaluate(
        self,
        portfolio: Mapping,
        weights: Mapping[str, float],
        scenario: StressScenario,
        data_provenance: str = "UNSPECIFIED",
    ) -> StressReport:
        if not isinstance(portfolio, Mapping) or not isinstance(weights, Mapping):
            raise TypeError("portfolio and weights must be mappings")
        portfolio_id = str(portfolio.get("portfolio_id", "")).strip()
        if not portfolio_id:
            raise ValueError("portfolio.portfolio_id is required")
        value = self._finite_number(portfolio.get("market_value_inr"), "market_value_inr")
        if value <= 0:
            raise ValueError("market_value_inr must be greater than zero")

        missing = [asset for asset in REQUIRED_ASSET_CLASSES if asset not in weights]
        if missing:
            raise ValueError(f"Missing asset weights: {', '.join(missing)}")
        clean_weights = {
            asset: self._finite_number(weights[asset], f"weight[{asset}]")
            for asset in REQUIRED_ASSET_CLASSES
        }
        if any(w < 0 or w > 1 for w in clean_weights.values()):
            raise ValueError("Asset weights must be between 0 and 1")
        total_weight = sum(clean_weights.values())
        if not math.isclose(total_weight, 1.0, rel_tol=0, abs_tol=1e-6):
            raise ValueError(f"Asset weights must sum to 1.0; received {total_weight:.8f}")

        missing_shocks = [asset for asset in REQUIRED_ASSET_CLASSES if asset not in scenario.asset_shocks]
        if missing_shocks:
            raise ValueError(f"Scenario missing shocks: {', '.join(missing_shocks)}")
        shocks = {
            asset: self._finite_number(scenario.asset_shocks[asset], f"shock[{asset}]")
            for asset in REQUIRED_ASSET_CLASSES
        }
        if any(shock < -1 or shock > 1 for shock in shocks.values()):
            raise ValueError("Asset shocks must be between -1 and 1")

        contributions = {
            asset: value * clean_weights[asset] * shocks[asset]
            for asset in REQUIRED_ASSET_CLASSES
        }
        pnl = sum(contributions.values())
        loss = max(0.0, -pnl)
        loss_pct = loss / value
        stressed_value = value + pnl
        largest = min(contributions, key=contributions.get)
        findings = []
        if loss_pct >= self.critical_loss_pct:
            status = "CRITICAL"
            findings.append(StressFinding(
                "CRITICAL_STRESS_LOSS", "CRITICAL",
                "Scenario loss exceeds the configured critical review threshold.",
                {"loss_pct": loss_pct, "threshold": self.critical_loss_pct},
            ))
        elif loss_pct >= self.review_loss_pct:
            status = "REVIEW"
            findings.append(StressFinding(
                "STRESS_LOSS_REVIEW", "HIGH",
                "Scenario loss exceeds the configured review threshold.",
                {"loss_pct": loss_pct, "threshold": self.review_loss_pct},
            ))
        else:
            status = "WITHIN_THRESHOLD"
            findings.append(StressFinding(
                "STRESS_LOSS_WITHIN_THRESHOLD", "INFO",
                "Scenario loss is below the configured review threshold.",
                {"loss_pct": loss_pct, "threshold": self.review_loss_pct},
            ))
        if stressed_value < 0:
            raise ArithmeticError("Stressed portfolio value cannot be negative")
        return StressReport(
            portfolio_id=portfolio_id,
            scenario_id=scenario.scenario_id,
            scenario_name=scenario.name,
            portfolio_value_inr=value,
            estimated_loss_inr=loss,
            estimated_loss_pct=loss_pct,
            stressed_value_inr=stressed_value,
            largest_loss_contributor=largest,
            asset_loss_contributions_inr=contributions,
            findings=findings,
            status=status,
            data_provenance=str(data_provenance).upper(),
            execution_enabled=False,
        )

    def evaluate_many(self, portfolio, weights, scenarios, data_provenance="UNSPECIFIED"):
        return [
            self.evaluate(portfolio, weights, scenario, data_provenance)
            for scenario in scenarios
        ]
