from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _candidate_paths(root: Path, patterns: list[str]) -> list[Path]:
    found: list[Path] = []
    for pattern in patterns:
        found.extend(root.glob(pattern))
        found.extend(root.glob(f"**/{pattern}"))
    # stable unique paths, newest/shortest path first
    unique = list(dict.fromkeys(p for p in found if p.is_file()))
    return sorted(unique, key=lambda p: (len(p.parts), str(p).lower()))


def load_table(root: Path, patterns: list[str]) -> tuple[pd.DataFrame, str | None]:
    for path in _candidate_paths(root, patterns):
        try:
            suffix = path.suffix.lower()
            if suffix == ".parquet":
                return pd.read_parquet(path), str(path.relative_to(root))
            if suffix == ".csv":
                return pd.read_csv(path), str(path.relative_to(root))
            if suffix in {".json", ".jsonl"}:
                if suffix == ".jsonl":
                    return pd.read_json(path, lines=True), str(path.relative_to(root))
                payload = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(payload, list):
                    return pd.DataFrame(payload), str(path.relative_to(root))
                if isinstance(payload, dict):
                    for key in ("records", "data", "items", "results"):
                        if isinstance(payload.get(key), list):
                            return pd.DataFrame(payload[key]), str(path.relative_to(root))
                    return pd.json_normalize(payload), str(path.relative_to(root))
        except Exception:
            continue
    return pd.DataFrame(), None


def load_json(root: Path, patterns: list[str]) -> tuple[dict[str, Any], str | None]:
    for path in _candidate_paths(root, patterns):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(payload, dict):
                return payload, str(path.relative_to(root))
        except Exception:
            continue
    return {}, None


def first_existing(root: Path, patterns: list[str]) -> str | None:
    paths = _candidate_paths(root, patterns)
    return str(paths[0].relative_to(root)) if paths else None


def find_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    lookup = {str(c).lower().replace(" ", "_"): str(c) for c in df.columns}
    for candidate in candidates:
        key = candidate.lower().replace(" ", "_")
        if key in lookup:
            return lookup[key]
    return None


def numeric_series(df: pd.DataFrame, candidates: list[str]) -> pd.Series:
    col = find_column(df, candidates)
    if col is None:
        return pd.Series(dtype="float64")
    return pd.to_numeric(df[col], errors="coerce").dropna()


def discover_data(root: Path) -> dict[str, Any]:
    portfolios, portfolios_path = load_table(root, ["portfolios.parquet", "portfolios.csv"])
    holdings, holdings_path = load_table(root, ["holdings.parquet", "holdings.csv"])
    drift, drift_path = load_table(root, ["portfolio_drift.parquet", "portfolio_drift.csv"])
    asset_drift, asset_drift_path = load_table(root, ["asset_class_drift.parquet", "asset_class_drift.csv"])
    triggers, triggers_path = load_table(root, ["trigger_queue.csv", "trigger_log.csv", "triggers.csv"])
    backtest, backtest_path = load_table(root, ["strategy_summary.csv", "backtest_summary.csv", "backtest_results.csv"])
    approval, approval_path = load_json(root, ["approval_demo.json"])
    manifest, manifest_path = load_json(root, ["manifest.json"])

    # Backtest summary may be nested in JSON instead of CSV.
    if backtest.empty:
        backtest, backtest_path = load_table(root, ["strategy_metrics.csv", "metrics.csv"])

    return {
        "portfolios": portfolios, "portfolios_path": portfolios_path,
        "holdings": holdings, "holdings_path": holdings_path,
        "drift": drift, "drift_path": drift_path,
        "asset_drift": asset_drift, "asset_drift_path": asset_drift_path,
        "triggers": triggers, "triggers_path": triggers_path,
        "backtest": backtest, "backtest_path": backtest_path,
        "approval": approval, "approval_path": approval_path,
        "manifest": manifest, "manifest_path": manifest_path,
    }
