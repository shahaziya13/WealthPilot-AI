import numpy as np
import pandas as pd
import pytest
from wealthpilot.backtesting import BacktestConfig, BacktestEngine
from wealthpilot.backtesting.engine import ASSETS, STRATEGIES

def inputs(days=30):
    df=pd.DataFrame({"date":pd.bdate_range("2025-01-01", periods=days)})
    for i,a in enumerate(ASSETS): df[a]=0.0002*(i+1)
    p=pd.DataFrame([
        {"portfolio_id":"P1","risk_category":"Balanced","drift_band":0.03,"portfolio_value_inr":1e6},
        {"portfolio_id":"P2","risk_category":"Balanced","drift_band":0.03,"portfolio_value_inr":2e6}])
    target={"Balanced":{"indian_equity":.34,"international_equity":.16,
        "indian_fixed_income":.20,"international_fixed_income":.10,"alternatives":.12,"cash":.08}}
    return df,p,target

def test_four_strategies_and_synthetic_provenance():
    r,p,t=inputs()
    out=BacktestEngine(BacktestConfig(sample_portfolios=2),t).run(r,p)
    assert set(out.summary.strategy)==set(STRATEGIES)
    assert len(out.summary)==8 and out.provenance["data_provenance"]=="SYNTHETIC"
    assert out.provenance["tax_model"]=="NOT_MODELLED"

def test_buy_hold_never_rebalances():
    r,p,t=inputs()
    out=BacktestEngine(BacktestConfig(sample_portfolios=2),t).run(r,p)
    rows=out.summary[out.summary.strategy=="buy_and_hold"]
    assert (rows.rebalance_count==0).all()
    assert (rows.transaction_cost_inr==0).all()

def test_costs_do_not_increase_ending_nav():
    r,p,t=inputs()
    a=BacktestEngine(BacktestConfig(sample_portfolios=2,transaction_cost_bps=25),t).run(r,p)
    b=BacktestEngine(BacktestConfig(sample_portfolios=2,transaction_cost_bps=0),t).run(r,p)
    x=a.summary.set_index(["portfolio_id","strategy"]).ending_nav_inr
    y=b.summary.set_index(["portfolio_id","strategy"]).ending_nav_inr
    assert (x<=y+1e-8).all()

def test_reproducible_sample():
    r,p,t=inputs()
    cfg=BacktestConfig(sample_portfolios=1,random_seed=9)
    a=BacktestEngine(cfg,t).run(r,p); b=BacktestEngine(cfg,t).run(r,p)
    assert a.summary.portfolio_id.unique().tolist()==b.summary.portfolio_id.unique().tolist()

def test_tax_not_falsely_reported_as_zero():
    r,p,t=inputs()
    out=BacktestEngine(BacktestConfig(sample_portfolios=1),t).run(r,p)
    assert out.summary.tax_efficiency.isna().all()
    assert out.summary.estimated_tax_drag_inr.isna().all()
    assert set(out.summary.tax_efficiency_status)=={"NOT_MODELLED"}

def test_missing_target_rejected():
    r,p,_=inputs()
    with pytest.raises(ValueError,match="Missing target allocation"):
        BacktestEngine(BacktestConfig(),{}).run(r,p)

def test_returns_below_minus_one_rejected():
    r,p,t=inputs(); r.loc[0,"indian_equity"]=-1
    with pytest.raises(ValueError,match="greater than -100%"):
        BacktestEngine(BacktestConfig(),t).run(r,p)

def test_missing_column_rejected():
    r,p,t=inputs(); r=r.drop(columns=["cash"])
    with pytest.raises(ValueError,match="Missing return columns"):
        BacktestEngine(BacktestConfig(),t).run(r,p)

def test_duplicate_dates_rejected():
    r,p,t=inputs(); r.loc[1,"date"]=r.loc[0,"date"]
    with pytest.raises(ValueError,match="dates must be unique"):
        BacktestEngine(BacktestConfig(),t).run(r,p)

def test_daily_nav_rows_match_portfolios_times_strategies_times_days():
    r,p,t=inputs(days=8)
    out=BacktestEngine(BacktestConfig(sample_portfolios=1),t).run(r,p)
    assert len(out.daily_nav)==8*4
    assert out.daily_nav.nav_inr.gt(0).all()
