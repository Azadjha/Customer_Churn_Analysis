-- churn_analysis.sql
-- SQL analysis queries compatible with SQLite and BigQuery.
-- Run in the notebooks or directly against data/churn.db

-- ── 1. Overall churn rate ───────────────────────────────────────────────
SELECT
    COUNT(*)                                    AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM telco;

-- ── 2. Churn by contract type ───────────────────────────────────────────
SELECT
    Contract,
    COUNT(*)                                             AS customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END)      AS churned,
    ROUND(100.0 * AVG(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END), 2) AS churn_pct
FROM telco
GROUP BY Contract
ORDER BY churn_pct DESC;

-- ── 3. Churn by internet service ────────────────────────────────────────
SELECT
    InternetService,
    COUNT(*)                                             AS customers,
    ROUND(100.0 * AVG(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END), 2) AS churn_pct,
    ROUND(AVG(MonthlyCharges), 2)                        AS avg_monthly
FROM telco
GROUP BY InternetService
ORDER BY churn_pct DESC;

-- ── 4. Churn by tenure bucket ───────────────────────────────────────────
SELECT
    CASE
        WHEN tenure BETWEEN 0  AND 11  THEN '0-11 mo'
        WHEN tenure BETWEEN 12 AND 23  THEN '12-23 mo'
        WHEN tenure BETWEEN 24 AND 35  THEN '24-35 mo'
        WHEN tenure BETWEEN 36 AND 47  THEN '36-47 mo'
        ELSE '48+ mo'
    END AS tenure_bucket,
    COUNT(*)                                             AS customers,
    ROUND(100.0 * AVG(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END), 2) AS churn_pct
FROM telco
GROUP BY tenure_bucket
ORDER BY MIN(tenure);

-- ── 5. Payment method churn analysis ───────────────────────────────────
SELECT
    PaymentMethod,
    COUNT(*)                                             AS customers,
    ROUND(100.0 * AVG(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END), 2) AS churn_pct
FROM telco
GROUP BY PaymentMethod
ORDER BY churn_pct DESC;

-- ── 6. Revenue at risk per contract segment ─────────────────────────────
SELECT
    Contract,
    COUNT(*)                                             AS at_risk_customers,
    ROUND(SUM(MonthlyCharges), 2)                        AS total_monthly_revenue,
    ROUND(AVG(MonthlyCharges), 2)                        AS avg_monthly
FROM telco
WHERE Churn = 'Yes'
GROUP BY Contract
ORDER BY total_monthly_revenue DESC;

-- ── 7. Senior citizen churn ─────────────────────────────────────────────
SELECT
    CASE WHEN SeniorCitizen = 1 THEN 'Senior' ELSE 'Non-Senior' END AS segment,
    COUNT(*)                                             AS customers,
    ROUND(100.0 * AVG(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END), 2) AS churn_pct
FROM telco
GROUP BY SeniorCitizen;

-- ── 8. Prediction history summary (SQLite churn.db) ────────────────────
SELECT
    risk_level,
    COUNT(*)                              AS count,
    ROUND(AVG(churn_probability), 3)      AS avg_prob,
    ROUND(AVG(monthly_charges), 2)        AS avg_monthly
FROM prediction_history
GROUP BY risk_level
ORDER BY avg_prob DESC;

