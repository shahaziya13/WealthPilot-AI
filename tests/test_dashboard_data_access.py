import json
from pathlib import Path

import pandas as pd

from dashboard.data_access import load_table, load_json, find_column, numeric_series, discover_data


def test_load_csv_table(tmp_path):
    pd.DataFrame({"portfolio_id": ["P1"], "value": [100]}).to_csv(tmp_path / "sample.csv", index=False)
    frame, source = load_table(tmp_path, ["sample.csv"])
    assert len(frame) == 1
    assert source == "sample.csv"


def test_load_json_records(tmp_path):
    (tmp_path / "approval.json").write_text(json.dumps({"records": [{"decision": "approve"}]}), encoding="utf-8")
    frame, source = load_table(tmp_path, ["approval.json"])
    assert frame.iloc[0]["decision"] == "approve"
    assert source == "approval.json"


def test_load_json_object(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps({"synthetic": True}), encoding="utf-8")
    payload, source = load_json(tmp_path, ["manifest.json"])
    assert payload["synthetic"] is True
    assert source == "manifest.json"


def test_find_column_is_case_and_space_tolerant():
    frame = pd.DataFrame({"Portfolio ID": ["P1"]})
    assert find_column(frame, ["portfolio_id"]) == "Portfolio ID"


def test_numeric_series_coerces_invalid_values():
    frame = pd.DataFrame({"drift": ["0.1", "bad", "0.2"]})
    result = numeric_series(frame, ["drift"])
    assert result.tolist() == [0.1, 0.2]


def test_discover_data_returns_empty_safe_structure(tmp_path):
    result = discover_data(tmp_path)
    assert result["portfolios"].empty
    assert result["triggers"].empty
    assert result["manifest"] == {}
