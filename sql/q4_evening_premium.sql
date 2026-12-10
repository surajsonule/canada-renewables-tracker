-- Question: how much more are evening hours worth than the average hour, and is the gap changing?
-- Evening = hours beginning 17:00 to 20:00, Alberta time. The hour is read from the local
-- timestamp (for example "2023-01-01 17:00:00-07:00" -> 17).
WITH hourly AS (
    SELECT
        YEAR(date) AS year,
        CAST(SUBSTR(datetime, 12, 2) AS INTEGER) AS hour_beginning,
        pool_price_cad_mwh AS price
    FROM aeso_hourly
),
by_hour AS (
    SELECT year, hour_beginning, AVG(price) AS avg_price
    FROM hourly
    GROUP BY year, hour_beginning
)
SELECT
    h.year,
    ROUND(AVG(h.price), 2) AS avg_price,
    ROUND(AVG(h.price) FILTER (WHERE h.hour_beginning BETWEEN 17 AND 20), 2) AS evening_avg_price,
    ROUND(AVG(h.price) FILTER (WHERE h.hour_beginning BETWEEN 17 AND 20) / AVG(h.price), 1)
        AS evening_to_average_ratio,
    (SELECT ARG_MAX(b.hour_beginning, b.avg_price) FROM by_hour b WHERE b.year = h.year)
        AS most_expensive_hour,
    (SELECT ARG_MIN(b.hour_beginning, b.avg_price) FROM by_hour b WHERE b.year = h.year)
        AS cheapest_hour
FROM hourly h
GROUP BY h.year
ORDER BY h.year;
