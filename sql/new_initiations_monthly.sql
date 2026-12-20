-- New treatment initiations = first-ever fill in the data window per patient, excluding patients whose first
-- recorded initiation event pre-dates the window (prevalent patients; left-censoring documented).
WITH first_fill AS (
  SELECT patient_id, min(fill_date) AS first_fill FROM rx_clean GROUP BY patient_id),
prevalent AS (
  SELECT DISTINCT patient_id FROM treatment_events
  WHERE event_type = 'initiation' AND event_date < DATE '2023-01-01')
SELECT date_trunc('month', first_fill)::DATE AS month, count(*) AS initiations
FROM first_fill WHERE patient_id NOT IN (SELECT patient_id FROM prevalent)
GROUP BY 1 ORDER BY 1;
