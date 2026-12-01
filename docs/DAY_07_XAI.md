
# Day 07 — Explainable AI

## Implemented capabilities

1. SHAP model-agnostic feature attribution.
2. LIME local tabular model explanations.
3. Bounded counterfactual search.
4. Input validation and error handling.
5. Human-review safety boundary.

## Architecture

The XAI module accepts a trained estimator and a numeric feature dataset.

SHAP estimates the contribution of each feature to a model prediction.

LIME builds a local interpretable approximation around an individual observation.

Counterfactual search identifies bounded changes to individual features that may satisfy a target prediction.

## Important limitations

These explain model predictions, not the internal mechanics of the CVXPY portfolio optimiser.

Counterfactual candidates are not executable trades. They require independent portfolio, tax, liquidity and compliance validation.

The initial counterfactual implementation searches one feature at a time. It may not discover solutions requiring multiple simultaneous feature changes.

The demonstration data must be labelled synthetic and must not be represented as actual market performance.

## Testing

Run:

```powershell
python -m pytest tests\test_counterfactual.py tests\test_xai_validation.py -v
python -m pytest -v
```
