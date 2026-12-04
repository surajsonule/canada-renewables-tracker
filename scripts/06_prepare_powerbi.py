"""Prepare clean tables for Power BI (a "star schema").

Run:  python scripts/06_prepare_powerbi.py   (after scripts 01-03)

Output (powerbi/tables/, UTF-8 CSV with BOM so Power BI reads accents correctly)
------
  fact_ieso_projects.csv   one row per selected project, all 4 IESO procurements
  fact_aeso_hourly.csv     one row per hour of Alberta pool price
  dim_procurement.csv      one row per procurement: price unit, weighting, source
  dim_technology.csv       one row per technology: chart colour, sort order
  dim_date.csv             one row per calendar day (the date table)
Also:
  powerbi/theme.json           report theme with the project's chart colours
  powerbi/EXPECTED_VALUES.md   what the DAX measures should show (to check the report)

What is a star schema?
----------------------
"Fact" tables hold the things we measure (MW, prices, hours). Small "dimension"
tables describe them (which procurement, which technology, which date).
Each fact row points to one dimension row through a key column
(procurement, technology, date). Power BI filters flow from dimensions to facts.

No AESO monthly table: monthly numbers are computed in Power BI by DAX
measures from the hourly table, so there is a single source of truth.
"""

import json
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
POWERBI_DIR = PROJECT_ROOT / "powerbi"
TABLES_DIR = POWERBI_DIR / "tables"

ENERGY_UNIT = "$/MWh"
CAPACITY_UNIT = "$/MW-business day"
EVENING_HOURS = (17, 20)  # hour beginning 17:00 to 20:00, the highest-price hours in our data

# One row per procurement. Dates and file names are those of the documents we used
# (see data/SOURCES.md), not official program milestones.
PROCUREMENTS = [
    {
        "procurement": "E-LT1",
        "program": "Expedited Long-Term 1 RFP (E-LT1)",
        "stream": "Capacity",
        "price_unit": CAPACITY_UNIT,
        "price_weighting": "Contract MW",
        "results_document": "ELT1-RFP-Selected-Proponents.pdf",
        "document_date": "2023-09-18",
        "document_date_note": "page footer date",
        "procurement_sort": 1,
    },
    {
        "procurement": "LT1",
        "program": "Long-Term 1 RFP (LT1)",
        "stream": "Capacity",
        "price_unit": CAPACITY_UNIT,
        "price_weighting": "Contract MW",
        "results_document": "LT1-RFP-results-table-20260417.pdf",
        "document_date": "2026-04-17",
        "document_date_note": "version date of the results table",
        "procurement_sort": 2,
    },
    {
        "procurement": "LT2e-1",
        "program": "Long-Term 2 RFP, Window 1, Energy stream",
        "stream": "Energy",
        "price_unit": ENERGY_UNIT,
        "price_weighting": "Expected annual production (MWh)",
        "results_document": "LT2e-1-Public-Result-Table-with-Prices-2026-05-08.pdf",
        "document_date": "2026-05-08",
        "document_date_note": "results with prices (results without prices: 2026-04-09)",
        "procurement_sort": 3,
    },
    {
        "procurement": "LT2c-1",
        "program": "Long-Term 2 RFP, Window 1, Capacity stream",
        "stream": "Capacity",
        "price_unit": CAPACITY_UNIT,
        "price_weighting": "Contract MW",
        "results_document": "LT2c-1-20260702-Public-Result-Table-With-Individual-Prices.pdf",
        "document_date": "2026-07-02",
        "document_date_note": "date in the file name",
        "procurement_sort": 4,
    },
]

# Same colours as the charts (Phase 5); slots 4-5 of the same palette for Gas and Other.
TECHNOLOGIES = [
    # (sort columns have different names in each table, so Power BI does not
    #  auto-detect a wrong relationship between the two dimension tables)
    {"technology": "Solar", "colour_hex": "#257de0", "technology_sort": 1},
    {"technology": "Wind", "colour_hex": "#f47230", "technology_sort": 2},
    {"technology": "Battery Storage", "colour_hex": "#00b894", "technology_sort": 3},
    {"technology": "Gas", "colour_hex": "#f2a600", "technology_sort": 4},
    # "Other" = one LT1 biogas project (0.95 MW, energy source "Biogas" in IESO's table)
    {"technology": "Other", "colour_hex": "#ee7fac", "technology_sort": 5},
]

PROJECT_COLUMNS = [
    "project_id",
    "procurement",
    "stream",
    "listing_status",
    "category",
    "storage_subcategory",
    "proponent",
    "project_name",
    "technology",
    "contract_capacity_mw",
    "expected_annual_production_mwh",
    "price",
    "price_unit",
    "has_price",
    "indigenous_participation",
    "indigenous_communities",
    "municipality",
    "closest_city_town",
    "zone",
    "source_file",
]


def save_table(df: pd.DataFrame, name: str) -> None:
    """CSV with a BOM (utf-8-sig): Power BI then detects UTF-8 automatically."""
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLES_DIR / f"{name}.csv", index=False, encoding="utf-8-sig", lineterminator="\n")
    print(f"Saved powerbi/tables/{name}.csv: {len(df):,} rows, {len(df.columns)} columns")


# ---------------------------------------------------------------------------
# Fact tables
# ---------------------------------------------------------------------------
def build_fact_ieso_projects(lt2: pd.DataFrame, earlier: pd.DataFrame) -> pd.DataFrame:
    """Stack all IESO projects into one table with the same columns."""
    # LT1 / E-LT1 come from final results tables, so every project is "In final table".
    earlier = earlier.assign(listing_status="In final table")
    projects = pd.concat([earlier, lt2], ignore_index=True)

    # Keep procurements in time order, then projects by name, and give each an ID.
    order = {p["procurement"]: p["procurement_sort"] for p in PROCUREMENTS}
    projects["procurement_order"] = projects["procurement"].map(order)
    projects = projects.sort_values(["procurement_order", "project_name"]).reset_index(drop=True)
    number_in_procurement = projects.groupby("procurement").cumcount() + 1
    projects["project_id"] = (
        projects["procurement"] + "-" + number_in_procurement.map("{:02d}".format)
    )

    # Percentage (0-100) -> fraction (0-1): Power BI's % format expects a fraction.
    projects["indigenous_participation"] = projects["indigenous_participation_pct"] / 100
    projects["has_price"] = projects["price"].notna()
    return projects[PROJECT_COLUMNS]


def build_fact_aeso_hourly(hourly: pd.DataFrame) -> pd.DataFrame:
    """Hourly prices with time columns Power BI can read.

    Power BI has no good type for "local time with a UTC offset", so we split it:
      datetime_local  clock time in Alberta, without offset (sorting, display)
      utc_offset      "-07:00" or "-06:00"
      datetime_utc    UTC time: unique, the safe key (local 01:00 repeats on
                      fall-back days, so datetime_local is NOT unique)

    AESO's own hour label ("01" ... "24", "02*" for the repeated fall-back hour)
    is kept in three forms:
      hour_ending_label  "HE01" ... "HE24", "HE02*". The "HE" prefix makes it
                         plain text, so Power BI does not try to read it as a
                         number (which fails on "02*"). It also sorts correctly.
      hour_ending        1-24 as a number, for charts in AESO's convention
      is_repeated_hour   True only for "02*" (the second 01:00-02:00 hour)
    """
    local = pd.to_datetime(hourly["datetime"], utc=True).dt.tz_convert("America/Edmonton")
    utc = pd.to_datetime(hourly["datetime_utc"], utc=True)
    label = hourly["hour_ending_label"].str.zfill(2)  # "1" -> "01" (safety), "02*" unchanged
    table = pd.DataFrame(
        {
            "datetime_utc": utc.dt.strftime("%Y-%m-%d %H:%M:%S"),
            "datetime_local": local.dt.strftime("%Y-%m-%d %H:%M:%S"),
            "utc_offset": hourly["datetime"].str[-6:],
            "date": local.dt.strftime("%Y-%m-%d"),
            "hour_beginning": local.dt.hour,
            "hour_ending_label": "HE" + label,
            "hour_ending": label.str.rstrip("*").astype(int),
            "is_repeated_hour": label.str.endswith("*"),
            "pool_price_cad_mwh": hourly["pool_price_cad_mwh"],
            "ail_demand_mw": hourly["ail_demand_mw"],
        }
    )
    return table


# ---------------------------------------------------------------------------
# Dimension tables
# ---------------------------------------------------------------------------
def build_dim_date(hourly_table: pd.DataFrame, annual: pd.DataFrame) -> pd.DataFrame:
    """One row per day, covering every day in the hourly data."""
    days = pd.date_range(hourly_table["date"].min(), hourly_table["date"].max(), freq="D")
    full_years = set(annual.loc[annual["is_full_year"], "year"])
    return pd.DataFrame(
        {
            "date": days.strftime("%Y-%m-%d"),
            "year": days.year,
            "quarter": "Q" + days.quarter.astype(str),
            "month_number": days.month,
            "month_name": days.strftime("%b"),
            "year_month": days.strftime("%Y-%m"),
            "month_start": days.to_period("M").start_time.strftime("%Y-%m-%d"),
            "day_of_week_number": days.day_of_week + 1,  # Monday = 1
            "day_name": days.strftime("%a"),
            "is_weekend": days.day_of_week >= 5,
            "year_label": [str(y) if y in full_years else f"{y} (Jan-Nov)" for y in days.year],
            "is_full_year": [y in full_years for y in days.year],
        }
    )


# ---------------------------------------------------------------------------
# Theme and expected values
# ---------------------------------------------------------------------------
def write_theme() -> None:
    """Power BI report theme: same colours and text inks as the PNG/HTML charts."""
    theme = {
        "name": "Canadian Renewables Market Tracker",
        "dataColors": [t["colour_hex"] for t in TECHNOLOGIES] + ["#008a17", "#6a4ce2", "#ec4647"],
        "background": "#FFFFFF",
        "foreground": "#191919",
        "tableAccent": "#257de0",
    }
    path = POWERBI_DIR / "theme.json"
    # newline="\n": same bytes on Windows, Mac and Linux (Windows would write \r\n).
    path.write_text(json.dumps(theme, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("Saved powerbi/theme.json")


def weighted_price(projects: pd.DataFrame) -> float | None:
    """Python version of the DAX measure [Weighted Avg Price]: BLANK (None) if units mix."""
    priced = projects[projects["has_price"]]
    units = priced["price_unit"].unique()
    if len(units) != 1:
        return None
    weight = "expected_annual_production_mwh" if units[0] == ENERGY_UNIT else "contract_capacity_mw"
    return (priced["price"] * priced[weight]).sum() / priced[weight].sum()


def write_expected_values(projects: pd.DataFrame, hourly: pd.DataFrame, dim_date) -> None:
    """The numbers each DAX measure should show, computed here with pandas."""
    lines = [
        "# Expected values for the Power BI report",
        "",
        "Generated by `scripts/06_prepare_powerbi.py` from the same tables Power BI loads.",
        "After building the report (see POWER_BI_GUIDE.md), put each measure in a card or",
        "table with the filter shown, and check that Power BI shows the same number.",
        "",
        "## IESO projects",
        "",
        "| Filter | Projects | Contract MW | Expected annual MWh | Weighted Avg Price | Unit |",
        "|---|---:|---:|---:|---:|---|",
    ]

    def ieso_row(label: str, rows: pd.DataFrame) -> str:
        price = weighted_price(rows)
        units = rows.loc[rows["has_price"], "price_unit"].unique()
        price_text = f"{price:,.2f}" if price is not None else "(blank: mixed units)"
        unit_text = units[0] if len(units) == 1 else "mixed"
        mwh = rows["expected_annual_production_mwh"].sum()
        mwh_text = f"{mwh:,.2f}" if mwh else "(blank)"
        return (
            f"| {label} | {len(rows)} | {rows['contract_capacity_mw'].sum():,.2f} | "
            f"{mwh_text} | {price_text} | {unit_text} |"
        )

    lines.append(ieso_row("No filter (all procurements)", projects))
    for p in PROCUREMENTS:
        rows = projects[projects["procurement"] == p["procurement"]]
        lines.append(ieso_row(f"procurement = {p['procurement']}", rows))
    for tech in [t["technology"] for t in TECHNOLOGIES]:
        rows = projects[projects["technology"] == tech]
        lines.append(ieso_row(f"technology = {tech}", rows))
    for p in ["E-LT1", "LT1", "LT2c-1"]:
        rows = projects[
            (projects["procurement"] == p) & (projects["technology"] == "Battery Storage")
        ]
        lines.append(ieso_row(f"procurement = {p}, technology = Battery Storage", rows))

    lines += [
        "",
        "## AESO pool price (by dim_date[year])",
        "",
        "| Year | Hours | Avg Pool Price | Hours At $0 | Hours Above $500 | Share Of Hours At $0 "
        "| Avg Price Evening (17:00-20:59) | Avg Price Previous Year | Avg Price YoY % |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    data = hourly.assign(year=hourly["date"].str[:4].astype(int))
    data["day_of_year"] = data["date"].str[5:]
    previous = None
    for year, rows in data.groupby("year"):
        price = rows["pool_price_cad_mwh"]
        evening = rows["hour_beginning"].between(*EVENING_HOURS)
        # SAMEPERIODLASTYEAR: the same calendar days, one year earlier (so a Jan-Nov
        # year is compared with Jan-Nov of the year before). Like DAX, a period that
        # includes Feb 28 also gets Feb 29 of a leap year (month ends are kept whole).
        if previous is not None:
            days = set(rows["day_of_year"])
            if "02-28" in days:
                days.add("02-29")
            same_days = previous[previous["day_of_year"].isin(days)]
            last_year = same_days["pool_price_cad_mwh"].mean()
            last_text = f"{last_year:,.2f}"
            yoy_text = f"{price.mean() / last_year - 1:.1%}"
        else:
            last_text = yoy_text = "(blank)"
        label = dim_date.loc[dim_date["year"] == year, "year_label"].iloc[0]
        lines.append(
            f"| {label} | {len(rows):,} | {price.mean():,.2f} | {(price <= 0).sum():,} | "
            f"{(price > 500).sum():,} | {(price <= 0).mean():.1%} | "
            f"{price[evening].mean():,.2f} | {last_text} | {yoy_text} |"
        )
        previous = rows
    lines += [
        "",
        "Avg Pool Price for 2023 and 2024 matches AESO's published annual averages "
        "($133.63 and $62.78; AESO 2024 Annual Market Statistics, Table 1).",
        "",
    ]
    path = POWERBI_DIR / "EXPECTED_VALUES.md"
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("Saved powerbi/EXPECTED_VALUES.md")


def main() -> None:
    lt2 = pd.read_csv(PROCESSED_DIR / "ieso_lt2_projects.csv")
    earlier = pd.read_csv(PROCESSED_DIR / "ieso_lt1_elt1_projects.csv")
    # Read the label as text: as numbers, "01" would lose its zero and "02*" would fail.
    hourly = pd.read_csv(
        PROCESSED_DIR / "aeso_pool_price_hourly.csv", dtype={"hour_ending_label": str}
    )
    annual = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv")

    projects = build_fact_ieso_projects(lt2, earlier)
    hourly_table = build_fact_aeso_hourly(hourly)
    dim_date = build_dim_date(hourly_table, annual)

    save_table(projects, "fact_ieso_projects")
    save_table(hourly_table, "fact_aeso_hourly")
    save_table(pd.DataFrame(PROCUREMENTS), "dim_procurement")
    save_table(pd.DataFrame(TECHNOLOGIES), "dim_technology")
    save_table(dim_date, "dim_date")
    write_theme()
    write_expected_values(projects, hourly_table, dim_date)


if __name__ == "__main__":
    main()
