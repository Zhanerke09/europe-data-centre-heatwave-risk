-- name: average_annual_loss
SELECT stage, version, ROUND(AVG(loss_musd), 3) AS aal_musd
FROM annual_loss GROUP BY stage, version ORDER BY stage, version;

-- name: return_period_loss
-- 1-in-N loss = the loss exceeded in 1/N of simulated years
WITH ranked AS (
  SELECT stage, version, loss_musd,
         ROW_NUMBER() OVER (PARTITION BY stage, version ORDER BY loss_musd DESC) AS rnk,
         COUNT(*)     OVER (PARTITION BY stage, version) AS n
  FROM annual_loss)
SELECT stage, version,
       ROUND(MAX(CASE WHEN rnk = n / 10  THEN loss_musd END), 2) AS rp10_musd,
       ROUND(MAX(CASE WHEN rnk = n / 50  THEN loss_musd END), 2) AS rp50_musd,
       ROUND(MAX(CASE WHEN rnk = n / 100 THEN loss_musd END), 2) AS rp100_musd,
       ROUND(MAX(CASE WHEN rnk = n / 200 THEN loss_musd END), 2) AS rp200_musd
FROM ranked GROUP BY stage, version ORDER BY stage, version;

-- name: years_with_loss
SELECT stage, version, ROUND(100.0 * AVG(loss_musd > 0), 2) AS pct_years_with_loss
FROM annual_loss GROUP BY stage, version ORDER BY stage, version;
