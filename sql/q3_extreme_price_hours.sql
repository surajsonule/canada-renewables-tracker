-- Question: how many hours a year does Alberta's pool price sit at $0, or rise above $500/MWh?
-- The price floor is $0/MWh, so "at $0" means a price of $0 or less. 2026 covers January to November.
SELECT
    YEAR(date) AS year,
    STRFTIME(MIN(date), '%b') || '–' || STRFTIME(MAX(date), '%b') AS months,
    COUNT(*) AS hours,
    COUNT(*) FILTER (WHERE pool_price_cad_mwh <= 0) AS hours_at_0,
    ROUND(100 * COUNT(*) FILTER (WHERE pool_price_cad_mwh <= 0) / COUNT(*), 1) AS share_at_0_pct,
    COUNT(*) FILTER (WHERE pool_price_cad_mwh > 500) AS hours_above_500,
    ROUND(100 * COUNT(*) FILTER (WHERE pool_price_cad_mwh > 500) / COUNT(*), 1)
        AS share_above_500_pct
FROM aeso_hourly
GROUP BY YEAR(date)
ORDER BY year;
