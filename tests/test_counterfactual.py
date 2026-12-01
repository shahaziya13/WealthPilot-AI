
import pytest
import pandas as pd

from wealthpilot.xai.counterfactual import CounterfactualGenerator


class TestModel:
    def predict(self, frame):
        return (
            2 * frame["risk_score"].to_numpy()
            + frame["cash_ratio"].to_numpy()
        )


def create_generator():
    return CounterfactualGenerator(
        TestModel(),
        ["risk_score", "cash_ratio"],
    )


def test_counterfactual_found():
    result = create_generator().generate(
        {"risk_score": 1.0, "cash_ratio": 0.0},
        target=3.0,
        bounds={
            "risk_score": (0.0, 3.0),
            "cash_ratio": (0.0, 1.0),
        },
        steps=41,
    )

    assert result.found
    assert result.counterfactual_prediction >= 3.0


def test_immutable_feature_unchanged():
    result = create_generator().generate(
        {"risk_score": 1.0, "cash_ratio": 0.0},
        target=3.0,
        bounds={"risk_score": (1.0, 3.0)},
        mutable_features=["risk_score"],
    )

    assert result.found
    assert result.counterfactual["cash_ratio"] == 0.0


def test_no_solution():
    result = create_generator().generate(
        {"risk_score": 0.0, "cash_ratio": 0.0},
        target=99.0,
        bounds={"risk_score": (0.0, 1.0)},
        mutable_features=["risk_score"],
    )

    assert not result.found
    assert result.counterfactual is None


def test_already_satisfies_target():
    result = create_generator().generate(
        {"risk_score": 2.0, "cash_ratio": 0.0},
        target=3.0,
        bounds={"risk_score": (0.0, 3.0)},
        mutable_features=["risk_score"],
    )

    assert result.found
    assert result.distance == 0.0


def test_invalid_bounds():
    with pytest.raises(ValueError):
        create_generator().generate(
            {"risk_score": 1.0, "cash_ratio": 0.0},
            target=3.0,
            bounds={},
            mutable_features=["risk_score"],
        )


def test_invalid_steps():
    with pytest.raises(ValueError):
        create_generator().generate(
            {"risk_score": 1.0, "cash_ratio": 0.0},
            target=3.0,
            bounds={"risk_score": (0.0, 3.0)},
            mutable_features=["risk_score"],
            steps=1,
        )


def test_invalid_feature_names():
    with pytest.raises(ValueError):
        create_generator().generate(
            {"risk_score": 1.0},
            target=3.0,
            bounds={},
        )


def test_invalid_direction():
    with pytest.raises(ValueError):
        create_generator().generate(
            {"risk_score": 1.0, "cash_ratio": 0.0},
            target=3.0,
            bounds={"risk_score": (0.0, 3.0)},
            mutable_features=["risk_score"],
            directions={"risk_score": "sideways"},
        )
