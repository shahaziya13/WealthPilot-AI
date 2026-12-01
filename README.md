# WealthPilot AI – Autonomous Portfolio Rebalancing Agent

**An AI-powered, multi-agent portfolio rebalancing and investment decision-support system.**

WealthPilot AI is an intelligent portfolio management project designed to monitor portfolio drift, identify rebalancing opportunities, optimise asset allocation, estimate tax and liquidity implications, generate explainable recommendations, and coordinate specialised AI agents under human supervision.

The system focuses on risk-aware portfolio management, constraint-based optimisation, transparent decision-making, auditability, and controlled approval workflows.

> **Project status:** Days 1–9 implemented. Day 9 – Human-in-the-Loop Approval and Oversight – currently under development and testing.

---

## 1. Project Objectives

The project explores how autonomous AI agents and quantitative optimisation techniques can support large-scale portfolio management.

Key objectives:

- Monitor portfolio allocation and identify deviations from target allocations.
- Detect threshold-based, calendar-based, and event-driven rebalancing triggers.
- Generate constraint-aware portfolio rebalancing recommendations.
- Estimate capital gains and transaction-related costs.
- Evaluate liquidity and execution impact.
- Generate explanations for clients, financial advisors, and compliance teams.
- Apply explainable AI techniques to improve transparency.
- Coordinate specialised agents through a structured orchestration workflow.
- Maintain human oversight and auditable decision-making.

## 2. System Scale and Data Foundation

The initial synthetic data foundation is designed around the following scale:

| Parameter | Dataset scale |
|---|---:|
| Assets under management | ₹25,000 crore |
| Client portfolios | 50,000 |
| Securities | 600 |
| Market history | 252 trading days |
| Market price records | 151,200 |
| Holdings records | 1,201,583 |
| Tax lot records | 1,201,583 |

**Data provenance:** The initial datasets are synthetically generated for development, testing, and demonstration. They are not live client data or verified historical market data.

## 3. Core Features

### Portfolio Monitoring
- Target versus actual asset allocation comparison.
- Asset-class drift calculation.
- Sum of Absolute Differences (SAD).
- Root Mean Square Deviation (RMSD).
- Maximum allocation deviation.
- Covariance-based tracking error.
- Risk-category-specific drift thresholds.
- Priority-based portfolio breach identification.

### Intelligent Trigger Engine
- Threshold-based triggers.
- Calendar-based triggers.
- Event-driven triggers.
- Trigger deduplication.
- Cooldown management.
- Priority-based trigger queue.
- Human-review requirements.

### Portfolio Optimisation
- Mean-variance optimisation using CVXPY.
- Expected return and portfolio risk evaluation.
- Long-only investment constraints.
- Asset allocation minimum and maximum limits.
- Maximum portfolio turnover.
- Per-asset trade limits.
- Liquidity constraints.
- Transaction cost estimation.

The current optimiser operates at the asset-class level.

### Tax and Liquidity Intelligence
- Tax-lot selection.
- Capital gains estimation.
- Liquidity evaluation.
- Market impact estimation.
- Phased trade planning.

Tax calculations are simplified estimates and require validation against applicable Indian tax rules and individual investor circumstances.

### Explainability Engine
Generates evidence-based explanations for three audiences:

- **Client:** Understandable explanation of portfolio recommendations.
- **Advisor:** Detailed reasoning behind proposed actions.
- **Compliance:** Supporting evidence and decision records.

### Explainable AI (XAI)
- SHAP-based feature attribution.
- LIME-based local explanations.
- Counterfactual analysis.
- Feature contribution visualisations.
- Input validation and explanation reporting.

Counterfactual results require domain validation and human review.

### Multi-Agent Orchestration

The architecture contains six logical agent roles:

1. **Orchestrator Agent** – Coordinates the workflow.
2. **Portfolio Analyst Agent** – Evaluates portfolio information.
3. **Risk Manager Agent** – Reviews portfolio risk and constraints.
4. **Tax Specialist Agent** – Evaluates tax-related implications.
5. **Compliance Officer Agent** – Checks compliance conditions and can veto a workflow.
6. **Explanation Writer Agent** – Produces human-readable explanations.

The current orchestration implementation uses structured inputs and deterministic agent workflows. Full integration with every previously developed service is an ongoing architectural task.

### Human-in-the-Loop Approval – Day 9

The approval module is being developed to introduce controlled human decision-making.

Planned capabilities:

- Advisor approval and rejection.
- Requests for proposal changes.
- Compliance override with mandatory justification.
- Role-based permissions.
- Approval expiry checks.
- Hash-linked audit history.
- Proposal integrity verification.
- Execution eligibility checks.

Approval is separate from trade execution. No live orders are placed.

## 4. Technology Stack

| Category | Technologies |
|---|---|
| Programming language | Python |
| Data processing | Pandas, NumPy |
| Mathematical optimisation | CVXPY, SciPy |
| Machine learning | Scikit-learn |
| Explainable AI | SHAP, LIME |
| Visualisation | Plotly, Matplotlib |
| Testing | Pytest, pytest-cov |
| Configuration | YAML |
| Data storage | Parquet, JSON, JSONL |
| Version control | Git and GitHub |

## 5. Project Architecture

```text
WealthPilot-AI/
│
├── config/
│   ├── drift_monitoring.yaml
│   ├── trigger_engine.yaml
│   ├── optimization.yaml
│   ├── tax_rules_india.yaml
│   ├── liquidity.yaml
│   ├── explainability.yaml
│   ├── xai.yaml
│   ├── agent_orchestration.yaml
│   └── approval_workflow.yaml
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── events/
│
├── docs/
│
├── reports/
│
├── scripts/
│
├── tests/
│
├── wealthpilot/
│   ├── agents/
│   ├── approval/
│   ├── explainability/
│   ├── monitoring/
│   ├── optimization/
│   ├── tax/
│   ├── triggers/
│   └── xai/
│
├── requirements.txt
├── README.md
└── .gitignore
```

*The directory tree represents the main project modules; individual files and additional folders may vary as development progresses.*

## 6. Installation and Setup

### Prerequisites
- Python 3.12 or compatible version.
- Git.
- Windows, Linux, or macOS.

### Clone the repository

```bash
git clone https://github.com/shahaziya13/WealthPilot-AI.git
cd WealthPilot-AI
```

### Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 7. Running the Project

Run individual development demonstrations from the project root.

```powershell
python scripts/run_drift_monitor.py
```

```powershell
python scripts/run_trigger_engine.py
```

```powershell
python scripts/run_explainability_demo.py
```

```powershell
python scripts/run_xai_demo.py
```

```powershell
python scripts/run_agent_orchestration.py
```

The Day 9 approval demonstration will be available after its implementation and tests are verified:

```powershell
python scripts/run_approval_demo.py
```

Some demonstrations use synthetic data or illustrative inputs.

## 8. Testing

Run the complete test suite:

```powershell
python -m pytest -v
```

Generate coverage reports:

```powershell
python -m pytest --cov=wealthpilot --cov-report=term-missing
```

Testing is performed incrementally as project modules are developed.

## 9. Development Roadmap

| Day | Development milestone | Status |
|---|---|---|
| 01 | Enterprise Data Foundation | Completed |
| 02 | Portfolio Drift Monitoring | Completed |
| 03 | Intelligent Trigger Engine | Completed |
| 04 | Constraint-Aware Portfolio Optimisation | Completed |
| 05 | Tax and Liquidity Intelligence | Completed |
| 06 | Explainability Engine | Completed |
| 07 | Explainable AI and Counterfactual Analysis | Completed |
| 08 | Multi-Agent Orchestration | Completed |
| 09 | Human-in-the-Loop Approval and Oversight | Completed |
| 10 | Backtesting and Strategy Evaluation | Planned |
| 11 | Interactive Portfolio Dashboard | Planned |
| 12 | Compliance Intelligence | Planned |
| 13 | Stress Testing and Resilience | Planned |
| 14 | Documentation and Quality Assurance | Planned |
| 15 | Final Integration and Demonstration | Planned |

## 10. Safety and Limitations

- The project uses synthetic datasets for its initial development and demonstrations.
- Portfolio recommendations are decision-support outputs, not guaranteed investment outcomes.
- Tax estimates are illustrative and require professional validation.
- The current multi-agent workflow is structured and deterministic, not unrestricted autonomous trading.
- Approval records do not constitute trade orders.
- No live brokerage integration or live trade execution is enabled.
- Production deployment would require authenticated identity management, secure persistent storage, transactional processing, monitoring, and additional security controls.

## 11. Future Enhancements

- Integration of historical market datasets.
- Security-level portfolio optimisation.
- Advanced tax-aware optimisation.
- Persistent database-backed approval workflows.
- Production-grade identity and access management.
- Interactive portfolio analytics dashboard.
- Comprehensive strategy backtesting.
- Stress testing across different market scenarios.
- Integration with approved execution infrastructure, subject to appropriate human controls.

## 12. Author and Repository

**GitHub Repository:**
https://github.com/shahaziya13/WealthPilot-AI

**Project:** WealthPilot AI – Autonomous Portfolio Rebalancing Agent

**Development:** 15-Day Agentic AI Project

---

*Built as an AI-driven portfolio management and decision-support system, with an emphasis on quantitative analysis, explainability, multi-agent coordination, and responsible human oversight.*
