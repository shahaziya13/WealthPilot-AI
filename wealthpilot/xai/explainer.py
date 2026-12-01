
from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np
import pandas as pd


@dataclass
class ExplanationResult:
    method: str
    prediction: Any
    contributions: dict[str, float]
    base_value: float | None = None
    metadata: dict | None = None

    def to_dict(self):
        prediction = self.prediction
        if hasattr(prediction, "tolist"):
            prediction = prediction.tolist()

        return {
            "method": self.method,
            "prediction": prediction,
            "contributions": self.contributions,
            "base_value": self.base_value,
            "metadata": self.metadata or {},
        }


class XAIExplainer:

    def __init__(
        self,
        model: Any,
        background: pd.DataFrame,
        feature_names: Sequence[str] | None = None,
    ):
        if not hasattr(model, "predict"):
            raise TypeError("Model must implement predict().")

        if not isinstance(background, pd.DataFrame) or background.empty:
            raise ValueError("Background dataset cannot be empty.")

        if not all(
            pd.api.types.is_numeric_dtype(dtype)
            for dtype in background.dtypes
        ):
            raise TypeError("All background features must be numeric.")

        if not np.isfinite(background.to_numpy(dtype=float)).all():
            raise ValueError("Background contains non-finite values.")

        self.model = model
        self.background = background.copy()
        self.feature_names = list(feature_names or background.columns)

        if len(self.feature_names) != background.shape[1]:
            raise ValueError("Feature-name count does not match dataset.")

    def _validate_instance(self, instance):
        if not isinstance(instance, pd.DataFrame):
            raise TypeError("Instance must be a pandas DataFrame.")

        if len(instance) != 1:
            raise ValueError("Exactly one observation is required.")

        if list(instance.columns) != list(self.background.columns):
            raise ValueError("Instance columns must match background columns.")

        if not np.isfinite(instance.to_numpy(dtype=float)).all():
            raise ValueError("Instance contains non-finite values.")

        return instance.copy()

    def explain_shap(self, instance, max_evals="auto"):
        row = self._validate_instance(instance)

        try:
            import shap
        except ImportError as exc:
            raise ImportError(
                "SHAP is not installed. Run: pip install shap"
            ) from exc

        explainer = shap.Explainer(
            self.model.predict,
            self.background,
            feature_names=self.feature_names,
        )

        if max_evals == "auto":
            explanation = explainer(row)
        else:
            explanation = explainer(row, max_evals=int(max_evals))

        values = np.asarray(explanation.values)

        if values.ndim == 3:
            values = values[0, :, 0]
        elif values.ndim == 2:
            values = values[0]

        base = np.asarray(explanation.base_values).reshape(-1)[0]
        prediction = self.model.predict(row)[0]

        contributions = {
            name: float(value)
            for name, value in zip(self.feature_names, values)
        }

        return ExplanationResult(
            method="SHAP",
            prediction=prediction,
            contributions=contributions,
            base_value=float(base),
            metadata={
                "explainer": "shap.Explainer",
                "model_output": "predict",
            },
        )

    def explain_lime(
        self,
        instance,
        num_features=None,
        num_samples=5000,
        mode="regression",
    ):
        row = self._validate_instance(instance)

        try:
            from lime.lime_tabular import LimeTabularExplainer
        except ImportError as exc:
            raise ImportError(
                "LIME is not installed. Run: pip install lime"
            ) from exc

        if mode not in ("regression", "classification"):
            raise ValueError("Invalid LIME mode.")

        if mode == "classification" and not hasattr(
            self.model, "predict_proba"
        ):
            raise TypeError(
                "Classification mode requires predict_proba()."
            )

        lime_explainer = LimeTabularExplainer(
            training_data=self.background.to_numpy(dtype=float),
            feature_names=self.feature_names,
            mode=mode,
            discretize_continuous=False,
            random_state=42,
        )

        # Preserve feature names when calling sklearn models.
        def predict_function(values):
            frame = pd.DataFrame(
                values,
                columns=self.background.columns,
            )

            if mode == "regression":
                return self.model.predict(frame)

            return self.model.predict_proba(frame)

        explanation = lime_explainer.explain_instance(
            row.iloc[0].to_numpy(dtype=float),
            predict_function,
            num_features=num_features or len(self.feature_names),
            num_samples=num_samples,
        )

        label = (
            int(np.argmax(self.model.predict_proba(row)[0]))
            if mode == "classification"
            else 0
        )

        pairs = explanation.as_list(label=label)

        contributions = {
            str(feature): float(weight)
            for feature, weight in pairs
        }

        prediction = (
            self.model.predict(row)[0]
            if mode == "regression"
            else self.model.predict_proba(row)[0].tolist()
        )

        return ExplanationResult(
            method="LIME",
            prediction=prediction,
            contributions=contributions,
            metadata={
                "mode": mode,
                "num_samples": num_samples,
                "random_state": 42,
            },
        )
