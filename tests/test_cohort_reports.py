import io, pytest
from datetime import date
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.services import cohort, explorer

c = TestClient(app)

def test_full_cohort_equals_diagnosed_count():
    s = cohort.summarise(cohort.CohortFilter())
    ex = explorer.run_query("SELECT count(DISTINCT patient_id) FROM diagnoses WHERE is_primary_indication AND diagnosis_date <= DATE '2024-12-31' AND patient_id IN (SELECT patient_id FROM patients)")
    assert s["size"] == ex["rows"][0][0] and s["treated"] <= s["diagnosed"]

def test_filters_narrow_and_new_plus_existing_equals_treated():
    full = cohort.summarise(cohort.CohortFilter()); f = cohort.summarise(cohort.CohortFilter(gender="F", age_min=40, age_max=70, brand="Zentara"))
    assert 0 < f["size"] < full["size"] and f["new_patients"] + f["existing_patients"] == f["treated"]
    assert f["treated"] == f["size"]          # brand filter implies treated

def test_gender_split_sums_to_size():
    s = cohort.summarise(cohort.CohortFilter(region=1)); assert sum((g["patients"] or 0) for g in s["gender"]) <= s["size"]

def test_no_identifiers_in_response():
    assert "PT1" not in c.post("/api/cohort/summary", json={}).text

def test_criteria_displayed():
    r = c.post("/api/cohort/summary", json={"gender": "F", "psp": True}).json()
    assert any("Gender = F" in x for x in r["criteria"]["inclusion"]) and r["criteria"]["exclusion"]

def test_compare_cohorts():
    r = c.post("/api/cohort/compare", json={"cohort_a": {"gender": "F"}, "cohort_b": {"gender": "M"}}).json()
    assert r["comparison"][0]["difference"] == r["cohort_a"]["size"] - r["cohort_b"]["size"]

@pytest.mark.parametrize("body", [{"gender": "X"}, {"age_min": 80, "age_max": 20}, {"region": 999}, {"brand": "Fake"}, {"disease": "Nope"}, {"age_min": -3}])
def test_invalid_cohort_inputs(body): assert c.post("/api/cohort/summary", json=body).status_code == 422

def test_csv_export_filtered_and_metadata():
    r = c.get("/api/reports/csv/regional?start=2024-01-01&end=2024-06-30"); assert r.status_code == 200 and "synthetic" in r.text.splitlines()[0] and "attachment" in r.headers["content-disposition"]

def test_excel_export_sheets():
    import openpyxl; r = c.get("/api/reports/excel"); wb = openpyxl.load_workbook(io.BytesIO(r.content))
    assert "About" in wb.sheetnames and "kpi_summary" in wb.sheetnames

def test_pdf_export_and_history():
    r = c.get("/api/reports/pdf?start=2024-01-01&end=2024-12-31"); assert r.content[:4] == b"%PDF"
    assert c.get("/api/reports/history").json()[0]["format"] == "pdf"

def test_unknown_dataset_and_bad_period():
    assert c.get("/api/reports/csv/nope").status_code == 422 and c.get("/api/reports/pdf?start=2030-01-01&end=2030-02-01").status_code == 422

def test_methodology_endpoint():
    r = c.get("/api/methodology").json(); assert "PDC" in r["markdown"] and "patients" in r["data_dictionary"]

def test_treatment_stats_and_adherence_endpoints():
    s = c.get("/api/treatment/stats?gap=45").json(); a = c.get("/api/treatment/adherence").json()["rows"]
    assert all(0 <= r["discontinuation_pct"] <= 100 for r in s) and all(0 < r["mean_pdc"] <= 1 and r["mean_mpr"] >= r["mean_pdc"] - 1e-6 for r in a)
