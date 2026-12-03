from __future__ import annotations
from dataclasses import asdict, dataclass
from typing import Mapping
import numpy as np
import pandas as pd

ASSETS = ("indian_equity", "international_equity", "indian_fixed_income",
          "international_fixed_income", "alternatives", "cash")
STRATEGIES = ("wealthpilot_ai", "legacy", "threshold_only", "buy_and_hold")

@dataclass(frozen=True)
class BacktestConfig:
    initial_capital_inr: float = 1_000_000.0
    transaction_cost_bps: float = 15.0
    legacy_rebalance_every_n_days: int = 21
    ai_review_every_n_days: int = 21
    ai_trigger_band_multiplier: float = 0.75
    ai_review_band_multiplier: float = 0.50
    max_weight: float = 0.60
    risk_free_rate_annual: float = 0.035
    periods_per_year: int = 252
    sample_portfolios: int = 25
    random_seed: int = 42

    def __post_init__(self):
        if self.initial_capital_inr <= 0 or self.transaction_cost_bps < 0:
            raise ValueError("Capital must be positive and costs non-negative")
        if min(self.legacy_rebalance_every_n_days, self.ai_review_every_n_days,
               self.periods_per_year, self.sample_portfolios) < 1:
            raise ValueError("Intervals, periods and sample size must be positive")
        if not 0 < self.ai_trigger_band_multiplier <= 1:
            raise ValueError("AI trigger multiplier must be in (0, 1]")
        if not 0 <= self.ai_review_band_multiplier <= 1:
            raise ValueError("AI review multiplier must be in [0, 1]")
        if not 0 < self.max_weight <= 1:
            raise ValueError("max_weight must be in (0, 1]")

@dataclass
class BacktestResult:
    summary: pd.DataFrame
    daily_nav: pd.DataFrame
    provenance: dict

class BacktestEngine:
    """Close-of-day asset-class simulation; no broker or order execution."""
    def __init__(self, config: BacktestConfig | None = None,
                 target_allocations: Mapping[str, Mapping[str, float]] | None = None):
        self.config = config or BacktestConfig()
        self.target_allocations = target_allocations

    def _validate(self, returns, portfolios):
        if self.target_allocations is None:
            raise ValueError("target_allocations are required")
        missing = set(("date", *ASSETS)) - set(returns.columns)
        if missing: raise ValueError(f"Missing return columns: {sorted(missing)}")
        required = {"portfolio_id", "risk_category", "drift_band", "portfolio_value_inr"}
        missing = required - set(portfolios.columns)
        if missing: raise ValueError(f"Missing portfolio columns: {sorted(missing)}")
        if returns.empty or portfolios.empty: raise ValueError("Inputs cannot be empty")
        values = returns.loc[:, ASSETS].to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values <= -1).any():
            raise ValueError("Returns must be finite and greater than -100%")
        if returns.date.duplicated().any(): raise ValueError("returns dates must be unique")
        if portfolios.portfolio_id.duplicated().any(): raise ValueError("portfolio_id must be unique")
        if (portfolios.portfolio_value_inr <= 0).any(): raise ValueError("Portfolio values must be positive")
        for category in portfolios.risk_category.unique():
            if category not in self.target_allocations:
                raise ValueError(f"Missing target allocation for {category}")
            w = np.array([self.target_allocations[category].get(a, 0) for a in ASSETS], dtype=float)
            if not np.isfinite(w).all() or (w < 0).any() or not np.isclose(w.sum(), 1, atol=1e-6):
                raise ValueError(f"Target allocation for {category} must sum to one")

    def _sample(self, portfolios):
        limit = min(self.config.sample_portfolios, len(portfolios))
        if limit == len(portfolios): return portfolios.sort_values("portfolio_id").reset_index(drop=True)
        rng = np.random.default_rng(self.config.random_seed)
        groups = sorted(portfolios.risk_category.unique())
        base, extra = divmod(limit, len(groups))
        picked = []
        for i, category in enumerate(groups):
            group = portfolios[portfolios.risk_category == category]
            n = min(len(group), base + (i < extra))
            if n: picked.append(group.loc[rng.choice(group.index.to_numpy(), n, replace=False)])
        chosen = pd.concat(picked) if picked else portfolios.iloc[0:0]
        if len(chosen) < limit:
            remaining = portfolios.drop(index=chosen.index)
            idx = rng.choice(remaining.index.to_numpy(), limit-len(chosen), replace=False)
            chosen = pd.concat([chosen, portfolios.loc[idx]])
        return chosen.sort_values("portfolio_id").reset_index(drop=True)

    def run(self, returns: pd.DataFrame, portfolios: pd.DataFrame,
            *, synthetic_data: bool = True) -> BacktestResult:
        self._validate(returns, portfolios)
        returns = returns.sort_values("date").reset_index(drop=True).copy()
        selected = self._sample(portfolios)
        summaries, navs = [], []
        for p in selected.itertuples(index=False):
            target = np.array([self.target_allocations[p.risk_category].get(a, 0) for a in ASSETS], float)
            band = float(p.drift_band)
            if not 0 < band < 1: raise ValueError(f"Invalid drift_band: {p.portfolio_id}")
            for strategy in STRATEGIES:
                summary, nav = self._simulate(returns, p.portfolio_id, strategy, target, band)
                summaries.append(summary); navs.append(nav)
        summary_df = pd.DataFrame(summaries)
        nav_df = pd.concat(navs, ignore_index=True)
        provenance = {
            "data_provenance": "SYNTHETIC" if synthetic_data else "CALLER_DECLARED_NON_SYNTHETIC",
            "synthetic_data": bool(synthetic_data),
            "strategy_names": list(STRATEGIES), "asset_classes": list(ASSETS),
            "portfolio_count_in_source": int(len(portfolios)),
            "portfolio_count_backtested": int(len(selected)),
            "trading_days": int(len(returns)),
            "start_date": str(pd.Timestamp(returns.date.iloc[0]).date()),
            "end_date": str(pd.Timestamp(returns.date.iloc[-1]).date()),
            "tax_model": "NOT_MODELLED", "execution": "SIMULATED_ONLY_NO_ORDERS_SENT",
            "config": asdict(self.config),
            "limitations": ["Asset-class simulation, not security-level execution.",
                "Synthetic returns are not actual NSE/BSE observations.",
                "Tax drag, market impact, partial fills and liquidity are not modelled.",
                "Only a deterministic sample of portfolios is backtested."]
        }
        return BacktestResult(summary_df, nav_df, provenance)

    def _simulate(self, returns, portfolio_id, strategy, target, band):
        c = self.config; weights = target.copy(); nav = c.initial_capital_inr
        cost_rate = c.transaction_cost_bps / 10000
        nav_rows=[]; gross_returns=[]; benchmark=[]; total_turnover=total_cost=0.0
        rebalances=violations=0
        for i, row in enumerate(returns.itertuples(index=False)):
            r = np.array([getattr(row, a) for a in ASSETS], float)
            gross = float(weights @ r)
            nav *= 1 + gross
            gross_returns.append(gross); benchmark.append(float(target @ r))
            closing = weights * (1 + r)
            weights = closing / closing.sum()
            drift = float(np.max(np.abs(weights-target)))
            if strategy == "legacy":
                trigger = i > 0 and i % c.legacy_rebalance_every_n_days == 0
            elif strategy == "threshold_only":
                trigger = drift > band
            elif strategy == "wealthpilot_ai":
                trigger = (drift > band*c.ai_trigger_band_multiplier or
                           (i > 0 and i % c.ai_review_every_n_days == 0 and
                            drift > band*c.ai_review_band_multiplier))
            elif strategy == "buy_and_hold":
                trigger = False
            else: raise ValueError(f"Unknown strategy: {strategy}")
            turnover = cost = 0.0
            if trigger:
                turnover = float(np.abs(target-weights).sum()/2)
                cost = nav * turnover * cost_rate
                nav -= cost; weights = target.copy()
                total_turnover += turnover; total_cost += cost; rebalances += 1
            if (weights < -1e-10).any() or not np.isclose(weights.sum(), 1, atol=1e-8) or weights.max() > c.max_weight+1e-8:
                violations += 1
            previous = nav_rows[-1]["nav_inr"] if nav_rows else c.initial_capital_inr
            nav_rows.append({"date": pd.Timestamp(row.date), "portfolio_id": portfolio_id,
                "strategy": strategy, "nav_inr": nav, "daily_return_net": nav/previous-1,
                "max_abs_drift": drift, "turnover": turnover, "transaction_cost_inr": cost})
        net = np.array([x["daily_return_net"] for x in nav_rows])
        n=len(net); years=n/c.periods_per_year
        sd=float(np.std(net, ddof=1)) if n>1 else 0.0
        sharpe=float((net.mean()-c.risk_free_rate_annual/c.periods_per_year)/sd*np.sqrt(c.periods_per_year)) if sd>0 else 0.0
        nav_series=np.array([c.initial_capital_inr]+[x["nav_inr"] for x in nav_rows])
        drawdown=nav_series/np.maximum.accumulate(nav_series)-1
        tracking=float(np.std(net-np.array(benchmark), ddof=1)*np.sqrt(c.periods_per_year)) if n>1 else 0.0
        ending=float(nav)
        return ({
            "portfolio_id": portfolio_id, "strategy": strategy,
            "initial_capital_inr": c.initial_capital_inr, "ending_nav_inr": ending,
            "total_return": ending/c.initial_capital_inr-1,
            "cagr": (ending/c.initial_capital_inr)**(1/years)-1 if years else np.nan,
            "annualized_volatility": sd*np.sqrt(c.periods_per_year),
            "sharpe_ratio": sharpe, "max_drawdown": float(drawdown.min()),
            "tracking_error_vs_static_target": tracking,
            "total_one_way_turnover": total_turnover, "transaction_cost_inr": total_cost,
            "rebalance_count": rebalances, "constraint_violation_count": violations,
            "tax_efficiency": np.nan, "tax_efficiency_status": "NOT_MODELLED",
            "estimated_tax_drag_inr": np.nan, "data_provenance": "SYNTHETIC"
        }, pd.DataFrame(nav_rows))
