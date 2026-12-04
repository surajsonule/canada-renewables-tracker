"""Data-quality tests for the cleaned IESO tables.

Run:  pytest            (or use the Testing panel in VS Code)

Two kinds of reference figures are used:
  1. OVERVIEW: headline numbers typed in from IESO's LT2 Window 1 results overview
     (data/raw/ieso/LT2-W1-results-overview.pdf, page 5 "Results Summary" and
     page 10). This document covers the LT2 Energy stream only.
  2. REPORTED TOTALS: the "Total ..." / "Weighted average ..." lines printed under
     each results table, read automatically by 01_extract_ieso.py.
"""

from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

# Allowed difference when comparing our sums to published figures.
# Published values are rounded to 2 decimals (E-LT1: 3), so 0.01 is the right tolerance.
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

# E-LT1 RFP footnote: storage proposals priced at or above this threshold were
# put in Storage Category 2 ($/MW-business day).
ELT1_STORAGE_THRESHOLD_PRICE = 1000

LT1_TABLE = "lt1_2026-04-17"
ELT1_TABLE = "elt1_2023-09-18"


# ---------------------------------------------------------------------------
# Fixtures: load each file once and share it between tests
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def lt2() -> pd.DataFrame:
    path = PROCESSED_DIR / "ieso_lt2_projects.csv"
    assert path.exists(), "Run scripts/01_extract_ieso.py and 02_clean_ieso.py first"
    return pd.read_csv(path)


@pytest.fixture(scope="module")
def earlier() -> pd.DataFrame:
    """LT1 and E-LT1 projects (one file)."""
    return pd.read_csv(PROCESSED_DIR / "ieso_lt1_elt1_projects.csv")


@pytest.fixture(scope="module")
def lt1(earlier) -> pd.DataFrame:
    return earlier[earlier["procurement"] == "LT1"]


@pytest.fixture(scope="module")
def elt1(earlier) -> pd.DataFrame:
    return earlier[earlier["procurement"] == "E-LT1"]


@pytest.fixture(scope="module")
def reported() -> pd.DataFrame:
    """Reported totals, with the text values converted to numbers."""
    totals = pd.read_csv(PROCESSED_DIR / "extracted" / "reported_totals.csv", dtype=str)
    for column in ["value_1", "value_2", "value_3"]:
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
# 1. LT2 totals match IESO's published figures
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


# ---------------------------------------------------------------------------
# 2. LT1 and E-LT1 totals match IESO's published figures
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "category, label_start",
    [("Storage", "Storage Category Total"), ("Non-Storage", "Non-Storage Category Total")],
)
def test_lt1_totals_match_reported(lt1, reported, category, label_start):
    rows = lt1[lt1["category"] == category]
    # LT1 prints two totals on one line: nameplate MW, then maximum contract MW.
    assert rows["nameplate_capacity_mw"].sum() == pytest.approx(
        reported_value(reported, LT1_TABLE, label_start, "value_1"), abs=TOLERANCE
    )
    assert rows["contract_capacity_mw"].sum() == pytest.approx(
        reported_value(reported, LT1_TABLE, label_start, "value_2"), abs=TOLERANCE
    )


@pytest.mark.parametrize(
    "category, subcategory, label",
    [
        ("Storage", "Category 1", "Storage Category 1 Total"),
        ("Storage", "Category 2", "Storage Category 2 Total"),
        ("Storage", None, "Storage Total"),  # None = both subcategories
        ("Non-Storage", None, "Total"),
    ],
)
def test_elt1_totals_match_reported(elt1, reported, category, subcategory, label):
    rows = elt1[elt1["category"] == category]
    if subcategory:
        rows = rows[rows["storage_subcategory"] == subcategory]
    # E-LT1 prints three totals on one line: nameplate, summer and winter MW.
    for column, value in [
        ("nameplate_capacity_mw", "value_1"),
        ("summer_contract_capacity_mw", "value_2"),
        ("winter_contract_capacity_mw", "value_3"),
    ]:
        assert rows[column].sum() == pytest.approx(
            reported_value(reported, ELT1_TABLE, label, value), abs=TOLERANCE
        ), column


# ---------------------------------------------------------------------------
# 3. Weighted average prices can be reproduced from the project rows
#    (this also tells us HOW IESO weights: by MWh for energy, by MW for capacity)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "technology, label",
    [
        (None, "Weighted Average Fixed Price"),  # None = all technologies
        ("Solar", "Weighted Average Fixed Price for Solar"),
        ("Wind", "Weighted Average Fixed Price for Wind"),
    ],
)
def test_energy_weighted_price_is_production_weighted(lt2, reported, technology, label):
    final = lt2[(lt2["procurement"] == "LT2e-1") & (lt2["listing_status"] == "In final table")]
    if technology:
        final = final[final["technology"] == technology]
    ours = weighted_average(final["price"], final["expected_annual_production_mwh"])
    assert ours == pytest.approx(reported_value(reported, "lt2e1_2026-05-08", label), abs=TOLERANCE)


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
    rows = lt1[lt1["category"] == category]
    ours = weighted_average(rows["price"], rows["contract_capacity_mw"])
    assert ours == pytest.approx(reported_value(reported, LT1_TABLE, label_start), abs=TOLERANCE)


@pytest.mark.parametrize(
    "category, subcategory, label",
    [
        ("Storage", "Category 1", "Storage Category 1 weighted average price"),
        ("Storage", "Category 2", "Storage Category 2 weighted average price"),
        ("Storage", None, "Storage Category weighted average price"),
        ("Non-Storage", None, "Non-Storage Category weighted average price"),
    ],
)
def test_elt1_weighted_price_is_contract_mw_weighted(elt1, reported, category, subcategory, label):
    rows = elt1[elt1["category"] == category]
    if subcategory:
        rows = rows[rows["storage_subcategory"] == subcategory]
    ours = weighted_average(rows["price"], rows["contract_capacity_mw"])
    assert ours == pytest.approx(reported_value(reported, ELT1_TABLE, label), abs=TOLERANCE)


def test_elt1_gas_price_is_weighted_by_winter_not_summer_capacity(elt1, reported):
    """Why contract_capacity_mw = the higher season: for the two gas projects,
    only the winter (higher) capacity reproduces IESO's $1,093.22."""
    gas = elt1[elt1["category"] == "Non-Storage"]
    expected = reported_value(reported, ELT1_TABLE, "Non-Storage Category weighted average price")
    by_winter = weighted_average(gas["price"], gas["winter_contract_capacity_mw"])
    by_summer = weighted_average(gas["price"], gas["summer_contract_capacity_mw"])
    assert by_winter == pytest.approx(expected, abs=TOLERANCE)
    assert by_summer != pytest.approx(expected, abs=TOLERANCE)


# ---------------------------------------------------------------------------
# 4. Basic data-quality rules
# ---------------------------------------------------------------------------
def test_no_duplicate_projects(lt2, earlier):
    assert not lt2.duplicated(subset=["procurement", "project_name"]).any()
    assert not earlier.duplicated(subset=["procurement", "project_name"]).any()


def test_required_columns_have_no_missing_values(lt2, earlier):
    required = ["procurement", "stream", "proponent", "project_name", "technology"]
    required += ["contract_capacity_mw", "price_unit", "zone", "municipality", "source_file"]
    assert lt2[required].notna().all().all(), lt2[required].isna().sum()
    earlier_required = required + ["category", "qualified_applicant", "price"]
    earlier_required += ["nameplate_capacity_mw"]
    assert earlier[earlier_required].notna().all().all(), earlier[earlier_required].isna().sum()


def test_energy_projects_have_production(lt2):
    energy = lt2[lt2["stream"] == "Energy"]
    assert energy["expected_annual_production_mwh"].notna().all()


def test_price_present_exactly_when_published(lt2):
    """Every project in a final price table has a price; the one project only in
    the April table (no individual prices published) has none."""
    in_final = lt2["listing_status"] == "In final table"
    assert lt2.loc[in_final, "price"].notna().all()
    assert lt2.loc[~in_final, "price"].isna().all()


def test_technology_values_are_allowed(lt2, earlier):
    assert set(lt2["technology"]) <= ALLOWED_TECHNOLOGIES
    assert set(earlier["technology"]) <= ALLOWED_TECHNOLOGIES


def test_capacity_and_prices_are_positive(lt2, earlier):
    assert (lt2["contract_capacity_mw"] > 0).all()
    assert (earlier["contract_capacity_mw"] > 0).all()
    assert (lt2["price"].dropna() > 0).all()
    assert (earlier["price"] > 0).all()


def test_contract_capacity_not_above_nameplate(earlier):
    assert (earlier["contract_capacity_mw"] <= earlier["nameplate_capacity_mw"]).all()


def test_price_units_match_stream(lt2, earlier):
    units = lt2.groupby("stream")["price_unit"].unique()
    assert list(units["Energy"]) == ["$/MWh"]
    assert list(units["Capacity"]) == ["$/MW-business day"]
    assert set(earlier["price_unit"]) == {"$/MW-business day"}
    assert set(earlier["stream"]) == {"Capacity"}


def test_indigenous_participation_is_a_valid_percentage(lt2, earlier):
    for df in (lt2, earlier):
        assert df["indigenous_participation_pct"].between(0, 100).all()


# ---------------------------------------------------------------------------
# 5. LT1 / E-LT1 structure
# ---------------------------------------------------------------------------
def test_categories_match_technology(earlier):
    """Storage-category rows are storage; non-storage rows are not."""
    is_storage = earlier["category"] == "Storage"
    assert (earlier.loc[is_storage, "technology"] == "Battery Storage").all()
    assert (earlier.loc[~is_storage, "technology"] != "Battery Storage").all()


def test_seasonal_capacity_only_for_elt1(lt1, elt1):
    seasonal = ["summer_contract_capacity_mw", "winter_contract_capacity_mw"]
    assert elt1[seasonal].notna().all().all()
    assert lt1[seasonal].isna().all().all()
    # contract_capacity_mw is the higher of the two seasons
    assert (elt1["contract_capacity_mw"] == elt1[seasonal].max(axis=1)).all()


def test_storage_subcategory_only_for_elt1_storage(lt1, elt1):
    elt1_storage = elt1[elt1["category"] == "Storage"]
    assert set(elt1_storage["storage_subcategory"]) == {"Category 1", "Category 2"}
    assert elt1.loc[elt1["category"] == "Non-Storage", "storage_subcategory"].isna().all()
    assert lt1["storage_subcategory"].isna().all()


def test_elt1_category_1_prices_are_below_threshold(elt1):
    """E-LT1 rule: storage proposals at or above $1,000/MW-business day were put in
    Category 2, so every Category 1 price must be below the threshold."""
    category_1 = elt1[elt1["storage_subcategory"] == "Category 1"]
    assert (category_1["price"] < ELT1_STORAGE_THRESHOLD_PRICE).all()


def test_project_counts_per_procurement(lt2, earlier):
    """Row counts per source table, as printed in the PDFs."""
    counts = pd.concat([lt2, earlier])["procurement"].value_counts().to_dict()
    assert counts == {"LT2e-1": 14, "LT2c-1": 3, "LT1": 13, "E-LT1": 17}
