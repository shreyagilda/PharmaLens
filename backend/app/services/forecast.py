"""Transparent patient-flow forecast. Assumption-based scenario arithmetic - NOT a validated machine-learning model.

active[t+1] = active[t] + initiations[t+1] - active[t] * attrition[t+1]
initiations[t] = base_initiations * (1+g)^t * (1+market_growth_annual)^(t/12)
attrition      = baseline_monthly_discontinuation * (1 - persistence_6m) / (1 - observed_persistence_6m)
"""
from datetime import date
import pandas as pd
from . import overview, treatment

class ForecastParams:
    def __init__(self, init_growth_pct=0.0, persistence_pct=None, discontinuation_rate_pct=None, market_growth_pct=0.0, horizon=12):
        if not -20 <= init_growth_pct <= 20: raise ValueError("init_growth_pct must be between -20 and 20 (% per month)")
        if persistence_pct is not None and not 1 <= persistence_pct <= 99: raise ValueError("persistence_pct must be between 1 and 99")
        if discontinuation_rate_pct is not None and not 0 <= discontinuation_rate_pct <= 50: raise ValueError("discontinuation_rate_pct must be between 0 and 50 (% per month)")
        if not -50 <= market_growth_pct <= 100: raise ValueError("market_growth_pct must be between -50 and 100 (% per year)")
        if not 1 <= horizon <= 36: raise ValueError("horizon must be 1-36 months")
        self.g, self.p, self.d, self.mg, self.h = init_growth_pct / 100, persistence_pct, discontinuation_rate_pct, market_growth_pct / 100, horizon

def project(active0: float, base_init: float, base_attr: float, obs_persistence: float, p: ForecastParams) -> list[dict]:
    """Pure function (unit-testable). Rates are fractions per month; persistence as fraction."""
    d = (p.d if p.d is not None else base_attr * 100) / 100
    pers = (p.p / 100) if p.p is not None else obs_persistence
    attr = min(1.0, d * (1 - pers) / (1 - obs_persistence)) if obs_persistence < 1 else d
    rows, active = [], active0
    for t in range(1, p.h + 1):
        ini = base_init * (1 + p.g) ** t * (1 + p.mg) ** (t / 12)
        disc = active * attr
        active = active + ini - disc
        rows.append({"t": t, "initiations": round(ini, 1), "discontinuations": round(disc, 1), "active_patients": round(active, 1)})
    return rows

def baseline() -> dict:
    tr = overview.monthly_trends(); df = pd.DataFrame(tr).tail(7)
    act, ini = df.active_patients.values, df.new_initiations.values
    implied = [(act[i - 1] + ini[i] - act[i]) / act[i - 1] for i in range(1, len(df))]   # net attrition incl. gap-based inactivity
    pers = treatment.persistence(overview.GAP, 6); obs = float(pers.persistent.sum() / pers.eligible.sum())
    return {"active0": float(act[-1]), "base_init": float(ini[-6:].mean()), "base_attr": float(max(0.0, sum(implied) / len(implied))),
            "obs_persistence": obs, "history": tr}

PRESETS = {"conservative": dict(init_growth_pct=-1.0, persistence_delta=-5, disc_mult=1.15, market_growth_pct=0.0),
           "base": dict(init_growth_pct=0.0, persistence_delta=0, disc_mult=1.0, market_growth_pct=0.0),
           "optimistic": dict(init_growth_pct=1.5, persistence_delta=5, disc_mult=0.9, market_growth_pct=5.0)}

def scenarios(horizon=12, overrides: ForecastParams | None = None) -> dict:
    b = baseline(); out = {}
    for name, c in PRESETS.items():
        p = ForecastParams(c["init_growth_pct"], min(99, max(1, b["obs_persistence"] * 100 + c["persistence_delta"])), b["base_attr"] * 100 * c["disc_mult"], c["market_growth_pct"], horizon)
        out[name] = project(b["active0"], b["base_init"], b["base_attr"], b["obs_persistence"], p)
    custom = None
    if overrides: custom = project(b["active0"], b["base_init"], b["base_attr"], b["obs_persistence"], overrides)
    return {"history": b["history"], "baseline_inputs": {k: round(v, 4) for k, v in b.items() if k != "history"}, "scenarios": out, "custom": custom,
            "preset_definitions": PRESETS,
            "assumptions": ["Baseline initiations = mean of the last 6 observed months.", "Baseline attrition = mean implied monthly net attrition over the last 6 months (prior active + initiations - current active) / prior active.",
                            "Persistence adjusts attrition proportionally: attrition = baseline * (1 - chosen persistence)/(1 - observed 6-month persistence).",
                            "Market growth compounds on initiations at the annual rate entered, spread monthly.", "Projection starts after 2024-12-31 and ignores seasonality, new competitors, label changes and reactivation."],
            "disclaimer": "Assumption-based patient-flow arithmetic, not a validated or machine-learned forecast."}
