
from pathlib import Path
import json

import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score

from wealthpilot.xai import (
    XAIExplainer,
    CounterfactualGenerator,
)


def main():
    print("=" * 65)
    print("WEALTHPILOT AI - DAY 07 XAI VALIDATION")
    print("=" * 65)

    # 1. Generate explicitly synthetic demonstration data.
    rng = np.random.default_rng(42)
    n = 600

    data = pd.DataFrame({
        "portfolio_volatility": rng.uniform(0.03, 0.30, n),
        "cash_ratio": rng.uniform(0.0, 0.40, n),
        "equity_drift": rng.uniform(0.0, 0.25, n),
    })

    data["risk_score"] = (
        0.55 * data["portfolio_volatility"]
        + 0.30 * data["equity_drift"]
        - 0.10 * data["cash_ratio"]
    )

    X = data.drop(columns=["risk_score"])
    y = data["risk_score"]

    # 2. Train a real predictive model.
    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=8,
        min_samples_leaf=3,
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X.iloc[:480], y.iloc[:480])

    predictions = model.predict(X.iloc[480:])

    print("\n[MODEL VALIDATION]")
    print("Model: RandomForestRegressor")
    print("Training records:", 480)
    print("Test records:", 120)
    print("MAE:", round(mean_absolute_error(y.iloc[480:], predictions), 6))
    print("R2:", round(r2_score(y.iloc[480:], predictions), 6))

    # 3. Select one observation to explain.
    background = X.iloc[:100].copy()
    instance = X.iloc[[500]].copy()

    engine = XAIExplainer(
        model=model,
        background=background,
        feature_names=list(X.columns),
    )

    results = {
        "project": "WealthPilot AI",
        "day": 7,
        "provenance": "synthetic_demo_data",
        "model": "RandomForestRegressor",
        "trade_execution_enabled": False,
        "investment_recommendation": False,
        "prediction": float(model.predict(instance)[0]),
        "explanations": {},
    }

    # 4. SHAP explanation.
    print("\n[SHAP EXPLANATION]")

    shap_result = engine.explain_shap(instance)

    results["explanations"]["shap"] = shap_result.to_dict()

    for feature, contribution in shap_result.contributions.items():
        print(f"{feature}: {contribution:.8f}")

    print("SHAP base value:", shap_result.base_value)

    # 5. LIME explanation.
    print("\n[LIME EXPLANATION]")

    lime_result = engine.explain_lime(
        instance,
        num_features=3,
        num_samples=2000,
        mode="regression",
    )

    results["explanations"]["lime"] = lime_result.to_dict()

    for feature, contribution in lime_result.contributions.items():
        print(f"{feature}: {contribution:.8f}")

    # 6. Counterfactual explanation.
    print("\n[COUNTERFACTUAL ANALYSIS]")

    current_prediction = float(model.predict(instance)[0])

    counterfactual_engine = CounterfactualGenerator(
        model,
        list(X.columns),
    )

    counterfactual_result = counterfactual_engine.generate(
        instance.iloc[0].to_dict(),
        target=current_prediction + 0.01,
        bounds={
            feature: (
                float(X[feature].min()),
                float(X[feature].max()),
            )
            for feature in X.columns
        },
        mutable_features=list(X.columns),
        steps=101,
    )

    results["counterfactual"] = counterfactual_result.to_dict()

    print("Found:", counterfactual_result.found)
    print("Original prediction:", current_prediction)
    print(
        "Counterfactual prediction:",
        counterfactual_result.counterfactual_prediction,
    )
    print("Feature changes:", counterfactual_result.changes)
    print("Message:", counterfactual_result.message)

    # 7. Save complete results.
    output_dir = Path("reports/day07")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "xai_demo.json"

    output_file.write_text(
        json.dumps(results, indent=4, default=float),
        encoding="utf-8",
    )

    print("\n[OUTPUT]")
    print("Saved:", output_file.resolve())
    print("\nDAY 07 XAI DEMONSTRATION COMPLETED")
    print("Data provenance: SYNTHETIC")
    print("Trade execution: DISABLED")


if __name__ == "__main__":
    main()
