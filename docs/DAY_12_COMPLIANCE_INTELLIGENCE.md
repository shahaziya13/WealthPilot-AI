# Day 12 — Compliance Intelligence

## Delivered
- Deterministic PASS / REVIEW / BLOCKED policy engine.
- Fail-closed checks for portfolio identity and valuation, permitted trade action and notional, security identity and restricted-list screening, risk profile presence, concentration, tax-review status, and human approval.
- Configurable blocked/restricted security identifiers.
- Structured findings with severity, evidence, and remediation.
- Deterministic SHA-256-derived report ID.
- Synthetic demo report and automated tests.

## Run
```powershell
python -m pytest tests\test_compliance_engine.py -v
python scripts\run_compliance_demo.py
```

## Scope and limitations
- YAML values are illustrative internal controls, not SEBI rules, statutory limits, or legal/tax advice.
- This is not a complete Indian regulatory rulebook and does not determine legal compliance.
- Security lists are supplied by configuration. The engine does not fetch or verify live lists; callers must only set `restricted_list_checked=True` after approved screening.
- Tax review is an explicit status gate, not tax computation or legal interpretation.
- Risk-profile validation checks presence only; it does not perform full client suitability assessment.
- The engine validates one proposal at a time and is not fully integrated with Day 8 orchestration, Day 9 approval storage, or an OMS.
- `execution_eligible` is a compliance outcome only. `execution_enabled` is always false. No trades are executed.
- Demo and test inputs are synthetic.

## Status semantics
- BLOCKED: at least one mandatory check failed.
- REVIEW: no blocking failure, but specialist/human review remains.
- PASS: all implemented checks passed.
- Missing required information never silently passes.
