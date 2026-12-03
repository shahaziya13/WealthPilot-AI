import math
import pytest
from wealthpilot.stress import StressTestEngine, StressScenario, default_scenarios

def sample():
    return (
        {"portfolio_id":"P-1","market_value_inr":1_000_000},
        {"indian_equity":.34,"international_equity":.16,"indian_fixed_income":.20,
         "international_fixed_income":.10,"alternatives":.12,"cash":.08},
    )

def test_default_scenarios_are_complete():
    scenarios=default_scenarios()
    assert len(scenarios) == 4
    assert all(len(s.asset_shocks) == 6 for s in scenarios)

def test_stress_result_arithmetic_and_provenance():
    p,w=sample()
    r=StressTestEngine().evaluate(p,w,default_scenarios()[0],"SYNTHETIC_TEST")
    assert math.isclose(r.stressed_value_inr, p["market_value_inr"]-r.estimated_loss_inr)
    assert r.estimated_loss_pct == pytest.approx(r.estimated_loss_inr/p["market_value_inr"])
    assert r.data_provenance == "SYNTHETIC_TEST"
    assert r.execution_enabled is False

def test_all_scenarios_return_reports():
    p,w=sample()
    assert len(StressTestEngine().evaluate_many(p,w,default_scenarios())) == 4

def test_missing_portfolio_id_rejected():
    p,w=sample(); p.pop("portfolio_id")
    with pytest.raises(ValueError, match="portfolio_id"):
        StressTestEngine().evaluate(p,w,default_scenarios()[0])

@pytest.mark.parametrize("value", [0,-1,float("nan"),float("inf"),None])
def test_invalid_portfolio_value_rejected(value):
    p,w=sample(); p["market_value_inr"]=value
    with pytest.raises(ValueError):
        StressTestEngine().evaluate(p,w,default_scenarios()[0])

def test_missing_asset_weight_rejected():
    p,w=sample(); w.pop("cash")
    with pytest.raises(ValueError, match="Missing asset weights"):
        StressTestEngine().evaluate(p,w,default_scenarios()[0])

@pytest.mark.parametrize("bad", [-.1,1.1,float("nan")])
def test_invalid_weights_rejected(bad):
    p,w=sample(); w["cash"]=bad
    with pytest.raises(ValueError):
        StressTestEngine().evaluate(p,w,default_scenarios()[0])

def test_weights_must_sum_to_one():
    p,w=sample(); w["cash"]=.10
    with pytest.raises(ValueError, match="sum to 1"):
        StressTestEngine().evaluate(p,w,default_scenarios()[0])

def test_invalid_shock_rejected():
    p,w=sample()
    s=StressScenario("BAD","Bad","bad", {**default_scenarios()[0].asset_shocks,"cash":-1.2})
    with pytest.raises(ValueError, match="between -1 and 1"):
        StressTestEngine().evaluate(p,w,s)

def test_missing_scenario_shock_rejected():
    p,w=sample()
    shocks=dict(default_scenarios()[0].asset_shocks); shocks.pop("cash")
    s=StressScenario("INCOMPLETE","Incomplete","missing",shocks)
    with pytest.raises(ValueError, match="Scenario missing shocks"):
        StressTestEngine().evaluate(p,w,s)

def test_thresholds_must_be_ordered():
    with pytest.raises(ValueError):
        StressTestEngine(review_loss_pct=.2,critical_loss_pct=.1)

def test_critical_loss_classification():
    p,w=sample()
    severe=StressScenario("ALL_DOWN","All assets down","test",{k:-.5 for k in w})
    r=StressTestEngine().evaluate(p,w,severe)
    assert r.status == "CRITICAL"

def test_gain_scenario_reports_zero_loss():
    p,w=sample()
    positive=StressScenario("RALLY","Rally","test",{k:.05 for k in w})
    r=StressTestEngine().evaluate(p,w,positive)
    assert r.estimated_loss_inr == 0
    assert r.estimated_loss_pct == 0
    assert r.stressed_value_inr > r.portfolio_value_inr

def test_largest_loss_contributor_is_identified():
    p,w=sample()
    r=StressTestEngine().evaluate(p,w,default_scenarios()[0])
    assert r.largest_loss_contributor in w
    assert r.asset_loss_contributions_inr[r.largest_loss_contributor] == min(r.asset_loss_contributions_inr.values())
