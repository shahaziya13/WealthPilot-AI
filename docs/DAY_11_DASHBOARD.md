# Day 11 — Executive Dashboard

## Delivered
A read-only Streamlit dashboard with five views:
1. Executive overview and detected data inventory.
2. Portfolio monitoring using Day 2 drift outputs.
3. Trigger queue using Day 3 trigger outputs.
4. Optimisation and approval snapshot using Day 9 approval demo output.
5. Backtesting using recognised Day 10 summary CSV outputs.

## Installation
From the project root in the activated virtual environment:

```powershell
python -m pip install -r requirements-dashboard.txt
```

## Run
```powershell
python -m streamlit run dashboard/app.py
```

The sidebar project data directory defaults to the project root. If running from elsewhere, enter the absolute path to the WealthPilot-AI folder and select Refresh data.

## Data discovery
The dashboard searches the project tree for known data/report filenames. It supports CSV, Parquet, JSON, and JSONL inputs where applicable. Missing outputs are shown as missing; the app does not fabricate metrics.

Recognised files include:
- `data/generated/manifest.json`
- `data/generated/portfolios.parquet`
- `data/generated/holdings.parquet`
- `reports/day02/portfolio_drift.parquet`
- `reports/day02/asset_class_drift.parquet`
- `reports/day03/trigger_queue.csv`
- `reports/day03/trigger_log.csv`
- `reports/day09/approval_demo.json`
- Day 10 strategy summary CSV files with common names (`strategy_summary.csv`, `backtest_summary.csv`, `backtest_results.csv`, `strategy_metrics.csv`, or `metrics.csv`).

If the Day 10 report filename differs, add its exact filename to the candidate list in `dashboard/data_access.py`.

## Safety and scope
- Read-only: no order placement, trade execution, approvals, or portfolio mutations.
- Synthetic-data provenance is displayed as a warning.
- Missing data is reported rather than replaced with invented values.
- The optimiser is not invoked from the dashboard; a standard optimiser batch report is not currently part of the dashboard contract.
- This dashboard is a development demonstration, not a production financial control surface.

## Validation
Run:
```powershell
python -m pytest tests\test_dashboard_data_access.py -v
python -m pytest -v
```

Manual smoke test:
1. Start Streamlit.
2. Confirm all five tabs render.
3. Confirm existing Day 2, Day 3, Day 9, and Day 10 outputs are discovered when present.
4. Confirm missing reports show clear guidance.
5. Confirm the synthetic-data warning is visible.
