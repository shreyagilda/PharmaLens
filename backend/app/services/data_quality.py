"""Automated data-quality checks. Records are flagged and reported, never deleted."""
from .. import db

# (id, name, table, severity, affected-records SQL, total-records SQL, remediation)
CHECKS = [
 ("DQ01","Duplicate patient identifiers","patients","High",
  "SELECT count(*) - count(DISTINCT patient_id) FROM patients","SELECT count(*) FROM patients",
  "Deduplicate on patient_id at source; keep the most recently updated record."),
 ("DQ02","Duplicate prescription records (identical content, different rx_id)","prescriptions","High",
  "SELECT count(*) - count(DISTINCT (patient_id, brand, fill_date, days_supply, quantity, dispensing_channel)) FROM prescriptions","SELECT count(*) FROM prescriptions",
  "Collapse exact duplicates (done in the rx_clean analysis view); investigate feed double-loading."),
 ("DQ03","Missing gender","patients","Low","SELECT count(*) FROM patients WHERE gender IS NULL","SELECT count(*) FROM patients",
  "Report as 'Unknown' in demographics; request completion from data supplier."),
 ("DQ04","Missing region","patients","Medium","SELECT count(*) FROM patients WHERE region_id IS NULL","SELECT count(*) FROM patients",
  "Patients are excluded from regional views and counted as 'Unassigned'; review geocoding."),
 ("DQ05","Missing ICD code","diagnoses","Medium","SELECT count(*) FROM diagnoses WHERE icd_code IS NULL","SELECT count(*) FROM diagnoses",
  "Retain; disease name still populated. Back-fill from source coding tables."),
 ("DQ06","Prescription dates outside data window (2023-01-01 to 2024-12-31)","prescriptions","High",
  "SELECT count(*) FROM prescriptions WHERE fill_date IS NULL OR fill_date NOT BETWEEN DATE '2023-01-01' AND DATE '2024-12-31'","SELECT count(*) FROM prescriptions",
  "Excluded from analysis view; correct date at source."),
 ("DQ07","Diagnosis dates after data window","diagnoses","Medium",
  "SELECT count(*) FROM diagnoses WHERE diagnosis_date > DATE '2024-12-31'","SELECT count(*) FROM diagnoses",
  "Treat as invalid; patients keep diagnosed status only if another valid primary diagnosis exists."),
 ("DQ08","Impossible quantities (quantity <= 0 or days_supply outside 1-180)","prescriptions","High",
  "SELECT count(*) FROM prescriptions WHERE quantity <= 0 OR days_supply < 1 OR days_supply > 180","SELECT count(*) FROM prescriptions",
  "Excluded from adherence and persistence; validate against dispensing system."),
 ("DQ09","Negative claim payments","medical_claims","Medium","SELECT count(*) FROM medical_claims WHERE paid_amount_usd < 0","SELECT count(*) FROM medical_claims",
  "Confirm whether reversals; net against original claim before cost analysis."),
 ("DQ10","Unmapped brand codes in prescriptions","prescriptions","High",
  "SELECT count(*) FROM prescriptions WHERE brand NOT IN (SELECT brand FROM brand_reference)","SELECT count(*) FROM prescriptions",
  "Add mappings to brand_reference or exclude; unmapped rows are excluded from brand metrics."),
 ("DQ11","Unmapped brand codes in treatment events","treatment_events","Medium",
  "SELECT count(*) FROM treatment_events WHERE brand NOT IN (SELECT brand FROM brand_reference)","SELECT count(*) FROM treatment_events",
  "Same as DQ10."),
 ("DQ12","Orphan patient_id in prescriptions","prescriptions","Critical",
  "SELECT count(*) FROM prescriptions WHERE patient_id NOT IN (SELECT patient_id FROM patients)","SELECT count(*) FROM prescriptions",
  "Excluded from analysis; reconcile patient master."),
 ("DQ13","Orphan patient_id in diagnoses","diagnoses","Critical","SELECT count(*) FROM diagnoses WHERE patient_id NOT IN (SELECT patient_id FROM patients)","SELECT count(*) FROM diagnoses","Reconcile patient master."),
 ("DQ14","Orphan patient_id in medical_claims","medical_claims","Critical","SELECT count(*) FROM medical_claims WHERE patient_id NOT IN (SELECT patient_id FROM patients)","SELECT count(*) FROM medical_claims","Reconcile patient master."),
 ("DQ15","Orphan patient_id in treatment_events","treatment_events","Critical","SELECT count(*) FROM treatment_events WHERE patient_id NOT IN (SELECT patient_id FROM patients)","SELECT count(*) FROM treatment_events","Reconcile patient master."),
 ("DQ16","Orphan rx_id in specialty_pharmacy","specialty_pharmacy","High","SELECT count(*) FROM specialty_pharmacy WHERE rx_id NOT IN (SELECT rx_id FROM prescriptions)","SELECT count(*) FROM specialty_pharmacy","Reconcile prescription keys with specialty pharmacy feed."),
 ("DQ17","Orphan patient_id in psp_enrolment","psp_enrolment","High","SELECT count(*) FROM psp_enrolment WHERE patient_id NOT IN (SELECT patient_id FROM patients)","SELECT count(*) FROM psp_enrolment","Reconcile patient master."),
 ("DQ18","Inconsistent timeline: first fill before primary diagnosis","prescriptions","High",
  """SELECT count(*) FROM (SELECT p.patient_id FROM prescriptions p JOIN diagnoses d ON d.patient_id=p.patient_id AND d.is_primary_indication
     WHERE p.fill_date BETWEEN DATE '2023-01-01' AND DATE '2024-12-31' GROUP BY p.patient_id, d.diagnosis_id HAVING min(p.fill_date) < min(d.diagnosis_date))""",
  "SELECT count(DISTINCT patient_id) FROM prescriptions",
  "Review diagnosis date; patients flagged but retained (diagnosis may pre-date the available history)."),
]

def run_checks():
    results = []
    for cid, name, table, sev, aff_sql, tot_sql, fix in CHECKS:
        affected = int(db.query(aff_sql).iloc[0, 0]); total = int(db.query(tot_sql).iloc[0, 0])
        results.append({"id": cid, "name": name, "table": table, "severity": sev, "records_checked": total,
                        "affected_records": affected, "affected_pct": round(100 * affected / total, 2) if total else 0.0,
                        "status": "failed" if affected else "passed", "remediation": fix if affected else "None required."})
    failed = sum(r["status"] == "failed" for r in results)
    return {"total_checks": len(results), "passed": len(results) - failed, "failed": failed, "checks": results}
