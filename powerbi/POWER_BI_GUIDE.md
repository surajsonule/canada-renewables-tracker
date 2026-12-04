# Power BI guide: Canadian Renewables Market Tracker

This guide builds a 3-page Power BI report from the tables in `powerbi/tables/`.
It takes about 45-60 minutes the first time. Every number the report should show is
listed in [`EXPECTED_VALUES.md`](EXPECTED_VALUES.md), so you can check your work.

The tables are rebuilt by `python scripts/06_prepare_powerbi.py` (or `python run_all.py`).
After a rebuild, open the report and click **Home → Refresh**.

---

## 0. Install Power BI Desktop

Power BI Desktop is free and runs on Windows. Install it from the **Microsoft Store**
(search "Power BI Desktop"); the Store version updates itself. No account is needed
to build and save a report on your computer.

---

## 1. The data model (star schema)

```
                    dim_procurement (4 rows)          dim_technology (5 rows)
                    key: procurement                  key: technology
                              \                          /
                               1                        1
                                \                      /
                                 *                    *
                              fact_ieso_projects (47 rows)

  dim_date (1,430 rows) 1 ──── * fact_aeso_hourly (34,319 rows)
  key: date                      key: datetime_utc
```

- **Fact tables** hold the numbers: one row per project, one row per hour.
- **Dimension tables** describe them, and are what you filter and group by.
- `1 ── *` is a **one-to-many** relationship: one procurement has many projects.
  Filters flow from the "1" side to the "*" side (from dimensions to facts).

| Table | One row per | Key columns |
|---|---|---|
| `fact_ieso_projects` | selected project (E-LT1, LT1, LT2e-1, LT2c-1) | `project_id` (unique), `procurement`, `technology` |
| `fact_aeso_hourly` | hour of Alberta pool price, Jan 2023 to Nov 2026 | `datetime_utc` (unique), `date` |
| `dim_procurement` | procurement: price unit, weighting method, source document | `procurement` |
| `dim_technology` | technology: chart colour, sort order | `technology` |
| `dim_date` | calendar day | `date` |

Notes on the columns:
- `price` is in **two different units**: `$/MWh` (energy, LT2e-1) and `$/MW-business day`
  (capacity, the other three). The `price_unit` column says which. The measures below
  refuse to average across the two units.
- `indigenous_participation` is a fraction (0.51 = 51%). Format it as a percentage.
- `datetime_local` is Alberta clock time. It is **not unique**: on fall-back days 01:00
  happens twice (once at `utc_offset` -06:00, then at -07:00). `datetime_utc` is unique.
- Two ways to say which hour of the day:
  - `hour_beginning` (0-23): when the hour starts, on the local clock. 17 = 17:00-18:00.
  - AESO's **hour ending** convention: `hour_ending` (1-24) and `hour_ending_label`
    ("HE01"-"HE24"). HE18 = 17:00-18:00. On fall-back days the repeated hour is
    "HE02*" (`is_repeated_hour` = True). On spring-forward days there is no HE02, and
    HE03 starts at 01:00 (the clock jumps from 02:00 to 03:00).
  - The "HE" prefix keeps the label as text, so Power BI never tries to read "02*" as a
    number. `date` + `hour_ending_label` is unique: it is AESO's own way to identify an hour.
- 2026 covers January to November only. `dim_date[year_label]` shows "2026 (Jan-Nov)".

---

## 2. Load the tables

1. Open Power BI Desktop → **Blank report**.
2. **Home → Get data → Text/CSV** → select `powerbi/tables/fact_ieso_projects.csv` → **Transform Data**.
   (Repeat for the other four CSV files, or use **Home → New source → Text/CSV** inside Power Query.)
3. In the Power Query editor, check each column's type (the icon left of the column name).
   Click the icon to change it. Power BI usually guesses right; fix any that differ:

| Table | Column | Type |
|---|---|---|
| fact_ieso_projects | `project_id`, `procurement`, `stream`, `listing_status`, `category`, `storage_subcategory`, `proponent`, `project_name`, `technology`, `price_unit`, `indigenous_communities`, `municipality`, `closest_city_town`, `zone`, `source_file` | Text |
| | `contract_capacity_mw`, `expected_annual_production_mwh`, `price`, `indigenous_participation` | Decimal number |
| | `has_price` | True/False |
| fact_aeso_hourly | `datetime_utc`, `datetime_local` | Date/Time |
| | `utc_offset`, `hour_ending_label` | Text |
| | `date` | Date |
| | `hour_beginning`, `hour_ending` | Whole number |
| | `is_repeated_hour` | True/False |
| | `pool_price_cad_mwh`, `ail_demand_mw` | Decimal number |
| dim_procurement | `document_date` | Date |
| | `procurement_sort` | Whole number |
| | all other columns | Text |
| dim_technology | `technology_sort` | Whole number; others Text |
| dim_date | `date`, `month_start` | Date |
| | `year`, `month_number`, `day_of_week_number` | Whole number |
| | `is_weekend`, `is_full_year` | True/False |
| | `quarter`, `month_name`, `year_month`, `day_name`, `year_label` | Text |

4. **Home → Close & Apply.**

> **If numbers load as text or are 100x too big:** your Windows region may use a comma
> as the decimal separator. In Power Query, right-click the column → **Change Type →
> Using Locale…** → choose the type and **English (Canada)**.

---

## 3. Relationships

1. Open the **Model view** (third icon on the left).
2. Power BI may have created some relationships automatically. Make sure there are
   exactly these three (delete any others: right-click the line → **Delete**):

| From (many, *) | To (one, 1) | Cross-filter direction |
|---|---|---|
| `fact_ieso_projects[procurement]` | `dim_procurement[procurement]` | Single |
| `fact_ieso_projects[technology]` | `dim_technology[technology]` | Single |
| `fact_aeso_hourly[date]` | `dim_date[date]` | Single |

   To create one: drag the column from the fact table onto the matching column of the
   dimension table. Double-click a line to check its settings.

3. **Mark the date table:** select `dim_date` → **Table tools → Mark as date table** →
   choose the `date` column. (Needed for time-intelligence functions like
   `SAMEPERIODLASTYEAR`.)

4. **Sort text columns in the right order** (otherwise they sort alphabetically):
   select the column in the **Data pane**, then **Column tools → Sort by column**:

| Column | Sort by |
|---|---|
| `dim_procurement[procurement]` | `procurement_sort` |
| `dim_technology[technology]` | `technology_sort` |
| `dim_date[month_name]` | `month_number` |
| `dim_date[day_name]` | `day_of_week_number` |

5. Hide the key and sort columns of fact tables from report view (right-click → **Hide in
   report view**): `fact_ieso_projects[procurement]`, `fact_ieso_projects[technology]`,
   `fact_aeso_hourly[date]`. Always use the dimension columns in visuals instead.
   This avoids filters that do not reach the other tables.

---

## 4. Measures (DAX)

Put all measures in their own table so they are easy to find:
**Home → Enter data** → name the table `_Measures` → **Load**. Then select `_Measures`
in the Data pane, and for each measure below: **Home → New measure**, paste the code,
press Enter, and set the format in **Measure tools** (Format column of the tables below).
When the table has at least one measure, delete its `Column1`.

### 4.1 IESO procurement measures

```dax
Projects = COUNTROWS ( fact_ieso_projects )
```

```dax
Contract MW = SUM ( fact_ieso_projects[contract_capacity_mw] )
```

```dax
Expected Annual MWh = SUM ( fact_ieso_projects[expected_annual_production_mwh] )
```

```dax
Projects With Price =
CALCULATE ( [Projects], fact_ieso_projects[has_price] = TRUE () )
```

```dax
Share Of MW =
DIVIDE (
    [Contract MW],
    CALCULATE ( [Contract MW], REMOVEFILTERS ( dim_technology ) )
)
```

```dax
Price Unit =
CALCULATE (
    SELECTEDVALUE ( fact_ieso_projects[price_unit], "Mixed units: select one stream" ),
    fact_ieso_projects[has_price] = TRUE ()
)
```

```dax
Weighted Avg Price =
-- IESO's method: energy prices weighted by expected annual MWh,
-- capacity prices weighted by contract MW. Only projects with a published price.
-- Returns BLANK if the selection mixes $/MWh and $/MW-business day.
VAR PricedProjects =
    FILTER ( fact_ieso_projects, fact_ieso_projects[has_price] = TRUE () )
VAR Unit =
    CALCULATE (
        SELECTEDVALUE ( fact_ieso_projects[price_unit] ),
        fact_ieso_projects[has_price] = TRUE ()
    )
VAR EnergyAverage =
    DIVIDE (
        SUMX ( PricedProjects, fact_ieso_projects[price] * fact_ieso_projects[expected_annual_production_mwh] ),
        SUMX ( PricedProjects, fact_ieso_projects[expected_annual_production_mwh] )
    )
VAR CapacityAverage =
    DIVIDE (
        SUMX ( PricedProjects, fact_ieso_projects[price] * fact_ieso_projects[contract_capacity_mw] ),
        SUMX ( PricedProjects, fact_ieso_projects[contract_capacity_mw] )
    )
RETURN
    SWITCH (
        Unit,
        "$/MWh", EnergyAverage,
        "$/MW-business day", CapacityAverage,
        BLANK ()
    )
```

```dax
Technology Colour = SELECTEDVALUE ( dim_technology[colour_hex] )
```

| Measure | Format |
|---|---|
| Projects, Projects With Price | Whole number |
| Contract MW | Decimal, 1 decimal place, thousands separator |
| Expected Annual MWh | Whole number, thousands separator |
| Share Of MW | Percentage, 1 decimal place |
| Weighted Avg Price | Currency ($), 2 decimal places |

### 4.2 AESO pool price measures

```dax
Hours = COUNTROWS ( fact_aeso_hourly )
```

```dax
Avg Pool Price = AVERAGE ( fact_aeso_hourly[pool_price_cad_mwh] )
```

```dax
Max Pool Price = MAX ( fact_aeso_hourly[pool_price_cad_mwh] )
```

```dax
Hours At $0 =
CALCULATE ( [Hours], fact_aeso_hourly[pool_price_cad_mwh] <= 0 )
```

```dax
Hours Above $500 =
CALCULATE ( [Hours], fact_aeso_hourly[pool_price_cad_mwh] > 500 )
```

```dax
Share Of Hours At $0 = DIVIDE ( [Hours At $0], [Hours] )
```

```dax
Avg Price Evening (17:00-20:59) =
-- Hours beginning 17:00 to 20:00 (= HE18 to HE21 in AESO's hour-ending terms):
-- the highest-price hours of the day in this data (see chart 06).
-- Our own definition, not an AESO "on-peak" definition.
CALCULATE (
    [Avg Pool Price],
    fact_aeso_hourly[hour_beginning] >= 17,
    fact_aeso_hourly[hour_beginning] <= 20
)
```

```dax
Avg Demand MW = AVERAGE ( fact_aeso_hourly[ail_demand_mw] )
```

```dax
Avg Price Previous Year =
CALCULATE ( [Avg Pool Price], SAMEPERIODLASTYEAR ( dim_date[date] ) )
```

```dax
Avg Price YoY % =
DIVIDE ( [Avg Pool Price] - [Avg Price Previous Year], [Avg Price Previous Year] )
```

| Measure | Format |
|---|---|
| Hours, Hours At $0, Hours Above $500 | Whole number, thousands separator |
| Avg Pool Price, Max Pool Price, Avg Price Evening, Avg Price Previous Year | Currency ($), 2 decimals |
| Share Of Hours At $0, Avg Price YoY % | Percentage, 1 decimal place |
| Avg Demand MW | Whole number, thousands separator |

**Why `SAMEPERIODLASTYEAR` is fair for 2026:** `dim_date` stops on 2026-11-30, so for
2026 it compares January-November 2026 with **January-November 2025**, not with the full
year 2025. (`EXPECTED_VALUES.md` shows 2026 vs Jan-Nov 2025 = $44.11.)

---

## 5. Theme

**View → Themes → Browse for themes** → select `powerbi/theme.json`.
This sets the same colours as the PNG/HTML charts (Solar blue, Wind orange, Battery aqua).

---

## 6. Report pages

Keep every page simple: a title, 1 row of cards, and 2-3 visuals. Put slicers in one row
at the top of the page. Write the unit in every visual title.

### Page 1: "Ontario procurement results"

| Visual | Fields |
|---|---|
| Slicer (tile style) | `dim_procurement[procurement]` |
| 4 cards | `Projects`, `Contract MW`, `Weighted Avg Price`, `Price Unit` |
| Clustered bar chart: "Contract capacity by technology (MW)" | Y-axis `dim_technology[technology]`, X-axis `Contract MW` |
| Table: "Selected projects" | `project_name`, `dim_technology[technology]`, `contract_capacity_mw`, `price`, `price_unit`, `zone`, `indigenous_participation` |

**Colour the bars by technology:** select the bar chart → **Format → Bars → Colors → fx** →
Format style **Field value** → based on field **Technology Colour** → OK.

**Check:** with no procurement selected, the `Weighted Avg Price` card is blank and
`Price Unit` says "Mixed units": correct, because $/MWh and $/MW-business day cannot be
averaged together. Select LT2e-1 → $88.84 ($/MWh).

### Page 2: "Battery storage capacity prices"

| Visual | Fields |
|---|---|
| Page filter (Filters pane → "Filters on this page") | `dim_technology[technology]` = Battery Storage |
| Clustered column chart: "Weighted average price ($/MW-business day)" | X-axis `dim_procurement[procurement]`, Y-axis `Weighted Avg Price`; turn on **Data labels** |
| Clustered column chart: "Contract capacity (MW)" | X-axis `dim_procurement[procurement]`, Y-axis `Contract MW` |
| Text box | "Each RFP has its own contract and rules: compare with care." |

Expected: E-LT1 $881.09, LT1 $672.32, LT2c-1 $563.48 (LT2e-1 has no storage, so it does not appear).

### Page 3: "Alberta pool price"

| Visual | Fields |
|---|---|
| Slicer | `dim_date[year_label]` |
| 4 cards | `Avg Pool Price`, `Avg Price YoY %`, `Hours At $0`, `Hours Above $500` |
| Line chart: "Monthly average pool price ($/MWh)" | X-axis `dim_date[year_month]`, Y-axis `Avg Pool Price` |
| Clustered column chart: "Hours at $0 and above $500 per year" | X-axis `dim_date[year_label]`, Y-axis `Hours At $0` and `Hours Above $500` |
| Line chart: "Average price by hour of day ($/MWh)" | X-axis `fact_aeso_hourly[hour_beginning]`, Y-axis `Avg Pool Price`, Legend `dim_date[year_label]` |

For the hour-of-day chart: **Format → X-axis → Type: Categorical**, so all 24 hours show.

**Optional, AESO convention:** use `fact_aeso_hourly[hour_ending]` on the X-axis instead
(1-24, HE01-HE24). AESO reports and most Alberta market analysts use hour ending.
To find the repeated fall-back hours, add a table with `datetime_local`, `utc_offset`,
`hour_ending_label` and `pool_price_cad_mwh`, filtered to `is_repeated_hour` = True (3 rows).

---

## 7. Check against the expected values

Open [`EXPECTED_VALUES.md`](EXPECTED_VALUES.md). For a few rows of each table, set the
filters it describes and compare the numbers. They should match to the cent. If one does
not, the most common causes are:

| Symptom | Likely cause |
|---|---|
| Every procurement shows the same total | Relationship missing, or you used `fact_ieso_projects[procurement]` instead of the `dim_procurement` column |
| Weighted Avg Price is blank for a single procurement | `has_price` loaded as Text instead of True/False |
| Avg Price YoY % is blank | `dim_date` not marked as a date table, or `date` columns not of type Date |
| Months sort Apr, Aug, Dec… | Sort by column not set (step 3.4) |
| Prices 100x too large | Decimal separator: reload with locale English (Canada) |
| Errors in `hour_ending_label` | Its type was changed to a number: set it back to Text |

---

## 8. Save

**File → Save as** → `powerbi/Canada_Renewables_Tracker.pbix`.
For GitHub, also take a screenshot of each page (**Windows key + Shift + S**) and save
them as `powerbi/screenshots/page1.png`, `page2.png`, `page3.png`, so visitors without
Power BI can see the report.
