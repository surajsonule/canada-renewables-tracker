-- Question: did Alberta's pool price fall while demand grew?
-- Each year is compared with the same months of the year before, so 2026 (January to
-- November) is compared with January to November 2025, not with the whole of 2025.
WITH hourly AS (
    SELECT
        YEAR(date) AS year,
        MONTH(date) AS month,
        pool_price_cad_mwh AS price,
        ail_demand_mw AS demand
    FROM aeso_hourly
),
yearly AS (
    SELECT year, MAX(month) AS last_month, AVG(price) AS avg_price, AVG(demand) AS avg_demand
    FROM hourly
    GROUP BY year
),
year_before AS (
    -- the previous year, cut to the months the current year covers
    SELECT y.year, AVG(h.price) AS avg_price, AVG(h.demand) AS avg_demand
    FROM yearly y
    JOIN hourly h ON h.year = y.year - 1 AND h.month <= y.last_month
    GROUP BY y.year
)
SELECT
    y.year,
    ROUND(y.avg_price, 2) AS avg_price,
    ROUND(b.avg_price, 2) AS same_months_year_before_price,
    ROUND(100 * (y.avg_price / b.avg_price - 1), 1) AS price_change_pct,
    CAST(ROUND(y.avg_demand) AS INTEGER) AS avg_demand_mw,
    ROUND(100 * (y.avg_demand / b.avg_demand - 1), 1) AS demand_change_pct
FROM yearly y
LEFT JOIN year_before b USING (year)
ORDER BY y.year;
