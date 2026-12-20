"""Interactive cohort builder. Cohort = patients with a valid primary-indication diagnosis meeting all filters.
Only aggregates leave this module: no patient identifiers are ever returned."""
from datetime import date
import pandas as pd
from .. import db

REF_DATE = date(2024, 12, 31)
MIN_CELL = 5   # cells below this are suppressed in demographics (small-cell privacy rule)

class CohortFilter:
    def __init__(self, disease=None, dx_from=None, dx_to=None, age_min=None, age_max=None, gender=None, region=None, brand=None, psp=None):
        if disease is not None and disease not in DISEASES(): raise ValueError(f"disease must be one of {DISEASES()}")
        if gender not in (None, "F", "M"): raise ValueError("gender must be F or M")
        if age_min is not None and not 0 <= age_min <= 120: raise ValueError("age_min must be 0-120")
        if age_max is not None and not 0 <= age_max <= 120: raise ValueError("age_max must be 0-120")
        if age_min is not None and age_max is not None and age_min > age_max: raise ValueError("age_min must be <= age_max")
        if dx_from and dx_to and dx_from > dx_to: raise ValueError("dx_from must be <= dx_to")
        if region is not None and region not in REGIONS(): raise ValueError(f"region must be one of {sorted(REGIONS())}")
        if brand is not None and brand not in BRANDS(): raise ValueError(f"brand must be one of {BRANDS()}")
        self.__dict__.update(disease=disease, dx_from=dx_from, dx_to=dx_to, age_min=age_min, age_max=age_max, gender=gender, region=region, brand=brand, psp=psp)

def DISEASES(): return db.query("SELECT DISTINCT disease FROM diagnoses WHERE is_primary_indication ORDER BY 1").disease.tolist()
def BRANDS(): return db.query("SELECT brand FROM brand_reference ORDER BY 1").brand.tolist()
def REGIONS(): return set(db.query("SELECT region_id FROM regions").region_id.tolist())

def options():
    return {"diseases": DISEASES(), "brands": BRANDS(), "genders": ["F", "M"], "regions": db.query("SELECT region_id, region_name FROM regions ORDER BY 1").to_dict("records"),
            "programme_enrolment": [True, False]}

def criteria(f: CohortFilter):
    inc = ["Valid primary-indication diagnosis on or before 2024-12-31", "Patient record present in patients table"]
    if f.disease: inc.append(f"Disease = {f.disease}")
    if f.dx_from or f.dx_to: inc.append(f"First diagnosis date between {f.dx_from or 'any'} and {f.dx_to or 'any'}")
    if f.age_min is not None or f.age_max is not None: inc.append(f"Age on {REF_DATE} between {f.age_min if f.age_min is not None else 0} and {f.age_max if f.age_max is not None else 120}")
    if f.gender: inc.append(f"Gender = {f.gender}")
    if f.region: inc.append(f"Region id = {f.region}")
    if f.brand: inc.append(f"At least one valid fill of {f.brand} in 2023-2024")
    if f.psp is True: inc.append("Enrolled in a patient support programme")
    if f.psp is False: inc.append("Not enrolled in any patient support programme")
    exc = ["Diagnoses dated after 2024-12-31 (invalid)", "Duplicate patient rows collapsed to one", "Prescriptions that are invalid, duplicate, unmapped or orphaned (see data quality)"]
    if f.gender is not None or f.region is not None: exc.append("Patients with missing gender/region cannot match a gender/region filter")
    return {"inclusion": inc, "exclusion": exc}

def _build(cur, f: CohortFilter):
    w, p = ["1=1"], []
    if f.disease: w.append("dx.disease = ?"); p.append(f.disease)
    if f.dx_from: w.append("dx.dx_date >= ?"); p.append(f.dx_from)
    if f.dx_to: w.append("dx.dx_date <= ?"); p.append(f.dx_to)
    if f.age_min is not None: w.append("(2024 - pt.birth_year) >= ?"); p.append(f.age_min)
    if f.age_max is not None: w.append("(2024 - pt.birth_year) <= ?"); p.append(f.age_max)
    if f.gender: w.append("pt.gender = ?"); p.append(f.gender)
    if f.region: w.append("pt.region_id = ?"); p.append(f.region)
    if f.brand: w.append("EXISTS (SELECT 1 FROM rx_clean r WHERE r.patient_id = pt.patient_id AND r.brand = ?)"); p.append(f.brand)
    if f.psp is True: w.append("psp.patient_id IS NOT NULL")
    if f.psp is False: w.append("psp.patient_id IS NULL")
    cur.execute(f"""CREATE OR REPLACE TEMP TABLE cohort AS
      WITH pt AS (SELECT DISTINCT ON (patient_id) patient_id, birth_year, gender, region_id FROM patients ORDER BY patient_id),
      dx AS (SELECT patient_id, min(diagnosis_date) dx_date, any_value(disease) disease FROM diagnoses WHERE is_primary_indication AND diagnosis_date <= DATE '2024-12-31' GROUP BY 1),
      tx AS (SELECT patient_id, min(fill_date) first_fill, max(fill_date + days_supply) - min(fill_date) span FROM rx_clean GROUP BY 1),
      prev AS (SELECT DISTINCT patient_id FROM treatment_events WHERE event_type='initiation' AND event_date < DATE '2023-01-01'),
      psp AS (SELECT DISTINCT patient_id FROM psp_enrolment)
      SELECT pt.patient_id, 2024 - pt.birth_year AS age, pt.gender, pt.region_id, dx.disease, dx.dx_date, tx.first_fill, tx.span,
             (tx.patient_id IS NOT NULL) AS treated, (prev.patient_id IS NOT NULL) AS prevalent, (psp.patient_id IS NOT NULL) AS in_psp
      FROM pt JOIN dx USING(patient_id) LEFT JOIN tx USING(patient_id) LEFT JOIN prev USING(patient_id) LEFT JOIN psp USING(patient_id)
      WHERE {' AND '.join(w)}""", p)

def summarise(f: CohortFilter) -> dict:
    cur = db.connect().cursor(); cur.execute((db.SQL_DIR / "clean_prescriptions.sql").read_text()); _build(cur, f)
    q = lambda s: cur.execute(s).fetchdf()
    size = int(q("SELECT count(*) n FROM cohort").n[0])
    base = {"filters": {k: (str(v) if isinstance(v, date) else v) for k, v in f.__dict__.items()}, "criteria": criteria(f), "size": size,
            "privacy_note": f"No patient identifiers are returned; demographic cells smaller than {MIN_CELL} are suppressed."}
    if size == 0: return {**base, "empty": True}
    sup = lambda df, col: df.assign(**{col: df[col].where(df[col] >= MIN_CELL, None)})
    treated = int(q("SELECT count(*) n FROM cohort WHERE treated").n[0])
    new = int(q("SELECT count(*) n FROM cohort WHERE treated AND NOT prevalent").n[0]); existing = treated - new
    pers = int(q("SELECT count(*) n FROM cohort WHERE treated AND span >= 180").n[0])
    age = q("""SELECT CASE WHEN age < 30 THEN '<30' WHEN age < 45 THEN '30-44' WHEN age < 60 THEN '45-59' WHEN age < 75 THEN '60-74' ELSE '75+' END band, count(*) patients FROM cohort GROUP BY 1 ORDER BY 1""")
    gen = q("SELECT coalesce(gender,'Unknown') gender, count(*) patients FROM cohort GROUP BY 1 ORDER BY 2 DESC")
    geo = q("SELECT coalesce(r.region_name,'Unassigned') region, count(*) diagnosed, count(*) FILTER (WHERE treated) treated FROM cohort c LEFT JOIN regions r USING(region_id) GROUP BY 1 ORDER BY 2 DESC")
    trend = q("""SELECT date_trunc('month', first_fill)::DATE AS month, count(*) AS new_initiations FROM cohort WHERE treated AND NOT prevalent GROUP BY 1 ORDER BY 1""")
    trend["month"] = trend.month.astype(str)
    return {**base, "empty": False, "diagnosed": size, "treated": treated, "treated_pct": round(treated / size * 100, 1), "new_patients": new, "existing_patients": existing,
            "median_age": float(q("SELECT median(age) m FROM cohort").m[0]),
            "funnel": [{"stage": "Diagnosed", "patients": size}, {"stage": "Treated (2023-24)", "patients": treated}, {"stage": "Persistent >= 6 months", "patients": pers}],
            "age_bands": sup(age, "patients").to_dict("records"), "gender": sup(gen, "patients").to_dict("records"),
            "geography": geo.to_dict("records"), "monthly_trend": trend.to_dict("records"),
            "definitions": {"new_patients": "Treated patients with no initiation event before 2023-01-01", "existing_patients": "Treated patients already on therapy before 2023-01-01",
                            "persistent": "Supply span (first fill to end of last supply) >= 180 days"}}

def compare(a: CohortFilter, b: CohortFilter) -> dict:
    A, B = summarise(a), summarise(b)
    keys = ["size", "treated", "treated_pct", "new_patients", "existing_patients", "median_age"]
    rows = [{"metric": k, "cohort_a": A.get(k), "cohort_b": B.get(k), "difference": (round(A[k] - B[k], 1) if isinstance(A.get(k), (int, float)) and isinstance(B.get(k), (int, float)) else None)} for k in keys]
    return {"cohort_a": A, "cohort_b": B, "comparison": rows, "caveat": "Differences are descriptive; cohorts are not adjusted for confounders and differences are not tested for significance."}
