# Data Dictionary

_Demonstration environment using synthetic healthcare and commercial data. Not intended for clinical decision-making._


## `patients`

One row per fictional patient (25 duplicate rows injected as a DQ defect).

| Column | Description |
|---|---|
| `patient_id` | Fictional identifier (PT + 6 digits). Logical primary key. |
| `birth_year` | Year of birth (age is derived; no exact DOB stored). |
| `gender` | F / M; ~1.5% missing by design. |
| `region_id` | FK -> regions; ~0.6% missing by design. |
| `registration_date` | Date first registered in the data source. |

## `diagnoses`

Diagnoses per patient, primary indication plus comorbidities.

| Column | Description |
|---|---|
| `diagnosis_id` | Primary key. |
| `patient_id` | FK -> patients. |
| `icd_code` | ICD-10-style code; ~0.6% missing. |
| `disease` | Disease name (two fictional-demo indications plus comorbidities). |
| `diagnosis_date` | Date of diagnosis (35 injected dates after the data window). |
| `is_primary_indication` | True for the indication that makes the patient eligible for the therapy class. |

## `medical_claims`

Medical (non-pharmacy) claims.

| Column | Description |
|---|---|
| `claim_id` | Primary key. |
| `patient_id` | FK -> patients. |
| `claim_date` | Service date. |
| `procedure_code` | CPT/HCPCS-style code. |
| `provider_type` | Provider specialty. |
| `paid_amount_usd` | Paid amount; 20 negative values injected. |

## `prescriptions`

Pharmacy dispensing records, 2023-01-01 to 2024-12-31.

| Column | Description |
|---|---|
| `rx_id` | Primary key. |
| `patient_id` | FK -> patients (15 orphan keys injected). |
| `brand` | FK -> brand_reference (60 unmapped 'UNK-77' injected). |
| `fill_date` | Dispensing date (40 invalid future dates injected). |
| `days_supply` | Days covered (25 zeros injected). |
| `quantity` | Units dispensed (25 negative values injected). |
| `dispensing_channel` | Specialty / Retail / Mail Order. |

## `treatment_events`

Treatment lifecycle events.

| Column | Description |
|---|---|
| `event_id` | Primary key. |
| `patient_id` | FK -> patients. |
| `brand` | FK -> brand_reference (30 unmapped injected). |
| `event_type` | initiation, switch_stop, switch_start, discontinuation, dose_adjustment. |
| `event_date` | Event date. |
| `line_of_therapy` | 1 = first-line, 2+ = subsequent. |

## `specialty_pharmacy`

Specialty pharmacy referral and dispensing records.

| Column | Description |
|---|---|
| `sp_record_id` | Primary key. |
| `patient_id` | FK -> patients. |
| `rx_id` | FK -> prescriptions. |
| `sp_name` | Fictional specialty pharmacy. |
| `referral_date` | Referral received. |
| `dispense_date` | Dispensed (null if abandoned/on hold). |
| `status` | Dispensed / Abandoned / On Hold. |

## `psp_enrolment`

Patient support programme enrolments.

| Column | Description |
|---|---|
| `psp_id` | Primary key. |
| `patient_id` | FK -> patients. |
| `enrolment_date` | Enrolment date. |
| `program_type` | Programme type. |
| `status` | Active / Completed / Withdrawn. |

## `regions`

Fictional sales regions.

| Column | Description |
|---|---|
| `region_id` | Primary key. |
| `region_name` | Name. |
| `population_m` | Population in millions. |

## `sdoh`

Regional socioeconomic determinants.

| Column | Description |
|---|---|
| `region_id` | PK/FK -> regions. |
| `median_income_usd` | Median household income. |
| `pct_uninsured` | % uninsured. |
| `deprivation_index` | 0 (least) to 1 (most) deprived. |
| `urbanicity` | Urban / Suburban / Rural. |

## `brand_market`

Monthly whole-market brand sales by region (market view, not limited to the patient sample).

| Column | Description |
|---|---|
| `month` | First day of month. |
| `brand` | Brand name (fictional). |
| `company` | Manufacturer (fictional). |
| `region_id` | FK -> regions. |
| `units` | Units sold. |
| `sales_usd` | Net sales USD. |
| `new_patient_starts` | New patient starts (market-level). |

## `brand_reference`

Brand master / mapping table used to detect unmapped codes.

| Column | Description |
|---|---|
| `brand` | Primary key. |
| `company` | Manufacturer. |
| `therapy_class` | Class. |
| `list_price_30d_usd` | List price per 30 days. |
