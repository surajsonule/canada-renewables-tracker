-- Question: what is the weighted average contract price in each procurement, by technology?
-- IESO weights energy prices ($/MWh) by expected annual production (MWh) and capacity
-- prices ($/MW-business day) by contract capacity (MW). The two units are never mixed.
-- Projects without a price (Gichigami Wind, absent from the LT2e-1 price table) are left out.
SELECT
    procurement,
    technology,
    price_unit,
    COUNT(*) AS projects,
    CASE WHEN price_unit = '$/MWh' THEN 'expected MWh' ELSE 'contract MW' END AS weighted_by,
    ROUND(SUM(price * price_weight) / SUM(price_weight), 2) AS weighted_avg_price
FROM (
    SELECT
        *,
        CASE
            WHEN price_unit = '$/MWh' THEN expected_annual_production_mwh
            ELSE contract_capacity_mw
        END AS price_weight
    FROM ieso_projects
    WHERE price IS NOT NULL
)
GROUP BY procurement, round_order, technology, price_unit
ORDER BY round_order, technology;
