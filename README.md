# Canadian Renewables Market Tracker

**Ontario procurement results and Alberta power prices, from public data to insight.**
A reproducible Python pipeline that turns IESO procurement PDFs and AESO hourly price
data into clean datasets, an Excel workbook, charts, a Power BI model and this brief.

**Interactive dashboard: [surajsonule.github.io/canada-renewables-tracker](https://surajsonule.github.io/canada-renewables-tracker/)**: key findings and charts you can filter by procurement, technology and year. It opens in any browser, with nothing to install.

*Version française : [README_FR.md](README_FR.md)*

Data as of December 2026: IESO results published April–July 2026; AESO hourly prices
January 2023 to November 2026.

---

## Key findings

1. **Ontario's LT2 Window 1 selected 1,955 MW**: 915 MW solar (47%), 640 MW battery
   storage and 400 MW wind. One selected energy-stream proponent did not sign its contract,
   so the energy stream contracted **2.37 TWh against a 3.0 TWh target**. IESO will add the
   shortfall to Window 2.
2. **LT2 energy contracts average $88.84/MWh** (13 projects, weighted by expected output),
   ranging from $71.74 to $99.90/MWh. Solar averages $86.71/MWh and the one contracted wind
   project $94.95/MWh.
3. **Battery storage capacity prices fell in each procurement**: $881.09 (E-LT1, 2023), then
   $672.32 (LT1), then **$563.48 per MW-business day (LT2c-1, 2026)**. That is 36% below E-LT1,
   as IESO also reports.
4. **Alberta's average pool price fell from $133.63/MWh (2023) to $33.84/MWh (2026,
   January–November)**, while average demand rose every year (9,851 MW to 10,490 MW).
5. **Oversupply hours replaced scarcity hours in Alberta.** Hours at a $0 price rose from 47
   (0.5% of the year) to 927 (11.6%), and hours above $500 fell from 606 to 85.
6. **The evening still pays.** Hours starting 17:00–20:00 averaged **2.0 times** the overall
   price in 2026 (1.7 times in 2023). That spread is the value a battery or a flexible load
   can capture.

---

## 1. Ontario: IESO long-term procurements

The IESO (Ontario's system operator) buys new supply through competitive requests for
proposals (RFPs) and offers long-term contracts:
- **Energy stream** (LT2e): contract prices are in **$/MWh**.
- **Capacity stream** (LT2c, LT1, E-LT1): resources available at peak times are paid in
  **$/MW-business day**.

These two units can never be compared or averaged together. This project keeps them apart
throughout.

### LT2 Window 1: what was selected

![LT2 Window 1 contract capacity by technology](outputs/charts/png/01_lt2_mw_by_technology.png)

| Stream | Projects | Contract capacity | Expected production | Weighted average price |
|---|---:|---:|---:|---:|
| LT2e-1 Energy, all selected (Apr 2026) | 14 | 1,315.1 MW | 3.02 TWh/yr | $87.80/MWh (IESO overview) |
| LT2e-1 Energy, in final price table (May 2026) | 13 | 1,115.1 MW | 2.37 TWh/yr | **$88.84/MWh** |
| LT2c-1 Capacity (Jul 2026) | 3 (all battery storage) | 640.0 MW | n/a | **$563.48/MW-business day** |

**Why two energy rows?**
- IESO's April 2026 results listed 14 projects. The May 2026 table with prices lists 13:
  **Gichigami Wind Project** (200 MW) is missing.
- In July 2026, IESO said one selected proponent "did not execute their awarded Contract",
  leaving the energy target about 628 GWh short.
- IESO does not name the project. Gichigami is the only one missing, and the numbers match
  (3.0 TWh target − 2.37 TWh contracted = 0.63 TWh), so it is very likely Gichigami.

All 17 selected LT2 projects have at least 50% Indigenous participation. 10 of the 14
energy projects are in Northern Ontario (IESO Northwest and Northeast zones).

### LT2e-1 contract prices

![LT2e-1 contract price per project](outputs/charts/png/02_lt2e1_project_prices.png)

- IESO weights the energy average by expected annual production (MWh). We reproduce its
  published averages exactly ($88.84 overall, $86.71 solar, $94.95 wind).
- IESO reports that Window 1's weighted average price ($87.80/MWh, April figure) is **21%
  lower than the 2016 Large Renewable Procurement** and **73% lower than the Feed-in Tariff
  (FIT) program** for wind and solar.

### Battery storage across three procurements

![Battery storage capacity prices across IESO procurements](outputs/charts/png/03_storage_capacity_prices.png)

- Capacity prices for battery storage, weighted by contract MW, fell from E-LT1 (2023) to
  LT1 to LT2c-1 (2026).
- Our numbers reproduce IESO's statement that the LT2c-1 battery price is 36% below E-LT1 and
  16% below LT1.
- Each RFP has its own contract terms and rules, so this is a trend in winning bids, not a
  like-for-like cost index.

---

## 2. Alberta: AESO pool prices, 2023–2026

Alberta has an energy-only market: generators earn the hourly **pool price**. That price is
capped at $1,000/MWh and has a floor of $0/MWh.

![Alberta monthly average pool price](outputs/charts/png/04_aeso_monthly_price.png)

| Year | Average pool price | Change vs same period a year earlier | Hours at $0 | Hours above $500 | Average demand |
|---|---:|---:|---:|---:|---:|
| 2023 | $133.63/MWh | n/a | 47 | 606 | 9,851 MW |
| 2024 | $62.78/MWh | −53.0% | 376 | 195 | 10,112 MW |
| 2025 | $43.68/MWh | −30.4% | 713 | 138 | 10,316 MW |
| 2026 (Jan–Nov) | $33.84/MWh | −23.3% (vs Jan–Nov 2025: $44.11) | 927 | 85 | 10,490 MW |

Our 2023 and 2024 averages match AESO's published annual averages to the cent.

![Hours at $0 and above $500 per year](outputs/charts/png/05_aeso_price_extremes.png)

![Average pool price by hour of day](outputs/charts/png/06_aeso_hour_of_day.png)

- In every year, prices peak in the hours starting 17:00–19:00 and are lowest at 03:00.
- The daily shape has kept its evening peak while the overall level has fallen. In relative
  terms, the evening hours have become *more* valuable: 2.0 times the average in 2026,
  against 1.7 times in 2023.

**What this means (analysis, not a forecast):**
- Falling prices with rising demand point to supply growing faster than load. This project
  does not measure supply, so the cause is not tested here.
- For merchant (uncontracted) wind and solar, more hours at $0 means more hours of output
  that earn nothing.
- For storage and flexible demand, a persistent evening premium is the opportunity.

---

## 3. Market context

| Topic | Status | Source |
|---|---|---|
| **IESO LT2 program** | Several windows targeting 14 TWh of energy and 1,600 MW of capacity in total, on 20-year contracts. Ontario's demand could grow by as much as 90% by 2050 (IESO). | IESO LT2 Window 1 overview, April 2026 |
| **LT2 Window 2** | Final RFP and contracts expected **Q1 2027**, proposals Q2/Q3 2027, contract awards Q1 2028, commercial operation 2032. IESO calls these "approximate and subject to change". First window open to repowered facilities. Preliminary energy target 1–3 TWh, raised to cover the Window 1 shortfall. | IESO, LT2 Window 2 community engagement, July 8, 2026 |
| **Alberta market redesign (REM)** | AESO's Restructured Energy Market: "Mid-2027: Implementation ... begins". Adds **locational marginal pricing** (prices vary by location) and an enhanced day-ahead market for operating reserves. Full go-live date: **to verify**. | AESO REM overview and final design (August 2025) |
| **Alberta Time** | Since November 1, 2026 Alberta stays on UTC−6 all year (no more fall-back hour). The pipeline handles this. | Government of Alberta; IANA tzdata 2026f |
| **Federal Clean Technology ITC** | Refundable investment tax credit of **up to 30%** for eligible property (including solar, wind and fixed-location energy storage) available for use until the end of 2033. 10 points lower if the labour requirements are not met. | Canada Revenue Agency |
| **Federal Clean Electricity ITC** | Refundable credit of **up to 15%** of the capital cost of eligible clean electricity property. Available since **Bill C-15 received Royal Assent on March 26, 2026**. | Canada Revenue Agency |

Full references, with URLs and access dates, are in [data/SOURCES.md](data/SOURCES.md).

---

## 4. Data and method

### Sources
- **IESO results** (6 PDFs): LT2e-1 April and May 2026, LT2c-1 July 2026, the LT2 Window 1
  overview, the LT1 results table and the E-LT1 results (2023).
- **AESO** Energy Trading System, *Historical Pool Price* report: 34,319 hourly prices and
  Alberta Internal Load (demand), January 2023 to November 2026.

The raw files are committed in `data/raw/` and never edited. Every file is listed in
[data/SOURCES.md](data/SOURCES.md).

### Pipeline

```
00_download_data.py   download raw files (skips files already present)
01_extract_ieso.py    read the tables out of the IESO PDFs
02_clean_ieso.py      clean, standardize and combine the IESO projects
03_clean_aeso.py      build a complete hourly timeline, then monthly and annual tables
04_build_excel.py     Excel workbook with live formulas
05_build_charts.py    PNG and interactive HTML charts
06_prepare_powerbi.py Power BI star schema, theme and expected values
07_build_powerbi_report.py  Power BI report as a project (PBIP): model, DAX measures, 3 pages
08_build_duckdb.py    DuckDB database and the SQL analysis queries
09_build_dashboard.py web dashboard (docs/index.html), published with GitHub Pages
```

### Things that needed care
- **PDF tables without vertical lines.** IESO's PDFs draw only horizontal rules, so standard
  table detection finds nothing. The script reads the column edges from the rule segments and
  rebuilds each table (`01_extract_ieso.py`).
- **Two price units and two weighting methods.**
  - Energy averages are weighted by expected MWh.
  - Capacity averages are weighted by contract MW. For E-LT1 this uses the higher of summer
    and winter capacity: only winter capacity reproduces IESO's $1,093.22 gas average.
  - The Excel workbook and the Power BI measure refuse to average across units.
- **Alberta time.** AESO labels hours by "hour ending" in local time:
  - In spring the hour HE02 does not exist.
  - In autumn the repeated hour appears as "02*".
  - Since November 2026 there is no autumn change at all.
  - The pipeline converts every label to an exact timestamp and keeps UTC as the unique key.
    Tests check every clock-change day.
- **Never invent data.** Missing hours stay empty, never filled in. Unclear facts are marked
  "to verify". A derived number (for example, a back-calculated price) is labelled as an
  estimate and is not stored in the dataset.

### Validation: published figures reproduced exactly

| Check | Our result | Published figure |
|---|---|---|
| LT2e-1 totals, April (14 projects) | 1,315.10 MW; 3,020,156.91 MWh | Same (IESO overview) |
| LT2e-1 weighted average price, May (13 projects) | $88.84/MWh (solar $86.71, wind $94.95) | Same (IESO results table) |
| LT2c-1 weighted average price | $563.48/MW-business day | Same |
| LT1 storage weighted average price | $672.32/MW-business day | Same |
| E-LT1 storage and gas weighted average prices | $881.09 and $1,093.22/MW-business day | Same |
| LT2c-1 storage price vs E-LT1 and LT1 | 36% and 16% lower | IESO: 36% and 16% lower |
| AESO annual average pool price 2023 and 2024 | $133.63 and $62.78/MWh | Same (AESO 2024 Annual Market Statistics) |

These checks run as automated tests: **172 `pytest` tests** cover the extraction, cleaning,
time handling, the Excel formulas, the charts, the Power BI tables and the Power BI report.

### Power BI report

The report is written as code by `07_build_powerbi_report.py`, as a Power BI Project (PBIP):
the data model in TMDL and the pages in PBIR, both plain text. It was opened in Power BI
Desktop (November 2026) and every measure was checked against
[EXPECTED_VALUES.md](powerbi/EXPECTED_VALUES.md): all values match.

| Ontario procurement (LT2e-1 selected) | Battery storage prices | Alberta pool price (2026 selected) |
|---|---|---|
| ![Ontario procurement page](powerbi/screenshots/page1.png) | ![Battery storage page](powerbi/screenshots/page2.png) | ![Alberta pool price page](powerbi/screenshots/page3.png) |

To open it: [powerbi/Canada_Renewables_Tracker.pbip](powerbi/Canada_Renewables_Tracker.pbip)
→ **Home → Refresh** (the data loads from this repository on GitHub). Details in
[POWER_BI_GUIDE.md](powerbi/POWER_BI_GUIDE.md).

### SQL analysis (DuckDB)

`08_build_duckdb.py` also loads the processed tables into a DuckDB database (`data/tracker.duckdb`, a SQL database in a single file, rebuilt on every run). Five market questions are answered in SQL. Each query is in [sql/](sql/) and its result in [sql/results/](sql/results/); tests check every result against the figures validated above.

**1. What is the weighted average contract price in each procurement, by technology?** Within each procurement, solar was cheaper than wind (LT2e-1) and battery storage cheaper than gas (E-LT1 and LT1).

<details><summary>Query (<code>sql/q1_weighted_price_by_technology.sql</code>)</summary>

```sql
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
```

</details>

| Procurement | Technology | Price unit | Projects | Weighted by | Weighted avg price |
|---|---|---|---|---|---|
| E-LT1 | Battery Storage | $/MW-business day | 15 | contract MW | 881.09 |
| E-LT1 | Gas | $/MW-business day | 2 | contract MW | 1,093.22 |
| LT1 | Battery Storage | $/MW-business day | 10 | contract MW | 672.32 |
| LT1 | Gas | $/MW-business day | 2 | contract MW | 1,679.52 |
| LT1 | Other | $/MW-business day | 1 | contract MW | 2,380.0 |
| LT2e-1 | Solar | $/MWh | 12 | expected MWh | 86.71 |
| LT2e-1 | Wind | $/MWh | 1 | expected MWh | 94.95 |
| LT2c-1 | Battery Storage | $/MW-business day | 3 | contract MW | 563.48 |

**2. How has the price of battery storage capacity changed from one procurement to the next?** Each round was cheaper than the one before: −23.7% from E-LT1 to LT1, then −16.2% to LT2c-1, or −36.0% in all.

<details><summary>Query (<code>sql/q2_storage_price_trend.sql</code>)</summary>

```sql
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
```

</details>

| Procurement | Projects | Contract MW | Weighted avg price ($/MW-business day) | Change vs previous round (%) | Change vs E-LT1 (%) |
|---|---|---|---|---|---|
| E-LT1 | 15 | 881.7 | 881.09 | n/a | 0.0 |
| LT1 | 10 | 1,784.2 | 672.32 | −23.7 | −23.7 |
| LT2c-1 | 3 | 640.0 | 563.48 | −16.2 | −36.0 |

**3. How many hours a year does Alberta's pool price sit at $0, or rise above $500/MWh?** Hours at $0 rose from 0.5% of the year to 11.6%, while hours above $500 fell from 6.9% to 1.1%.

<details><summary>Query (<code>sql/q3_extreme_price_hours.sql</code>)</summary>

```sql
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
```

</details>

| Year | Months | Hours | Hours at $0 | Share at $0 (%) | Hours above $500 | Share above $500 (%) |
|---|---|---|---|---|---|---|
| 2023 | Jan–Dec | 8,760 | 47 | 0.5 | 606 | 6.9 |
| 2024 | Jan–Dec | 8,784 | 376 | 4.3 | 195 | 2.2 |
| 2025 | Jan–Dec | 8,760 | 713 | 8.1 | 138 | 1.6 |
| 2026 | Jan–Nov | 8,015 | 927 | 11.6 | 85 | 1.1 |

**4. How much more are evening hours worth than the average hour, and is the gap changing?** Evening hours (beginning 17:00 to 20:00) were worth 1.7 to 2.1 times the average hour. The most expensive hour moved from 17:00 to 19:00, and 03:00 was always the cheapest.

<details><summary>Query (<code>sql/q4_evening_premium.sql</code>)</summary>

```sql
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
```

</details>

| Year | Avg price ($/MWh) | Evening avg price ($/MWh) | Evening ÷ average | Most expensive hour (beginning) | Cheapest hour (beginning) |
|---|---|---|---|---|---|
| 2023 | 133.63 | 228.89 | 1.7 | 17 | 3 |
| 2024 | 62.78 | 112.37 | 1.8 | 18 | 3 |
| 2025 | 43.68 | 92.32 | 2.1 | 19 | 3 |
| 2026 | 33.84 | 68.71 | 2.0 | 19 | 3 |

**5. Did Alberta's pool price fall while demand grew?** Yes. The average price fell every year (−53.0%, −30.4%, −23.3%) while average demand grew by 2.0% to 2.8% a year.

<details><summary>Query (<code>sql/q5_price_vs_demand.sql</code>)</summary>

```sql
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
```

</details>

| Year | Avg price ($/MWh) | Same months, year before ($/MWh) | Price change (%) | Avg demand (MW) | Demand change (%) |
|---|---|---|---|---|---|
| 2023 | 133.63 | n/a | n/a | 9,851 | n/a |
| 2024 | 62.78 | 133.63 | −53.0 | 10,112 | 2.7 |
| 2025 | 43.68 | 62.78 | −30.4 | 10,316 | 2.0 |
| 2026 | 33.84 | 44.11 | −23.3 | 10,490 | 2.8 |

---

## 5. Limitations

- **Gichigami Wind:** "very likely" the project that did not sign. That is our inference;
  IESO does not name it.
- **Storage technology:** IESO's storage tables do not name the technology. All storage
  projects are classified as battery storage; for 3 E-LT1 projects whose names do not say
  so, this is an assumption (to verify).
- **2026 is a partial year** (January–November). Year-on-year comparisons for 2026 use the
  same months of 2025.
- **Different contracts:** prices from different RFPs reflect different contract terms, so
  compare them with care.
- **No forecasts:** this project describes published results and past prices. It does not
  forecast prices or model project revenues.

---

## 6. Roadmap

The tracker covers two markets from published files, refreshed by hand. The next steps
make the data fresher, explain the price trends rather than only describe them, and widen
the coverage to more provinces.

**Fresher data**
- **Monthly automatic refresh:** a scheduled GitHub Actions workflow downloads the latest
  AESO prices, rebuilds every output and runs the tests. The tracker stays current, and a
  failed check stops a faulty update from being published.
- **Live AESO data through its API:** reading prices from AESO's public API instead of the
  historical report removes the download step and allows updates more often than monthly.
- **App with on-demand refresh:** a small app fetches the latest AESO prices when the user
  asks and updates the charts, with no need to run the pipeline locally.

**Deeper analysis**
- **Supply-side data:** AESO generation by fuel type and AESO's connection project list
  show how much wind, solar and storage has come online and how much is still waiting to
  connect. They test how far new supply explains the fall in Alberta pool prices.

**Wider coverage**
- **Hydro-Québec and BC Hydro procurements:** adding their calls for tenders and calls for
  power allows the same price and technology comparisons across Ontario, Quebec and
  British Columbia.
- **Map of procured project locations:** placing each project by municipality and zone
  shows where new capacity is being built and how it is spread across Ontario's
  electrical zones.

---

## 7. Outputs

| Output | Where | Open with |
|---|---|---|
| Clean datasets | [data/processed/](data/processed/) (`ieso_lt2_projects.csv`, `ieso_lt1_elt1_projects.csv`, `aeso_pool_price_*.csv`) | Excel, any CSV tool |
| Data-quality reports | [DATA_QUALITY_IESO.md](data/processed/DATA_QUALITY_IESO.md), [DATA_QUALITY_AESO.md](data/processed/DATA_QUALITY_AESO.md) | Any Markdown viewer |
| Excel workbook | [outputs/excel/Canada_Renewables_Tracker.xlsx](outputs/excel/Canada_Renewables_Tracker.xlsx): summary, project tables, pivot by technology, AESO monthly, sources | Excel |
| Charts | [outputs/charts/png/](outputs/charts/png/) (static), [outputs/charts/html/](outputs/charts/html/) (interactive) | Image viewer, browser |
| Power BI | [Canada_Renewables_Tracker.pbip](powerbi/Canada_Renewables_Tracker.pbip): the 3-page report; [powerbi/tables/](powerbi/tables/): star-schema tables; [POWER_BI_GUIDE.md](powerbi/POWER_BI_GUIDE.md) (DAX measures); [EXPECTED_VALUES.md](powerbi/EXPECTED_VALUES.md); [screenshots](powerbi/screenshots/) | Power BI Desktop |
| SQL | [sql/](sql/): 5 analysis queries; [sql/results/](sql/results/): their results; `data/tracker.duckdb` (built locally) | DuckDB, any SQL tool |
| Web dashboard | [docs/index.html](docs/index.html), published at [the dashboard link](https://surajsonule.github.io/canada-renewables-tracker/): key findings and filterable charts, data inside the page | Any browser |

---

## 8. How to run

Requirements: Python 3.11 or later and Git. The commands are for Windows PowerShell.

```powershell
git clone https://github.com/surajsonule/canada-renewables-tracker.git
cd canada-renewables-tracker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python run_all.py      # rebuild all processed data and outputs from data/raw/
pytest                 # run the 172 data-quality tests
python run_all.py --test   # both in one step
```

The raw data is already in the repository, so no download is needed.
`python run_all.py --download` first fetches any raw file that is missing (it skips existing
ones); note that `ieso.ca` may be unreachable from outside Canada.

Rebuilding unchanged data gives byte-identical outputs, so `git status` shows only real
changes.

---

## 9. Project structure

```
data/raw/            original files, never edited (ieso/, aeso/)
data/processed/      clean CSVs and data-quality reports
data/SOURCES.md      every source: URL, publisher, date accessed
scripts/             numbered pipeline scripts (00 to 09)
notebooks/           exploration notebooks
tests/               pytest data-quality tests
outputs/excel/       Excel workbook
outputs/charts/      PNG and HTML charts
powerbi/             Power BI report (.pbip), tables, theme, guide and screenshots
sql/                 SQL analysis queries (DuckDB) and their results
docs/                web dashboard (one page, published with GitHub Pages)
run_all.py           rebuilds everything in order
```

Built with pandas, pdfplumber, openpyxl, matplotlib, plotly and pytest. Code style is
checked with Ruff.

---

## 10. Licence and data terms

- **Code** (scripts, tests, notebooks): MIT licence, see [LICENSE](LICENSE).
- **Data**: the files in `data/raw/`, and data derived from them, belong to their
  publishers and are **not** covered by the MIT licence. They are reproduced unmodified for
  non-commercial, educational use under the IESO and AESO website terms. Required copyright
  notices: [DATA_NOTICE.md](DATA_NOTICE.md).
