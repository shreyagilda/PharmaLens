-- Analysis-ready prescriptions: excludes (but never deletes) invalid rows; exact duplicates collapsed to one.
-- Exclusion rules are surfaced in data-quality checks.
CREATE OR REPLACE TEMP VIEW rx_clean AS
SELECT DISTINCT ON (patient_id, brand, fill_date, days_supply, quantity, dispensing_channel)
       rx_id, patient_id, brand, fill_date, days_supply, quantity, dispensing_channel
FROM prescriptions p
WHERE fill_date BETWEEN DATE '2023-01-01' AND DATE '2024-12-31'
  AND days_supply BETWEEN 1 AND 180 AND quantity > 0
  AND brand IN (SELECT brand FROM brand_reference)
  AND patient_id IN (SELECT patient_id FROM patients)
ORDER BY patient_id, brand, fill_date, days_supply, quantity, dispensing_channel, rx_id;
