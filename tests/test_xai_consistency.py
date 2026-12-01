
import numpy as np
import pandas as pd
import pytest

shap = pytest.importorskip("shap")

from sklearn.ensemble import RandomForestRegressor
from wealthpilot.xai.explainer import XAIExplainer


def test_shap_additivity_for_regression_model():
    rng = np.random.default_rng(42)

    X = pd.DataFrame({
        "volatility": rng.uniform(0.01, 0.3, 120),
        "cash_ratio": rng.uniform(0.0, 0.4, 120),
        "equity_drift": rng.uniform(0.0, 0.2, 120),
    })

    y = (
        0.55 * X["volatility"]
        - 0.10 * X["cash_ratio"]
        + 0.30 * X["equity_drift"]
    )

    model = RandomForestRegressor(
        n_estimators=60,
        max_depth=8,
        random_state=42,
    )

    model.fit(X, y)

    engine = XAIExplainer(
        model,
        X.iloc[:50],
        list(X.columns),
    )

    instance = X.iloc[[80]]

    result = engine.explain_shap(instance)

    reconstructed = (
        result.base_value
        + sum(result.contributions.values())
    )

    actual_prediction = float(model.predict(instance)[0])

    assert np.isclose(
        reconstructed,
        actual_prediction,
        atol=1e-5,
    )
