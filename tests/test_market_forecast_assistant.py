import pytest
from datetime import date
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.services import forecast as f, market, assistant, overview

c = TestClient(app)

def test_market_shares_sum_to_100():
    r = market.summary(date(2024,1,1), date(2024,12,31))
    assert abs(sum(b["unit_share_pct"] for b in r["brands"]) - 100) < 0.6
    assert r["yoy_available"] and "causation" in r["caveat"]

def test_market_share_matches_sql():
    r = market.summary(date(2024,1,1), date(2024,12,31)); z = next(b for b in r["brands"] if b["brand"] == "Zentara")
    from backend.app.services import explorer
    q = explorer.run_query("SELECT 100.0*sum(units) FILTER (WHERE brand='Zentara')/sum(units) FROM brand_market WHERE month BETWEEN DATE '2024-01-01' AND DATE '2024-12-01'")
    assert abs(q["rows"][0][0] - z["unit_share_pct"]) < 0.06

def test_yoy_unavailable_in_first_year():
    assert market.summary(date(2023,1,1), date(2023,12,31))["yoy_available"] is False

def test_projection_arithmetic_exact():
    p = f.ForecastParams(0, 50, 10, 0, 3)             # persistence == observed -> attrition equals chosen 10%/month
    rows = f.project(1000, 100, 0.1, 0.5, p)
    assert rows[0]["active_patients"] == 1000 + 100 - 100 and rows[0]["discontinuations"] == 100.0
    assert rows[1]["active_patients"] == round(1000 + 100 - 100 + 100 - 100, 1)

def test_no_initiations_decays_geometrically():
    rows = f.project(1000, 0, 0.1, 0.5, f.ForecastParams(0, 50, 10, 0, 2))
    assert rows[0]["active_patients"] == 900 and rows[1]["active_patients"] == 810

def test_higher_persistence_lowers_attrition():
    lo = f.project(1000, 100, 0.08, 0.45, f.ForecastParams(0, 40, None, 0, 12))[-1]["active_patients"]
    hi = f.project(1000, 100, 0.08, 0.45, f.ForecastParams(0, 60, None, 0, 12))[-1]["active_patients"]
    assert hi > lo

def test_scenario_ordering_and_nonnegative():
    s = f.scenarios()["scenarios"]; end = {k: v[-1]["active_patients"] for k, v in s.items()}
    assert end["conservative"] < end["base"] < end["optimistic"] and all(r["active_patients"] >= 0 for v in s.values() for r in v)

@pytest.mark.parametrize("q", ["init_growth_pct=50", "persistence_pct=0", "discontinuation_rate_pct=80", "market_growth_pct=-90", "horizon=99"])
def test_forecast_invalid_inputs(q): assert c.get(f"/api/forecast?{q}").status_code == 422

def test_forecast_custom_scenario():
    r = c.get("/api/forecast?init_growth_pct=2&persistence_pct=55").json()
    assert r["custom"] and "validated" in r["disclaimer"]

@pytest.mark.parametrize("q,intent", [("How many patients initiated treatment last quarter?", "initiations"), ("Which therapy has better persistence?", "persistence"),
    ("Which region has the highest patient growth?", "regional_growth"), ("What is the current brand market share?", "market_share"),
    ("Explain the data-quality limitations.", "data_quality"), ("Compare PDC and MPR.", "pdc_mpr")])
def test_assistant_intents_with_required_fields(q, intent):
    r = c.post("/api/insights/ask", json={"question": q}).json()
    assert r["intent"] == intent and r["supported"]
    for k in ("answer", "results", "reporting_period", "metric_definition", "numerator", "denominator", "source_datasets", "caveats"): assert k in r and r[k] not in (None, "")

def test_assistant_initiation_number_matches_backend():
    r = c.post("/api/insights/ask", json={"question": "How many patients initiated treatment last quarter?"}).json()
    assert r["numerator"] == overview.initiations(date(2024,10,1), date(2024,12,31))

def test_assistant_refuses_unknown_and_logs_history():
    r = c.post("/api/insights/ask", json={"question": "What will the stock price of Zentara be?"}).json()
    assert r["supported"] is False and "guess" in r["answer"]
    assert c.get("/api/insights/history").json()[0]["question"].startswith("What will")

def test_assistant_validation(): assert c.post("/api/insights/ask", json={"question": "a"}).status_code == 422
