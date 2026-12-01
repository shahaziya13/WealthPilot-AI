
import numpy as np
import pandas as pd
import pytest

from wealthpilot.xai.explainer import XAIExplainer


class TestModel:
    def predict(self, frame):
        return frame.sum(axis=1).to_numpy()


def test_rejects_invalid_model():
    with pytest.raises(TypeError):
        XAIExplainer(object(), pd.DataFrame({"a": [1.0]}))


def test_rejects_empty_background():
    with pytest.raises(ValueError):
        XAIExplainer(TestModel(), pd.DataFrame())


def test_rejects_non_finite_background():
    with pytest.raises(ValueError):
        XAIExplainer(
            TestModel(),
            pd.DataFrame({"a": [np.nan]}),
        )


def test_rejects_multiple_instance_rows():
    engine = XAIExplainer(
        TestModel(),
        pd.DataFrame({"a": [1.0, 2.0]}),
    )

    with pytest.raises(ValueError):
        engine.explain_shap(
            pd.DataFrame({"a": [1.0, 2.0]})
        )


def test_rejects_mismatched_columns():
    engine = XAIExplainer(
        TestModel(),
        pd.DataFrame({"a": [1.0, 2.0]}),
    )

    with pytest.raises(ValueError):
        engine.explain_lime(pd.DataFrame({"b": [1.0]}))
