"""Tests for the Power BI tables made by scripts/06_prepare_powerbi.py.

Run:  pytest            (after python scripts/06_prepare_powerbi.py)

Checks the star schema: keys are unique in dimension tables, every fact row
finds its dimension row (so no data disappears in Power BI), and totals equal
the processed data.
"""

import json
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
POWERBI_DIR = PROJECT_ROOT / "powerbi"
TABLES_DIR = POWERBI_DIR / "tables"

TABLES = [
    "fact_ieso_projects",
    "fact_aeso_hourly",
    "dim_procurement",
    "dim_technology",
    "dim_date",
]
UTF8_BOM = b"\xef\xbb\xbf"


def load(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES_DIR / f"{name}.csv", encoding="utf-8-sig")


@pytest.fixture(scope="module")
def projects():
    return load("fact_ieso_projects")


@pytest.fixture(scope="module")
def hourly():
    return pd.read_csv(
        TABLES_DIR / "fact_aeso_hourly.csv", encoding="utf-8-sig", dtype={"hour_ending_label": str}
    )


@pytest.fixture(scope="module")
def dim_date():
    return load("dim_date")


# ---------------------------------------------------------------------------
# 1. Files
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("name", TABLES)
def test_table_exists_with_bom(name):
    """The BOM tells Power BI the file is UTF-8 (accents in community names)."""
    path = TABLES_DIR / f"{name}.csv"
    assert path.exists(), "Run python scripts/06_prepare_powerbi.py first"
    assert path.read_bytes().startswith(UTF8_BOM)


def test_guide_theme_and_expected_values_exist():
    assert (POWERBI_DIR / "POWER_BI_GUIDE.md").exists()
    assert (POWERBI_DIR / "EXPECTED_VALUES.md").exists()
    theme = json.loads((POWERBI_DIR / "theme.json").read_text(encoding="utf-8"))
    assert theme["dataColors"][:3] == ["#257de0", "#f47230", "#00b894"]  # same as charts


def test_no_column_name_shared_by_two_dimensions():
    """Power BI auto-detects relationships by column name; a shared name between
    two dimension tables could create a wrong relationship."""
    names = {name: set(load(name).columns) for name in TABLES if name.startswith("dim_")}
    dims = list(names)
    for i, first in enumerate(dims):
        for second in dims[i + 1 :]:
            assert not names[first] & names[second], (first, second)


# ---------------------------------------------------------------------------
# 2. Star schema: keys and relationships
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("table", "key"),
    [
        ("dim_procurement", "procurement"),
        ("dim_technology", "technology"),
        ("dim_date", "date"),
        ("fact_ieso_projects", "project_id"),
        ("fact_aeso_hourly", "datetime_utc"),
    ],
)
def test_keys_are_unique(table, key):
    df = load(table)
    assert df[key].notna().all()
    assert not df[key].duplicated().any()


@pytest.mark.parametrize(
    ("fact", "column", "dimension"),
    [
        ("fact_ieso_projects", "procurement", "dim_procurement"),
        ("fact_ieso_projects", "technology", "dim_technology"),
        ("fact_aeso_hourly", "date", "dim_date"),
    ],
)
def test_every_fact_row_has_a_dimension_row(fact, column, dimension):
    fact_values = set(load(fact)[column])
    dimension_values = set(load(dimension)[column])
    assert fact_values <= dimension_values, fact_values - dimension_values


def test_dim_date_is_continuous(dim_date):
    dates = pd.to_datetime(dim_date["date"])
    assert (dates.diff().dropna() == pd.Timedelta(days=1)).all()


def test_price_unit_matches_procurement(projects):
    units = load("dim_procurement").set_index("procurement")["price_unit"]
    assert (projects["price_unit"] == projects["procurement"].map(units)).all()


# ---------------------------------------------------------------------------
# 3. Same data as the processed tables
# ---------------------------------------------------------------------------
def test_projects_match_processed_tables(projects):
    lt2 = pd.read_csv(PROCESSED_DIR / "ieso_lt2_projects.csv")
    earlier = pd.read_csv(PROCESSED_DIR / "ieso_lt1_elt1_projects.csv")
    assert len(projects) == len(lt2) + len(earlier)
    expected_mw = lt2["contract_capacity_mw"].sum() + earlier["contract_capacity_mw"].sum()
    assert projects["contract_capacity_mw"].sum() == pytest.approx(expected_mw)
    assert projects["price"].notna().sum() == (
        lt2["price"].notna().sum() + earlier["price"].notna().sum()
    )
    assert (projects["has_price"] == projects["price"].notna()).all()


def test_indigenous_participation_is_a_fraction(projects):
    share = projects["indigenous_participation"].dropna()
    assert share.between(0, 1).all()
    assert share.max() > 0.01  # really converted from 0-100, not left as a percentage


def test_hourly_matches_processed_table(hourly):
    processed = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_hourly.csv")
    assert len(hourly) == len(processed)
    assert hourly["pool_price_cad_mwh"].sum() == pytest.approx(
        processed["pool_price_cad_mwh"].sum()
    )
    assert hourly["hour_beginning"].between(0, 23).all()


def test_hour_ending_label_is_text_in_aeso_format(hourly):
    """'HE01'...'HE24' or 'HE02*': never a bare number, so Power BI keeps it as text."""
    labels = hourly["hour_ending_label"]
    assert labels.str.fullmatch(r"HE(0[1-9]|1\d|2[0-4])\*?").all()
    assert not hourly.duplicated(subset=["date", "hour_ending_label"]).any()  # AESO's key


def test_repeated_hour_only_on_fall_back_days(hourly):
    repeated = hourly[hourly["is_repeated_hour"]]
    assert repeated["hour_ending_label"].eq("HE02*").all()
    # Clocks fell back in 2023-2025; from 2026-11-01 Alberta stays on UTC-6.
    assert repeated["date"].tolist() == ["2023-11-05", "2024-11-03", "2025-11-02"]
    assert (hourly["is_repeated_hour"] == hourly["hour_ending_label"].str.endswith("*")).all()


def test_hour_ending_matches_hour_beginning(hourly):
    """HE = hour beginning + 1, except HE03 on spring-forward days: that hour
    starts at 01:00 because the clock jumps from 02:00 to 03:00 (no HE02)."""
    spring_days = ["2023-03-12", "2024-03-10", "2025-03-09", "2026-03-08"]
    mismatch = hourly[hourly["hour_ending"] != hourly["hour_beginning"] + 1]
    assert sorted(mismatch["date"]) == spring_days
    assert (mismatch["hour_ending_label"] == "HE03").all()
    assert (mismatch["hour_beginning"] == 1).all()


def test_local_time_plus_offset_equals_utc(hourly):
    local = pd.to_datetime(hourly["datetime_local"] + hourly["utc_offset"], utc=True)
    utc = pd.to_datetime(hourly["datetime_utc"], utc=True)
    assert (local == utc).all()


# ---------------------------------------------------------------------------
# 4. The DAX logic, reproduced in pandas, gives IESO's published averages
# ---------------------------------------------------------------------------
def weighted_avg_price(rows: pd.DataFrame):
    """Same rules as the DAX measure [Weighted Avg Price]."""
    priced = rows[rows["has_price"]]
    units = priced["price_unit"].unique()
    if len(units) != 1:
        return None  # BLANK in Power BI: never average two different units
    unit = units[0]
    weight = "expected_annual_production_mwh" if unit == "$/MWh" else "contract_capacity_mw"
    return (priced["price"] * priced[weight]).sum() / priced[weight].sum()


def test_weighted_price_is_blank_when_units_mix(projects):
    assert weighted_avg_price(projects) is None


@pytest.mark.parametrize(
    ("procurement", "technology", "published"),
    # Weighted averages printed under IESO's results tables (reported_totals.csv)
    [
        ("LT2e-1", None, 88.84),
        ("LT2c-1", None, 563.48),
        ("E-LT1", "Battery Storage", 881.09),
        ("LT1", "Battery Storage", 672.32),
    ],
)
def test_weighted_price_reproduces_ieso(projects, procurement, technology, published):
    rows = projects[projects["procurement"] == procurement]
    if technology:
        rows = rows[rows["technology"] == technology]
    assert weighted_avg_price(rows) == pytest.approx(published, abs=0.005)
