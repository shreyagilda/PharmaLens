"""Executive overview metrics. Every figure comes from DuckDB queries; nothing is hardcoded."""
from datetime import date, timedelta
import pandas as pd
from .. import db
from . import treatment

DATA_START, DATA_END = date(2023, 1, 1), date(2024, 12, 31)
GAP = 45
OWN_BRAND = "Zentara"

def validate_period(start: date, end: date):
    if start > end: raise ValueError("start must be on or before end")
    if start < DATA_START or end > DATA_END: raise ValueError(f"period must fall within {DATA_START} and {DATA_END}")

def previous_period(start: date, end: date):
    n = (end - start).days + 1
    return start - timedelta(days=n), start - timedelta(days=1)

def initiations(start: date, end: date, region_id=None) -> int:
    df = db.query("""WITH ff AS (SELECT patient_id, min(fill_date) f FROM rx_clean GROUP BY 1),
        prev AS (SELECT DISTINCT patient_id FROM treatment_events WHERE event_type='initiation' AND event_date < DATE '2023-01-01')
        SELECT count(*) n FROM ff WHERE f BETWEEN ? AND ? AND patient_id NOT IN (SELECT patient_id FROM prev)""", [start, end])
    return int(df.n[0])

def active_at(d: date) -> int:
    return int(db.query("""SELECT count(DISTINCT patient_id) n FROM rx_clean
        WHERE fill_date <= ? AND fill_date + days_supply + ? >= ?""", [d, GAP, d]).n[0])

def kpis(start: date, end: date) -> dict:
    validate_period(start, end)
    q = lambda sql, p=None: db.query(sql, p).iloc[0, 0]
    diagnosed = int(q("""SELECT count(DISTINCT patient_id) FROM diagnoses WHERE is_primary_indication
                         AND diagnosis_date <= ? AND patient_id IN (SELECT patient_id FROM patients)""", [end]))
    treated = int(q("SELECT count(DISTINCT patient_id) FROM rx_clean WHERE fill_date BETWEEN ? AND ?", [start, end]))
    unique = int(q("SELECT count(DISTINCT patient_id) FROM patients"))
    mkt = db.query("""SELECT brand, sum(units) u FROM brand_market WHERE month BETWEEN ? AND ? GROUP BY 1""", [start.replace(day=1), end]).set_index("brand").u
    share = float(mkt.get(OWN_BRAND, 0) / mkt.sum() * 100) if mkt.sum() else None
    pers = treatment.persistence(GAP, 6)
    tot = pers.eligible.sum()
    return {"period": {"start": str(start), "end": str(end)}, "unique_patients": unique, "diagnosed_patients": diagnosed,
            "treated_patients": treated, "new_initiations": initiations(start, end), "active_treated_patients": active_at(end),
            "persistence_6m_pct": round(float(pers.persistent.sum() / tot * 100), 1) if tot else None,
            "persistence_denominator": int(tot), f"{OWN_BRAND.lower()}_market_share_pct": round(share, 1) if share is not None else None}

def kpis_with_comparison(start: date, end: date) -> dict:
    cur = kpis(start, end)
    ps, pe = previous_period(start, end)
    comparison = None
    if ps >= DATA_START:
        prev = kpis(ps, pe)
        comparison = {"period": prev["period"], "changes": {}}
        for k, v in cur.items():
            if isinstance(v, (int, float)) and k != "persistence_denominator" and isinstance(prev.get(k), (int, float)) and prev[k]:
                comparison["changes"][k] = {"previous": prev[k], "delta_pct": round((v - prev[k]) / prev[k] * 100, 1)}
    return {"current": cur, "previous_period": comparison}

def monthly_trends() -> list[dict]:
    ini = db.query("""WITH ff AS (SELECT patient_id, min(fill_date) f FROM rx_clean GROUP BY 1),
        prev AS (SELECT DISTINCT patient_id FROM treatment_events WHERE event_type='initiation' AND event_date < DATE '2023-01-01')
        SELECT date_trunc('month', f)::DATE m, count(*) initiations FROM ff WHERE patient_id NOT IN (SELECT patient_id FROM prev) GROUP BY 1""")
    ini = pd.Series(ini.initiations.values, index=pd.to_datetime(ini.m))
    rows = []
    for m in pd.date_range(DATA_START, DATA_END, freq="MS"):
        eom = (m + pd.offsets.MonthEnd(0)).date()
        rows.append({"month": str(m.date()), "new_initiations": int(ini.get(m, 0)), "active_patients": active_at(eom)})
    return rows

def funnel(start: date, end: date) -> list[dict]:
    validate_period(start, end)
    k = kpis(start, end)
    persistent = int(db.query("""SELECT count(*) FROM (SELECT patient_id FROM rx_clean WHERE fill_date <= ? GROUP BY 1
                                 HAVING max(fill_date + days_supply) - min(fill_date) >= 180)""", [end]).iloc[0, 0])
    steps = [("Registered", k["unique_patients"]), ("Diagnosed", k["diagnosed_patients"]), ("Treated in period", k["treated_patients"]), ("Persistent ≥ 6 months (to period end)", persistent)]
    return [{"stage": s, "patients": n, "pct_of_diagnosed": round(n / k["diagnosed_patients"] * 100, 1)} for s, n in steps]

def regional(start: date, end: date) -> list[dict]:
    validate_period(start, end)
    df = db.query("""WITH dx AS (SELECT DISTINCT patient_id FROM diagnoses WHERE is_primary_indication AND diagnosis_date <= ?),
        tx AS (SELECT DISTINCT patient_id FROM rx_clean WHERE fill_date BETWEEN ? AND ?),
        pt AS (SELECT DISTINCT ON (patient_id) patient_id, region_id FROM patients ORDER BY patient_id)
        SELECT coalesce(r.region_name,'Unassigned') region, count(*) FILTER (WHERE pt.patient_id IN (SELECT patient_id FROM dx)) diagnosed,
               count(*) FILTER (WHERE pt.patient_id IN (SELECT patient_id FROM tx)) treated
        FROM pt LEFT JOIN regions r USING(region_id) GROUP BY 1 ORDER BY 3 DESC""", [end, start, end])
    df["treatment_rate_pct"] = (df.treated / df.diagnosed.where(df.diagnosed > 0) * 100).round(1)
    return df.to_dict("records")

def treatment_distribution(start: date, end: date) -> list[dict]:
    validate_period(start, end)
    return db.query("""SELECT brand, count(DISTINCT patient_id) patients FROM rx_clean WHERE fill_date BETWEEN ? AND ? GROUP BY 1 ORDER BY 2 DESC""", [start, end]).to_dict("records")

def market_share_trend() -> list[dict]:
    df = db.query("""SELECT month::DATE AS month, brand, sum(units) AS units FROM brand_market GROUP BY 1,2""")
    df["share_pct"] = (df.units / df.groupby("month").units.transform("sum") * 100).round(2)
    df["month"] = df.month.astype(str)
    return df.to_dict("records")

def insights(start: date, end: date) -> list[dict]:
    """Descriptive insights computed from the data above. Associations only; no causal claims."""
    data = kpis_with_comparison(start, end); cur = data["current"]; out = []
    reg = regional(start, end); best = max((r for r in reg if r["diagnosed"] >= 50 and r["treatment_rate_pct"] is not None), key=lambda r: r["treatment_rate_pct"], default=None)
    worst = min((r for r in reg if r["diagnosed"] >= 50 and r["treatment_rate_pct"] is not None), key=lambda r: r["treatment_rate_pct"], default=None)
    out.append({"insight": f"{cur['treated_patients']:,} of {cur['diagnosed_patients']:,} diagnosed patients ({cur['treated_patients']/cur['diagnosed_patients']*100:.1f}%) filled a prescription in the period.", "source": "diagnoses, prescriptions", "caveat": "Treated share depends on the 2023-2024 data window; earlier treatment is not visible."})
    if best and worst and best["region"] != worst["region"]:
        out.append({"insight": f"Treated share of diagnosed patients ranges from {worst['treatment_rate_pct']}% ({worst['region']}) to {best['treatment_rate_pct']}% ({best['region']}).", "source": "patients, regions, prescriptions", "caveat": "Descriptive difference only; regional gaps are associated with, not shown to be caused by, access or demographic factors."})
    ch = (data["previous_period"] or {}).get("changes", {}).get("new_initiations")
    if ch: out.append({"insight": f"New initiations were {cur['new_initiations']:,} versus {ch['previous']:,} in the previous equal-length period ({ch['delta_pct']:+.1f}%).", "source": "prescriptions", "caveat": "Synthetic data; small periods are volatile."})
    return out
