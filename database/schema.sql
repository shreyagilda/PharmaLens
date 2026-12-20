-- PharmaLens DuckDB schema. Reference tables enforce FKs; transactional tables keep logical FKs
-- so that controlled data-quality defects (orphan keys, duplicates) can be loaded, detected and reported, never silently dropped.
CREATE TABLE regions (region_id INTEGER PRIMARY KEY, region_name VARCHAR NOT NULL, population_m DOUBLE);
CREATE TABLE sdoh (region_id INTEGER PRIMARY KEY REFERENCES regions(region_id), median_income_usd INTEGER, pct_uninsured DOUBLE, deprivation_index DOUBLE, urbanicity VARCHAR);
CREATE TABLE brand_reference (brand VARCHAR PRIMARY KEY, company VARCHAR, therapy_class VARCHAR, list_price_30d_usd INTEGER);
CREATE TABLE patients (patient_id VARCHAR, birth_year INTEGER, gender VARCHAR, region_id INTEGER, registration_date DATE);          -- logical PK patient_id (25 injected duplicates)
CREATE TABLE diagnoses (diagnosis_id VARCHAR PRIMARY KEY, patient_id VARCHAR, icd_code VARCHAR, disease VARCHAR, diagnosis_date DATE, is_primary_indication BOOLEAN);
CREATE TABLE medical_claims (claim_id VARCHAR PRIMARY KEY, patient_id VARCHAR, claim_date DATE, procedure_code VARCHAR, provider_type VARCHAR, paid_amount_usd DOUBLE);
CREATE TABLE prescriptions (rx_id VARCHAR PRIMARY KEY, patient_id VARCHAR, brand VARCHAR, fill_date DATE, days_supply INTEGER, quantity INTEGER, dispensing_channel VARCHAR);
CREATE TABLE treatment_events (event_id VARCHAR PRIMARY KEY, patient_id VARCHAR, brand VARCHAR, event_type VARCHAR, event_date DATE, line_of_therapy INTEGER);
CREATE TABLE specialty_pharmacy (sp_record_id VARCHAR PRIMARY KEY, patient_id VARCHAR, rx_id VARCHAR, sp_name VARCHAR, referral_date DATE, dispense_date DATE, status VARCHAR);
CREATE TABLE psp_enrolment (psp_id VARCHAR PRIMARY KEY, patient_id VARCHAR, enrolment_date DATE, program_type VARCHAR, status VARCHAR);
CREATE TABLE brand_market (month DATE, brand VARCHAR, company VARCHAR, region_id INTEGER, units INTEGER, sales_usd DOUBLE, new_patient_starts INTEGER);
CREATE INDEX ix_dx_patient ON diagnoses(patient_id);
CREATE INDEX ix_rx_patient ON prescriptions(patient_id);
CREATE INDEX ix_rx_date ON prescriptions(fill_date);
CREATE INDEX ix_ev_patient ON treatment_events(patient_id);
CREATE INDEX ix_claims_patient ON medical_claims(patient_id);
CREATE INDEX ix_sp_patient ON specialty_pharmacy(patient_id);
CREATE INDEX ix_psp_patient ON psp_enrolment(patient_id);
