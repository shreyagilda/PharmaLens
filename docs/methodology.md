# Methodology

_Demonstration environment using synthetic healthcare and commercial data. Not intended for clinical decision-making._

## Datasets and relationships
Eleven DuckDB tables (see Data Dictionary). `patients` is the hub: diagnoses, medical_claims, prescriptions, treatment_events, specialty_pharmacy and psp_enrolment reference `patient_id`; specialty_pharmacy also references `rx_id`; prescriptions and treatment_events reference `brand_reference`; patients/brand_market/sdoh reference `regions`. Only reference tables enforce foreign keys so injected defects can be detected rather than rejected at load.

## Analysis-ready prescriptions (`rx_clean`)
Prescriptions are kept in the database untouched. The `rx_clean` view excludes rows with fill dates outside 2023-01-01..2024-12-31, days_supply outside 1-180, quantity <= 0, unmapped brands, orphan patients, and collapses exact duplicates. Nothing is deleted; every exclusion is visible in Data Quality.

## Cohort rules
Cohort = patients with a valid primary-indication diagnosis on or before 2024-12-31 meeting all filters. Age = 2024 minus birth year. New patients = treated patients with no initiation event before 2023-01-01; existing = treated before 2023. Only aggregates are returned; demographic cells < 5 are suppressed.

## Core metrics
- **Diagnosed**: distinct patients with a valid primary diagnosis. **Treated**: distinct patients with >= 1 valid fill in the period.
- **Initiation**: first-ever fill in the data window, excluding prevalent patients (left-censoring).
- **Active at date D**: patient with a fill whose supply plus 45-day gap covers D.
- **Persistence**: line-1 treatment episodes lasting >= N months. An episode continues while the gap between end of supply (running maximum, so stockpiling is respected) and the next fill is <= the permissible gap (default 45 days, configurable 0-365). Denominator: episodes with at least N months of possible follow-up.
- **Discontinuation**: an episode whose end of supply + gap falls before 2024-12-31 and that has no successor episode.
- **Lines of therapy**: episodes ordered per patient; a new episode starts on a brand change or a gap above the permissible gap.
- **Switching**: transition from one brand's episode to a different brand's next episode. Percent denominator = closed (non-censored) episodes of the from-brand. Same-brand restarts after a gap are re-initiations, not switches.

## Adherence
- **PDC** = unique covered days / days in period. Overlapping supply is carried forward to the next uncovered day, so a day is never counted twice; maximum 1.0.
- **MPR** = total days' supply dispensed in period / days in period; may exceed 1.
- Edge cases: zero/negative supply ignored; invalid period returns null; empty fills give PDC 0. Both assume dispensed = taken.

## Market metrics
Unit/sales share = brand / sum of the five tracked brands. YoY compares the same months one year earlier (only when inside the data window); MoM compares the last month with the previous month. Market data are descriptive; associations are not causal.

## Forecasting
`active[t] = active[t-1] + initiations[t] - active[t-1] x attrition`. Initiations = recent 6-month mean compounded by the monthly initiation growth and annual market growth. Attrition = baseline implied monthly attrition scaled by (1 - chosen persistence)/(1 - observed persistence). Conservative/base/optimistic are fixed presets. This is transparent scenario arithmetic, not a validated or machine-learned forecast.

## Data-quality rules
18 automated checks: duplicates, missing critical fields, invalid dates, impossible quantities, unmapped brand codes, orphan foreign keys, inconsistent timelines. Each reports severity, affected records and remediation.

## AI Insights
Keyword intent detection routes to approved calculation templates (no LLM, no paid API). Unrecognised questions are declined. Every answer shows period, definition, numerator/denominator, sources and caveats.

## Known limitations
Synthetic data; two demonstration indications; 24-month window with left-censoring (early-2023 active counts ramp up); persistence differences between brands are not risk-adjusted; query history is in memory only; report history is file-based.
