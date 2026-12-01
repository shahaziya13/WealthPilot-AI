
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

import numpy as np
import pandas as pd


@dataclass
class CounterfactualResult:
    found: bool
    original_prediction: float
    counterfactual_prediction: float | None
    original: dict
    counterfactual: dict | None
    changes: dict
    distance: float | None
    message: str

    def to_dict(self):
        return {
            "found": self.found,
            "original_prediction": self.original_prediction,
            "counterfactual_prediction": self.counterfactual_prediction,
            "original": self.original,
            "counterfactual": self.counterfactual,
            "changes": self.changes,
            "distance": self.distance,
            "message": self.message,
        }


class CounterfactualGenerator:

    def __init__(self, model: Any, feature_names: Sequence[str]):
        if not hasattr(model, "predict"):
            raise TypeError("Model must implement predict().")

        self.model = model
        self.feature_names = list(feature_names)

        if not self.feature_names:
            raise ValueError("Feature names cannot be empty.")

        if len(set(self.feature_names)) != len(self.feature_names):
            raise ValueError("Feature names must be unique.")

    def generate(
        self,
        instance: Mapping[str, float],
        target: float | Callable[[float], bool],
        bounds: Mapping[str, tuple[float, float]],
        mutable_features: Sequence[str] | None = None,
        directions: Mapping[str, str] | None = None,
        steps: int = 41,
    ) -> CounterfactualResult:

        if set(instance) != set(self.feature_names):
            raise ValueError("Instance must contain exactly the model features.")

        if steps < 2:
            raise ValueError("steps must be at least 2.")

        original = {
            feature: float(instance[feature])
            for feature in self.feature_names
        }

        if not np.isfinite(list(original.values())).all():
            raise ValueError("Instance contains non-finite values.")

        mutable = list(
            mutable_features if mutable_features is not None
            else self.feature_names
        )

        if not mutable or any(f not in self.feature_names for f in mutable):
            raise ValueError("Invalid mutable feature list.")

        if set(bounds) != set(mutable):
            raise ValueError("Every mutable feature needs explicit bounds.")

        directions = directions or {}

        def predict(values):
            frame = pd.DataFrame(
                [[values[f] for f in self.feature_names]],
                columns=self.feature_names,
            )
            return float(np.asarray(self.model.predict(frame)).reshape(-1)[0])

        original_prediction = predict(original)

        if callable(target):
            meets_target = target
        else:
            meets_target = lambda prediction: prediction >= float(target)

        if meets_target(original_prediction):
            return CounterfactualResult(
                True, original_prediction, original_prediction,
                original, original.copy(), {}, 0.0,
                "Original instance already satisfies the target.",
            )

        candidates = []

        for feature in mutable:
            low, high = bounds[feature]

            if not np.isfinite([low, high]).all() or low > high:
                raise ValueError(f"Invalid bounds for {feature}.")

            direction = directions.get(feature, "any")

            if direction not in ("any", "increase", "decrease"):
                raise ValueError(f"Invalid direction for {feature}.")

            if direction == "increase":
                low = max(low, original[feature])
            elif direction == "decrease":
                high = min(high, original[feature])

            if low > high:
                continue

            scale = max(high - low, 1e-12)

            for value in np.linspace(low, high, steps):
                candidate = dict(original)
                candidate[feature] = float(value)

                prediction = predict(candidate)

                if meets_target(prediction):
                    distance = (
                        abs(value - original[feature]) / scale
                    )
                    candidates.append(
                        (distance, feature, candidate, prediction)
                    )

        if not candidates:
            return CounterfactualResult(
                False,
                original_prediction,
                None,
                original,
                None,
                {},
                None,
                "No single-feature counterfactual found within bounds.",
            )

        distance, feature, best, prediction = min(
            candidates,
            key=lambda item: (item[0], item[1]),
        )

        changes = {
            name: best[name] - original[name]
            for name in mutable
            if abs(best[name] - original[name]) > 1e-12
        }

        return CounterfactualResult(
            True,
            original_prediction,
            prediction,
            original,
            best,
            changes,
            float(distance),
            "Candidate found. Validate all domain constraints and obtain human approval.",
        )
