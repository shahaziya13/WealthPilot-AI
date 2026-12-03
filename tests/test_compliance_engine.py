from wealthpilot.compliance import ComplianceEngine, ComplianceStatus, CompliancePolicy

def proposal():
    return {
        "data_provenance":"SYNTHETIC_TEST",
        "portfolio":{"portfolio_id":"P-100","market_value_inr":1_000_000,"risk_category":"Balanced"},
        "trade":{"action":"BUY","notional_inr":50_000,"post_trade_security_weight":0.10},
        "security":{"security_id":"SEC-1"},
        "restricted_list_checked":True,
        "tax_review_status":"CLEARED",
        "human_approval_status":"APPROVED",
    }

def codes(report):
    return {item.code for item in report.findings}

def test_valid_proposal_passes_but_execution_disabled():
    r=ComplianceEngine().evaluate(proposal())
    assert r.status == ComplianceStatus.PASS
    assert r.execution_eligible is True
    assert r.execution_enabled is False

def test_missing_portfolio_id_blocks():
    p=proposal(); p["portfolio"].pop("portfolio_id")
    assert "PORTFOLIO_ID_MISSING" in codes(ComplianceEngine().evaluate(p))

def test_invalid_portfolio_value_blocks():
    p=proposal(); p["portfolio"]["market_value_inr"]=0
    assert "PORTFOLIO_VALUE_INVALID" in codes(ComplianceEngine().evaluate(p))

def test_trade_size_limit_blocks():
    p=proposal(); p["trade"]["notional_inr"]=200_000
    assert "TRADE_SIZE_LIMIT_EXCEEDED" in codes(ComplianceEngine().evaluate(p))

def test_restricted_security_requires_review():
    policy=CompliancePolicy(restricted_security_ids=frozenset({"SEC-1"}))
    r=ComplianceEngine(policy).evaluate(proposal())
    assert r.status == ComplianceStatus.REVIEW
    assert "SECURITY_RESTRICTED" in codes(r)

def test_blocked_security_blocks():
    policy=CompliancePolicy(blocked_security_ids=frozenset({"SEC-1"}))
    assert "SECURITY_BLOCKED" in codes(ComplianceEngine(policy).evaluate(proposal()))

def test_unverified_restricted_list_blocks():
    p=proposal(); p["restricted_list_checked"]=False
    assert "RESTRICTED_LIST_UNVERIFIED" in codes(ComplianceEngine().evaluate(p))

def test_missing_risk_profile_blocks():
    p=proposal(); p["portfolio"].pop("risk_category")
    assert "RISK_PROFILE_MISSING" in codes(ComplianceEngine().evaluate(p))

def test_missing_tax_review_blocks():
    p=proposal(); p.pop("tax_review_status")
    assert "TAX_REVIEW_NOT_CLEARED" in codes(ComplianceEngine().evaluate(p))

def test_pending_human_approval_requires_review():
    p=proposal(); p["human_approval_status"]="PENDING"
    r=ComplianceEngine().evaluate(p)
    assert r.status == ComplianceStatus.REVIEW
    assert r.execution_eligible is False

def test_concentration_limit_blocks():
    p=proposal(); p["trade"]["post_trade_security_weight"]=0.35
    assert "SECURITY_CONCENTRATION_EXCEEDED" in codes(ComplianceEngine().evaluate(p))

def test_invalid_trade_action_blocks():
    p=proposal(); p["trade"]["action"]="SHORT"
    assert "TRADE_ACTION_INVALID" in codes(ComplianceEngine().evaluate(p))

def test_missing_security_id_blocks():
    p=proposal(); p["security"].pop("security_id")
    assert "SECURITY_ID_MISSING" in codes(ComplianceEngine().evaluate(p))

def test_report_id_is_deterministic():
    e=ComplianceEngine()
    assert e.evaluate(proposal()).report_id == e.evaluate(proposal()).report_id

def test_policy_from_mapping():
    p=CompliancePolicy.from_mapping({"max_single_security_weight":.15,"blocked_security_ids":["X1"],"allowed_trade_actions":["BUY"]})
    assert p.max_single_security_weight == .15
    assert "X1" in p.blocked_security_ids
    assert p.allowed_trade_actions == ("BUY",)
