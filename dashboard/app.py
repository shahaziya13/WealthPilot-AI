from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.data_access import discover_data, find_column, numeric_series

st.set_page_config(
    page_title="WealthPilot AI | Portfolio Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.block-container {padding-top: 1.4rem; padding-bottom: 2rem;}
[data-testid="stMetric"] {background: rgba(120,120,120,.07); padding: 12px 14px; border-radius: 10px;}
.small-note {font-size: .85rem; opacity: .8;}
</style>
""", unsafe_allow_html=True)

st.title("WealthPilot AI")
st.caption("Autonomous Portfolio Rebalancing Intelligence · Read-only monitoring dashboard")

with st.sidebar:
    st.header("Workspace")
    root_text = st.text_input("Project data directory", value=str(ROOT))
    data_root = Path(root_text).expanduser()
    st.divider()
    st.caption("Data safety")
    st.info("Synthetic/demo data may be displayed. This dashboard does not connect to a broker, place orders, or execute trades.")
    if st.button("Refresh data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

@st.cache_data(show_spinner=False)
def get_data(root_string: str):
    return discover_data(Path(root_string))

data = get_data(str(data_root))
manifest = data["manifest"]
is_synthetic = bool(manifest.get("synthetic", True))
st.warning("SYNTHETIC DATA ENVIRONMENT — outputs are for engineering demonstration, not investment advice.", icon="⚠️")

tabs = st.tabs([
    "1 · Executive overview",
    "2 · Portfolio monitoring",
    "3 · Trigger queue",
    "4 · Optimisation & approval",
    "5 · Backtesting",
])

def metric_or_na(label: str, value, help_text: str | None = None):
    st.metric(label, value if value not in (None, "") else "Not available", help=help_text)

def show_source(path):
    st.caption(f"Source: `{path}`" if path else "Source: data/report not found in configured project directory")

with tabs[0]:
    st.subheader("Executive overview")
    p = data["portfolios"]
    drift = data["drift"]
    triggers = data["triggers"]
    portfolio_count = len(p) if not p.empty else manifest.get("portfolio_count", "—")
    aum = manifest.get("total_aum_inr", manifest.get("total_aum", None))
    if aum is None and not p.empty:
        aum_col = find_column(p, ["total_value", "portfolio_value", "market_value", "aum"])
        if aum_col:
            aum = pd.to_numeric(p[aum_col], errors="coerce").sum()
    breaches_col = find_column(drift, ["is_breach", "breach", "drift_breach", "threshold_breached"])
    breaches = int(drift[breaches_col].astype(str).str.lower().isin(["true", "1", "yes"]).sum()) if breaches_col else "—"
    c1, c2, c3, c4 = st.columns(4)
    with c1: metric_or_na("Portfolios", f"{portfolio_count:,}" if isinstance(portfolio_count, (int, float)) else portfolio_count)
    with c2: metric_or_na("Assets under management", f"₹{aum/1e9:,.2f}B" if isinstance(aum, (int, float)) else "—")
    with c3: metric_or_na("Drift records", f"{len(drift):,}" if not drift.empty else "—")
    with c4: metric_or_na("Trigger records", f"{len(triggers):,}" if not triggers.empty else "—")
    st.markdown("#### System data inventory")
    inventory = [
        ("Portfolio master", data["portfolios_path"], len(p)),
        ("Holdings", data["holdings_path"], len(data["holdings"])),
        ("Drift monitoring", data["drift_path"], len(drift)),
        ("Trigger queue/log", data["triggers_path"], len(triggers)),
        ("Backtest summary", data["backtest_path"], len(data["backtest"])),
        ("Approval demo", data["approval_path"], len(data["approval"])),
    ]
    st.dataframe(pd.DataFrame(inventory, columns=["Dataset", "Detected file", "Rows / fields"]), use_container_width=True, hide_index=True)
    st.caption(f"Manifest: {data['manifest_path'] or 'not found'} · Synthetic flag: {is_synthetic}")

with tabs[1]:
    st.subheader("Portfolio monitoring")
    drift = data["drift"]
    if drift.empty:
        st.info("No Day 2 drift output found. Run `python scripts\\run_drift_monitor.py` from the project root, then refresh.")
    else:
        show_source(data["drift_path"])
        search_col = find_column(drift, ["portfolio_id", "client_id", "account_id"])
        if search_col:
            search = st.text_input("Filter portfolio ID")
            if search:
                drift = drift[drift[search_col].astype(str).str.contains(search, case=False, na=False)]
        drift_col = find_column(drift, ["max_abs_drift", "max_drift", "sad", "rmsd"])
        if drift_col:
            vals = pd.to_numeric(drift[drift_col], errors="coerce").dropna()
            if not vals.empty:
                st.metric("Average selected drift metric", f"{vals.mean():.2%}")
                st.plotly_chart(px.histogram(drift, x=drift_col, nbins=40, title="Portfolio drift distribution"), use_container_width=True)
        st.dataframe(drift.head(1000), use_container_width=True, hide_index=True)
        st.caption("Table is limited to the first 1,000 matching records for browser performance.")
    asset = data["asset_drift"]
    if not asset.empty:
        st.markdown("#### Asset-class drift")
        show_source(data["asset_drift_path"])
        st.dataframe(asset.head(500), use_container_width=True, hide_index=True)

with tabs[2]:
    st.subheader("Trigger queue")
    triggers = data["triggers"]
    if triggers.empty:
        st.info("No Day 3 trigger queue found. Run `python scripts\\run_trigger_engine.py` and refresh.")
    else:
        show_source(data["triggers_path"])
        cols = st.columns(3)
        type_col = find_column(triggers, ["trigger_type", "type", "trigger"])
        status_col = find_column(triggers, ["status", "priority", "severity"])
        portfolio_col = find_column(triggers, ["portfolio_id", "client_id"])
        with cols[0]: st.metric("Trigger records", f"{len(triggers):,}")
        with cols[1]: st.metric("Trigger types", triggers[type_col].nunique() if type_col else "—")
        with cols[2]: st.metric("Portfolios affected", triggers[portfolio_col].nunique() if portfolio_col else "—")
        if type_col:
            st.plotly_chart(px.histogram(triggers, x=type_col, title="Triggers by type"), use_container_width=True)
        st.dataframe(triggers.head(1000), use_container_width=True, hide_index=True)
        st.caption("Triggers are review recommendations. No trade execution is performed.")

with tabs[3]:
    st.subheader("Optimisation & approval")
    st.markdown("#### Approval workflow snapshot")
    approval = data["approval"]
    if approval:
        show_source(data["approval_path"])
        keys = ["approval_status", "decision", "decision_by", "audit_chain_valid", "eligible_for_execution", "execution_enabled", "trade_execution_performed"]
        cols = st.columns(3)
        for i, key in enumerate(keys):
            if key in approval:
                with cols[i % 3]:
                    metric_or_na(key.replace("_", " ").title(), str(approval[key]))
        st.json(approval)
    else:
        st.info("No Day 9 approval demo report detected. Run `python scripts\\run_approval_demo.py` and refresh.")
    st.markdown("#### Optimisation report")
    st.info("The Day 4 optimiser is available as a service/tested module. A standard batch optimisation report is not currently detected by this dashboard. No recommendation is fabricated here.")
    st.caption("Approval status is informational. This dashboard cannot approve proposals or authorise execution.")

with tabs[4]:
    st.subheader("Backtesting & strategy evaluation")
    backtest = data["backtest"]
    if backtest.empty:
        st.info("No recognised Day 10 summary CSV found. Check `reports\\day10` and configure the matching filename in dashboard/data_access.py if your report uses a different name.")
    else:
        show_source(data["backtest_path"])
        st.dataframe(backtest, use_container_width=True, hide_index=True)
        strategy_col = find_column(backtest, ["strategy"])
        cagr_col = find_column(backtest, ["mean_cagr", "cagr"])
        if strategy_col and cagr_col:
            st.plotly_chart(px.bar(backtest, x=strategy_col, y=cagr_col, title="Mean CAGR by strategy", text_auto=".2%"), use_container_width=True)
        sharpe_col = find_column(backtest, ["mean_sharpe", "sharpe"])
        if strategy_col and sharpe_col:
            st.plotly_chart(px.bar(backtest, x=strategy_col, y=sharpe_col, title="Mean Sharpe ratio by strategy"), use_container_width=True)
        st.caption("Tax efficiency is not modelled in the current backtest. Results use synthetic data and are not forecasts.")
    st.markdown("#### Interpretation guardrails")
    st.write("- Historical/simulated backtest performance does not guarantee future results.")
    st.write("- Tax drag, security-level fills, and market impact must not be assumed to be zero.")
    st.write("- Constraint-breach counts depend on each benchmark strategy's rules; inspect the backtest report before interpretation.")

st.divider()
st.caption("WealthPilot AI · Day 11 dashboard · Read-only · Synthetic-data warning applies")
