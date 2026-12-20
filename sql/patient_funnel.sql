-- Diagnosed -> treated funnel (distinct patients). Parameter: $1 = period start, $2 = period end
WITH dx AS (SELECT DISTINCT patient_id FROM diagnoses WHERE is_primary_indication AND diagnosis_date <= ?),
     tx AS (SELECT DISTINCT patient_id FROM rx_clean WHERE fill_date BETWEEN ? AND ?),
     persistent AS (
        SELECT patient_id FROM rx_clean GROUP BY patient_id
        HAVING max(fill_date + days_supply) - min(fill_date) >= 180)
SELECT (SELECT count(DISTINCT patient_id) FROM patients) AS registered,
       (SELECT count(*) FROM dx) AS diagnosed,
       (SELECT count(*) FROM tx WHERE patient_id IN (SELECT patient_id FROM dx)) AS treated,
       (SELECT count(*) FROM persistent WHERE patient_id IN (SELECT patient_id FROM tx)) AS persistent_6m;
