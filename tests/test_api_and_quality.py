import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.services import data_quality, explorer, overview
from datetime import date

client = TestClient(app)

def test_health_has_disclaimer():
    assert "synthetic" in client.get("/api/health").json()["disclaimer"]

def test_dq_detects_injected_defects():
    r = {c["id"]: c for c in data_quality.run_checks()["checks"]}
    assert r["DQ01"]["affected_records"] == 25 and r["DQ10"]["affected_records"] == 60
    assert r["DQ12"]["affected_records"] == 15 and r["DQ08"]["status"] == "failed"
    assert r["DQ13"]["status"] == "passed"
    assert r["DQ07"]["affected_records"] == 35            # only the injected invalid diagnosis dates
    assert 0 < r["DQ18"]["affected_records"] <= 60        # injected timeline inconsistencies only

def test_dq_summary_counts_consistent():
    d = data_quality.run_checks(); assert d["passed"] + d["failed"] == d["total_checks"]

def test_diagnosed_gte_treated_and_funnel_monotonic():
    k = overview.kpis(date(2024,1,1), date(2024,12,31))
    assert k["diagnosed_patients"] >= k["treated_patients"] > 0
    f = overview.funnel(date(2024,1,1), date(2024,12,31)); pts = [s["patients"] for s in f[1:]]
    assert pts == sorted(pts, reverse=True)

def test_kpi_matches_independent_sql():
    n = client.get("/api/overview/kpis?start=2024-01-01&end=2024-12-31").json()["current"]["treated_patients"]
    ex = explorer.run_query("SELECT count(DISTINCT patient_id) FROM rx_clean WHERE fill_date BETWEEN DATE '2024-01-01' AND DATE '2024-12-31'")
    assert ex["rows"][0][0] == n

def test_previous_period_same_length():
    ps, pe = overview.previous_period(date(2024,7,1), date(2024,12,31)); assert (pe - ps).days == (date(2024,12,31) - date(2024,7,1)).days

@pytest.mark.parametrize("q", ["start=2024-12-31&end=2024-01-01", "start=2019-01-01&end=2024-01-01", "start=bad&end=2024-01-01"])
def test_invalid_periods_rejected(q):
    assert client.get(f"/api/overview/kpis?{q}").status_code == 422

@pytest.mark.parametrize("sql", ["DROP TABLE patients", "SELECT 1; SELECT 2", "SELECT * FROM read_csv('/etc/passwd')",
    "COPY patients TO '/tmp/x.csv'", "WITH x AS (SELECT 1) DELETE FROM patients", "ATTACH 'x.db'", "PRAGMA version", ""])
def test_unsafe_sql_blocked(sql):
    r = client.post("/api/explorer/query", json={"sql": sql}); assert r.status_code in (400, 422)

def test_safe_sql_runs_and_reports_errors():
    ok = client.post("/api/explorer/query", json={"sql": "SELECT count(*) AS n FROM patients"}).json()
    assert ok["status"] == "success" and ok["duration_ms"] >= 0
    bad = client.post("/api/explorer/query", json={"sql": "SELECT nope FROM patients"}).json()
    assert bad["status"] == "error"

def test_keyword_in_string_literal_is_allowed():
    assert client.post("/api/explorer/query", json={"sql": "SELECT 'drop table' AS s"}).json()["status"] == "success"

def test_gap_parameter_validation():
    assert client.get("/api/treatment/persistence?gap=-1").status_code == 422
    assert client.get("/api/treatment/persistence?gap=30&months=6").status_code == 200

def test_preview_unknown_table():
    assert client.get("/api/explorer/preview/users;drop").status_code == 422
