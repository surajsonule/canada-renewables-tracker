-- Question: how has the price of battery storage capacity changed from one procurement to the next?
-- Prices are in $/MW-business day, weighted by contract capacity (MW), as IESO does.
WITH by_round AS (
    SELECT
        procurement,
        round_order,
        COUNT(*) AS projects,
        SUM(contract_capacity_mw) AS contract_mw,
        SUM(price * contract_capacity_mw) / SUM(contract_capacity_mw) AS avg_price
    FROM ieso_projects
    WHERE technology = 'Battery Storage' AND price IS NOT NULL
    GROUP BY procurement, round_order
)
SELECT
    procurement,
    projects,
    ROUND(contract_mw, 1) AS contract_mw,
    ROUND(avg_price, 2) AS weighted_avg_price,
    ROUND(100 * (avg_price / LAG(avg_price) OVER (ORDER BY round_order) - 1), 1)
        AS change_vs_previous_round_pct,
    ROUND(100 * (avg_price / FIRST_VALUE(avg_price) OVER (ORDER BY round_order) - 1), 1)
        AS change_vs_e_lt1_pct
FROM by_round
ORDER BY round_order;
