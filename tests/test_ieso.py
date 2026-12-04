"""Data-quality tests for the cleaned IESO tables.

Run:  pytest            (or use the Testing panel in VS Code)

Two kinds of reference figures are used:
  1. OVERVIEW: headline numbers typed in from IESO's LT2 Window 1 results overview
     (data/raw/ieso/LT2-W1-results-overview.pdf, page 5 "Results Summary" and
     page 10). This document covers the Energy stream only.
  2. REPORTED TOTALS: the "Total ..." / "Weighted Average ..." lines printed under
     each results table, read automatically by 01_extract_ieso.py.
"""

from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

# Allowed difference when comparing our sums to published figures.
# Published values are rounded to 2 decimals, so 0.01 is the right tolerance.
TOLERANCE = 0.01

ALLOWED_TECHNOLOGIES = {"Solar", "Wind", "Battery Storage", "Gas", "Hydro", "Other"}

# --- Reference figures from the overview PDF (page 5, Results Summary) ---------
OVERVIEW_ENERGY = {
    # technology: (projects, capacity MW, expected production TWh)
    "Solar": (12, 915.10, 1.76),
    "Wind": (2, 400.00, 1.26),
}
OVERVIEW_TOTAL_PROJECTS = 14
OVERVIEW_TOTAL_MW = 1315.10
OVERVIEW_TOTAL_MWH = 3_020_156.91  # page 10: "Total Expected Annual Imputed Production"


# ---------------------------------------------------------------------------
# Fixtures: load each file once and share it between tests
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def lt2() -> pd.DataFrame:
    path = PROCESSED_DIR / "ieso_lt2_projects.csv"
    assert path.exists(), "Run scripts/01_extract_ieso.py and 02_clean_ieso.py first"
    return pd.read_csv(path)


@pytest.fixture(scope="module")
def lt1() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "ieso_lt1_projects.csv")


@pytest.fixture(scope="module")
def reported() -> pd.DataFrame:
    """Reported totals, with the text values converted to numbers."""
    totals = pd.read_csv(PROCESSED_DIR / "extracted" / "reported_totals.csv", dtype=str)
    for column in ["value_1", "value_2"]:
        totals[column] = pd.to_numeric(totals[column].str.replace(r"[$,]", "", regex=True))
    return totals


def reported_value(reported: pd.DataFrame, table: str, label_start: str, column="value_1"):
    """Find one reported figure by table name and its label.

    An exact label match is used if there is one; otherwise the label must
    START with label_start (labels can carry units, e.g. "... (MW)").
    """
    in_table = reported[reported["source_table"] == table]
    match = in_table[in_table["label"] == label_start]
    if match.empty:
        match = in_table[in_table["label"].str.startswith(label_start)]
    assert len(match) == 1, f"Expected exactly one '{label_start}' line in {table}"
    return match[column].iloc[0]


def weighted_average(values: pd.Series, weights: pd.Series) -> float:
    return (values * weights).sum() / weights.sum()


# ---------------------------------------------------------------------------
# 1. Totals match IESO's published figures
# ---------------------------------------------------------------------------
def test_energy_totals_match_overview(lt2):
    """All 14 selected energy projects add up to the overview's headline figures."""
    energy = lt2[lt2["procurement"] == "LT2e-1"]
    assert len(energy) == OVERVIEW_TOTAL_PROJECTS
    assert energy["contract_capacity_mw"].sum() == pytest.approx(OVERVIEW_TOTAL_MW, abs=TOLERANCE)
    assert energy["expected_annual_production_mwh"].sum() == pytest.approx(
        OVERVIEW_TOTAL_MWH, abs=TOLERANCE
    )


@pytest.mark.parametrize("technology", ["Solar", "Wind"])
def test_energy_by_technology_matches_overview(lt2, technology):
    projects, mw, twh = OVERVIEW_ENERGY[technology]
    rows = lt2[(lt2["procurement"] == "LT2e-1") & (lt2["technology"] == technology)]
    assert len(rows) == projects
    assert rows["contract_capacity_mw"].sum() == pytest.approx(mw, abs=TOLERANCE)
    # The overview rounds TWh to 2 decimals, so allow 0.005 TWh.
    assert rows["expected_annual_production_mwh"].sum() / 1e6 == pytest.approx(twh, abs=0.005)


def test_energy_final_table_matches_its_reported_totals(lt2, reported):
    """The 13 projects in the May 2026 table add up to that table's own totals."""
    final = lt2[(lt2["procurement"] == "LT2e-1") & (lt2["listing_status"] == "In final table")]
    table = "lt2e1_2026-05-08"
    assert final["contract_capacity_mw"].sum() == pytest.approx(
        reported_value(reported, table, "Total Contract Capacity"), abs=TOLERANCE
    )
    assert final["expected_annual_production_mwh"].sum() == pytest.approx(
        reported_value(reported, table, "Total Expected Annual"), abs=TOLERANCE
    )


def test_capacity_total_matches_reported(lt2, reported):
    capacity = lt2[lt2["procurement"] == "LT2c-1"]
    assert capacity["contract_capacity_mw"].sum() == pytest.approx(
        reported_value(reported, "lt2c1_2026-07-02", "Total Contract Capacity"), abs=TOLERANCE
    )


@pytest.mark.parametrize(
    "category, label_start",
    [("Storage", "Storage Category Total"), ("Non-Storage", "Non-Storage Category Total")],
)
def test_lt1_totals_match_reported(lt1, reported, category, label_start):
    rows = lt1[lt1["lt1_category"] == category]
    table = "lt1_2026-04-17"
    # LT1 prints two totals on one line: nameplate MW, then maximum contract MW.
    assert rows["nameplate_capacity_mw"].sum() == pytest.approx(
        reported_value(reported, table, label_start, "value_1"), abs=TOLERANCE
    )
    assert rows["contract_capacity_mw"].sum() == pytest.approx(
        reported_value(reported, table, label_start, "value_2"), abs=TOLERANCE
    )


# ---------------------------------------------------------------------------
# 2. Weighted average prices can be reproduced from the project rows
#    (this also tells us HOW IESO weights: by MWh for energy, by MW for capacity)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "technology, label_start",
    [
        (None, "Weighted Average Fixed Price"),  # None = all technologies
        ("Solar", "Weighted Average Fixed Price for Solar"),
        ("Wind", "Weighted Average Fixed Price for Wind"),
    ],
)
def test_energy_weighted_price_is_production_weighted(lt2, reported, technology, label_start):
    final = lt2[(lt2["procurement"] == "LT2e-1") & (lt2["listing_status"] == "In final table")]
    if technology:
        final = final[final["technology"] == technology]
    ours = weighted_average(final["price"], final["expected_annual_production_mwh"])
    assert ours == pytest.approx(
        reported_value(reported, "lt2e1_2026-05-08", label_start), abs=TOLERANCE
    )


def test_capacity_weighted_price_is_mw_weighted(lt2, reported):
    capacity = lt2[lt2["procurement"] == "LT2c-1"]
    ours = weighted_average(capacity["price"], capacity["contract_capacity_mw"])
    assert ours == pytest.approx(
        reported_value(reported, "lt2c1_2026-07-02", "Weighted Average Fixed Capacity"),
        abs=TOLERANCE,
    )


@pytest.mark.parametrize(
    "category, label_start",
    [
        ("Storage", "Storage Category Weighted"),
        ("Non-Storage", "Non-Storage Category Weighted"),
    ],
)
def test_lt1_weighted_price_is_contract_mw_weighted(lt1, reported, category, label_start):
    rows = lt1[lt1["lt1_category"] == category]
    ours = weighted_average(rows["price"], rows["contract_capacity_mw"])
    assert ours == pytest.approx(
        reported_value(reported, "lt1_2026-04-17", label_start), abs=TOLERANCE
    )


# ---------------------------------------------------------------------------
# 3. Basic data-quality rules
# ---------------------------------------------------------------------------
def test_no_duplicate_projects(lt2, lt1):
    assert not lt2.duplicated(subset=["procurement", "project_name"]).any()
    assert not lt1.duplicated(subset=["procurement", "project_name"]).any()


def test_required_columns_have_no_missing_values(lt2, lt1):
    required = ["procurement", "proponent", "project_name", "technology"]
    required += ["contract_capacity_mw", "price_unit", "zone", "source_file"]
    assert lt2[required].notna().all().all(), lt2[required].isna().sum()
    assert lt1[required + ["price", "nameplate_capacity_mw"]].notna().all().all()


def test_energy_projects_have_production(lt2):
    energy = lt2[lt2["stream"] == "Energy"]
    assert energy["expected_annual_production_mwh"].notna().all()


def test_price_present_exactly_when_published(lt2):
    """Every project in a final price table has a price; the one project only in
    the April table (no individual prices published) has none."""
    in_final = lt2["listing_status"] == "In final table"
    assert lt2.loc[in_final, "price"].notna().all()
    assert lt2.loc[~in_final, "price"].isna().all()


def test_technology_values_are_allowed(lt2, lt1):
    assert set(lt2["technology"]) <= ALLOWED_TECHNOLOGIES
    assert set(lt1["technology"]) <= ALLOWED_TECHNOLOGIES


def test_capacity_and_prices_are_positive(lt2, lt1):
    assert (lt2["contract_capacity_mw"] > 0).all()
    assert (lt1["contract_capacity_mw"] > 0).all()
    assert (lt2["price"].dropna() > 0).all()
    assert (lt1["price"] > 0).all()


def test_price_units_match_stream(lt2):
    units = lt2.groupby("stream")["price_unit"].unique()
    assert list(units["Energy"]) == ["$/MWh"]
    assert list(units["Capacity"]) == ["$/MW-business day"]


def test_indigenous_participation_is_a_valid_percentage(lt2, lt1):
    for df in (lt2, lt1):
        assert df["indigenous_participation_pct"].between(0, 100).all()
