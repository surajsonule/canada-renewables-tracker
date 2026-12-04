"""Step 2 of the IESO pipeline: clean the extracted tables into tidy CSVs.

Run:  python scripts/02_clean_ieso.py   (after 01_extract_ieso.py)

Inputs  (data/processed/extracted/):  *_raw.csv from step 1
Outputs (data/processed/):
  - ieso_lt2_projects.csv      : one row per LT2 Window 1 project (energy + capacity)
  - ieso_lt1_elt1_projects.csv : one row per earlier capacity-procurement project,
                                 E-LT1 (2023) and LT1, for comparison with LT2

Both files use the same names for the columns they share (procurement, stream,
proponent, project_name, technology, contract_capacity_mw, price, price_unit,
zone, ...), so they can be stacked together later (Excel, charts, Power BI).

Every cleaning decision is listed in data/processed/DATA_QUALITY_IESO.md.
"""

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXTRACTED_DIR = PROJECT_ROOT / "data" / "processed" / "extracted"
OUT_DIR = PROJECT_ROOT / "data" / "processed"

LT2_OUTPUT = OUT_DIR / "ieso_lt2_projects.csv"
EARLIER_OUTPUT = OUT_DIR / "ieso_lt1_elt1_projects.csv"

# ---------------------------------------------------------------------------
# Cleaning rules (kept here, at the top, so they are easy to find and review)
# ---------------------------------------------------------------------------

# 1. Technology: IESO's wording -> our standard list.
#    An unknown value stops the script, so a new label is never silently mislabelled.
TECHNOLOGY_MAP = {
    "Solar": "Solar",
    "Wind": "Wind",
    "Windpower": "Wind",  # April 2026 table says "Windpower", May 2026 says "Wind"
    # IESO's storage tables do not name the storage technology. All LT2c-1 and
    # LT1 storage projects are named "Battery"/"BESS"; see DATA_QUALITY_IESO.md
    # for the 3 E-LT1 projects whose names do not say (assumption, to verify).
    "Storage": "Battery Storage",
    "Natural Gas": "Gas",
    "Biogas": "Other",  # bioenergy is not in our standard list
}
ALLOWED_TECHNOLOGIES = ["Solar", "Wind", "Battery Storage", "Gas", "Hydro", "Other"]

# 2. Text that the PDF layout broke, fixed by hand. Each fix was checked against
#    another IESO document (see DATA_QUALITY_IESO.md).
TEXT_CORRECTIONS = {
    # The May 2026 table wraps this numbered company name in the middle of the
    # number. The April 2026 table and the overview both print "1001285733".
    "100128573 3 Ontario Inc.": "1001285733 Ontario Inc.",
}

# 3. Zone names: LT1 writes "South-West", LT2 and E-LT1 write "Southwest".
ZONE_CORRECTIONS = {"South-West": "Southwest"}

# Price units, as printed in the PDF column headers / footnotes.
ENERGY_PRICE_UNIT = "$/MWh"
CAPACITY_PRICE_UNIT = "$/MW-business day"

# Numeric columns (converted from text when present in a table).
NUMBER_COLUMNS = [
    "contract_capacity_mw",
    "nameplate_capacity_mw",
    "summer_contract_capacity_mw",
    "winter_contract_capacity_mw",
    "expected_annual_production_mwh",
    "price",
]

# Final column order of the output files.
LT2_COLUMNS = [
    "procurement",
    "stream",
    "listing_status",
    "proponent",
    "project_name",
    "energy_source_raw",
    "technology",
    "contract_capacity_mw",
    "expected_annual_production_mwh",
    "price",
    "price_unit",
    "indigenous_participation_pct",
    "indigenous_communities",
    "closest_city_town",
    "municipality",
    "zone",
    "source_file",
]
EARLIER_COLUMNS = [
    "procurement",
    "stream",
    "category",
    "storage_subcategory",
    "proponent",
    "qualified_applicant",
    "project_name",
    "energy_source_raw",
    "technology",
    "nameplate_capacity_mw",
    "summer_contract_capacity_mw",
    "winter_contract_capacity_mw",
    "contract_capacity_mw",
    "price",
    "price_unit",
    "indigenous_participation_pct",
    "indigenous_communities",
    "municipality",
    "zone",
    "source_file",
]


# ---------------------------------------------------------------------------
# Small helper functions
# ---------------------------------------------------------------------------
def text_to_number(column: pd.Series) -> pd.Series:
    """Convert text like '$1,681.14', '2,372,267.31' or '50.00%' to numbers.

    errors="raise" makes the script stop if a value is not a number after
    removing $ , and %: better to fail loudly than to get a silent blank.
    """
    cleaned = column.astype("string").str.replace(r"[$,%\s]", "", regex=True)
    cleaned = cleaned.replace("", pd.NA)  # empty cell -> missing
    return pd.to_numeric(cleaned, errors="raise")


def split_indigenous_participation(column: pd.Series) -> pd.DataFrame:
    """Split '50.00% Chippewas of Nawash ...' into a % number and the names.

    'No Indigenous Participation' -> 0 % and an empty community name.
    """
    no_participation = column.str.startswith("No Indigenous Participation")
    pattern = r"^(?P<pct>\d+(?:\.\d+)?)%\s*(?P<communities>.*)$"
    parts = column.str.extract(pattern)

    result = pd.DataFrame(index=column.index)
    result["indigenous_participation_pct"] = pd.to_numeric(parts["pct"])
    result["indigenous_communities"] = parts["communities"].str.strip()
    result.loc[no_participation, "indigenous_participation_pct"] = 0.0
    result.loc[no_participation, "indigenous_communities"] = ""

    # Every row must have been understood by one of the two rules.
    not_parsed = result["indigenous_participation_pct"].isna()
    if not_parsed.any():
        raise ValueError(f"Could not parse: {column[not_parsed].tolist()}")
    return result


def split_zone_location(column: pd.Series) -> pd.DataFrame:
    """Split E-LT1's 'Southwest – Haldimand County' into zone and municipality.

    The separator is a dash (– or -) WITH spaces around it, so a dash inside a
    name ('Arran–Elderslie') is not split.
    """
    parts = column.str.extract(r"^(?P<zone>.+?)\s+[–-]\s+(?P<municipality>.+)$")
    not_parsed = parts["zone"].isna()
    if not_parsed.any():
        raise ValueError(f"Could not split zone/location: {column[not_parsed].tolist()}")
    return parts


def standardise_technology(energy_source: pd.Series) -> pd.Series:
    """Map IESO's energy source wording to our standard technology list."""
    unknown = sorted(set(energy_source.dropna()) - set(TECHNOLOGY_MAP))
    if unknown:
        raise ValueError(f"Add these energy sources to TECHNOLOGY_MAP: {unknown}")
    return energy_source.map(TECHNOLOGY_MAP)


def read_extracted(table_name: str) -> pd.DataFrame:
    """Read one raw table from step 1, keeping every value as text."""
    return pd.read_csv(EXTRACTED_DIR / f"{table_name}_raw.csv", dtype=str, keep_default_na=False)


def clean_common_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Cleaning steps shared by every table."""
    df = df.copy()

    # Fix text broken by the PDF layout, in every column.
    df = df.replace(TEXT_CORRECTIONS)

    # Empty text -> missing value (step 1 writes empty cells as "").
    df = df.replace("", pd.NA)

    # Numbers stored as text -> numbers.
    for column in NUMBER_COLUMNS:
        if column in df.columns:
            df[column] = text_to_number(df[column])

    # "50.00% Community name" -> two columns.
    participation = split_indigenous_participation(df["indigenous_participation"])
    df = pd.concat([df.drop(columns="indigenous_participation"), participation], axis=1)

    # E-LT1 only: "Zone – Location" -> zone + municipality.
    if "zone_location" in df.columns:
        df = pd.concat(
            [df.drop(columns="zone_location"), split_zone_location(df["zone_location"])], axis=1
        )

    df["zone"] = df["zone"].replace(ZONE_CORRECTIONS)
    # "Arran–Elderslie" (E-LT1, en dash) and "Arran-Elderslie" (LT1) are the same place.
    df["municipality"] = df["municipality"].str.replace("–", "-", regex=False)
    return df


def add_categories(df: pd.DataFrame) -> pd.DataFrame:
    """LT1/E-LT1: storage vs non-storage category, from IESO's section headings.

    section "Storage Category 1" -> category "Storage", storage_subcategory "Category 1"
    section "Non-Storage Category" -> category "Non-Storage", no subcategory
    """
    df = df.copy()
    is_non_storage = df["section"].str.startswith("Non-Storage")
    df["category"] = is_non_storage.map({True: "Non-Storage", False: "Storage"})
    df["storage_subcategory"] = df["section"].str.extract(r"(Category \d)$", expand=False)

    # Check: only non-storage rows have a technology column in the PDF.
    has_technology = df["energy_source"].notna()
    if (has_technology != is_non_storage).any():
        raise ValueError("Section headings and technology column disagree")

    # Storage rows have no technology column: they are storage by definition.
    df["energy_source_raw"] = df["energy_source"].fillna("Storage")
    df["technology"] = standardise_technology(df["energy_source_raw"])
    df["stream"] = "Capacity"  # LT1 and E-LT1 bought capacity, not energy
    df["price_unit"] = CAPACITY_PRICE_UNIT
    return df


# ---------------------------------------------------------------------------
# One function per procurement
# ---------------------------------------------------------------------------
def clean_lt2_energy() -> pd.DataFrame:
    """LT2 Energy stream (LT2e-1).

    IESO published two tables:
      - 2026-04-09: 14 selected projects, no individual prices
      - 2026-05-08: 13 projects, WITH individual prices
    We keep all 14 projects (the April list matches the overview figures),
    take prices from the May table, and flag the project that is only in April.
    """
    april = clean_common_columns(read_extracted("lt2e1_2026-04-09"))
    may = clean_common_columns(read_extracted("lt2e1_2026-05-08"))

    # Consistency check: for projects in BOTH tables, the proponent, capacity
    # and production must be identical. Otherwise IESO changed something
    # between versions and we need to look before trusting either table.
    compare_columns = ["proponent", "contract_capacity_mw", "expected_annual_production_mwh"]
    both = april.merge(may, on="project_name", suffixes=("_apr", "_may"))
    for column in compare_columns:
        differs = both[f"{column}_apr"] != both[f"{column}_may"]
        if differs.any():
            raise ValueError(
                f"April and May tables disagree on {column} for: "
                f"{both.loc[differs, 'project_name'].tolist()}"
            )

    # Bring the May price (and May file name) onto the April list.
    may_prices = may[["project_name", "price", "source_file"]].rename(
        columns={"source_file": "price_source_file"}
    )
    energy = april.merge(may_prices, on="project_name", how="left", validate="one_to_one")

    # Every May project must have found its April match.
    unmatched = set(may["project_name"]) - set(april["project_name"])
    if unmatched:
        raise ValueError(f"May projects not found in the April table: {unmatched}")

    in_may = energy["price_source_file"].notna()
    energy["listing_status"] = "Selected Apr 2026; not in May 2026 table"
    energy.loc[in_may, "listing_status"] = "In final table"
    # Record both source files for projects that appear in both tables.
    energy.loc[in_may, "source_file"] = (
        energy.loc[in_may, "source_file"] + "; " + energy.loc[in_may, "price_source_file"]
    )

    energy["procurement"] = "LT2e-1"
    energy["stream"] = "Energy"
    energy["price_unit"] = ENERGY_PRICE_UNIT
    energy["energy_source_raw"] = energy["energy_source"]
    energy["technology"] = standardise_technology(energy["energy_source"])
    return energy


def clean_lt2_capacity() -> pd.DataFrame:
    """LT2 Capacity stream (LT2c-1): one table, with individual prices."""
    capacity = clean_common_columns(read_extracted("lt2c1_2026-07-02"))
    capacity["procurement"] = "LT2c-1"
    capacity["stream"] = "Capacity"
    capacity["listing_status"] = "In final table"
    capacity["price_unit"] = CAPACITY_PRICE_UNIT
    capacity["energy_source_raw"] = capacity["energy_source"]
    capacity["technology"] = standardise_technology(capacity["energy_source"])
    # Capacity contracts have no expected-production figure.
    capacity["expected_annual_production_mwh"] = pd.NA
    return capacity


def clean_lt1() -> pd.DataFrame:
    """LT1 RFP (capacity procurement): one 'Maximum Contract Capacity' figure."""
    lt1 = add_categories(clean_common_columns(read_extracted("lt1_2026-04-17")))
    lt1["procurement"] = "LT1"
    return lt1


def clean_elt1() -> pd.DataFrame:
    """Expedited LT1 RFP (E-LT1, 2023).

    E-LT1 reports separate summer and winter contract capacity. Our comparable
    contract_capacity_mw is the HIGHER of the two seasons (= "maximum contract
    capacity", like LT1). It equals summer = winter for every storage project,
    and is the winter figure for both gas projects. It is also the weight that
    reproduces IESO's weighted average prices (checked in the tests).
    """
    elt1 = add_categories(clean_common_columns(read_extracted("elt1_2023-09-18")))
    elt1["procurement"] = "E-LT1"
    elt1["contract_capacity_mw"] = elt1[
        ["summer_contract_capacity_mw", "winter_contract_capacity_mw"]
    ].max(axis=1)
    return elt1


def main() -> None:
    lt2 = pd.concat([clean_lt2_energy(), clean_lt2_capacity()], ignore_index=True)
    lt2 = lt2[LT2_COLUMNS].sort_values(["procurement", "project_name"], ignore_index=True)

    earlier = pd.concat([clean_elt1(), clean_lt1()], ignore_index=True)
    earlier = earlier.reindex(columns=EARLIER_COLUMNS)  # LT1 has no seasonal columns
    earlier = earlier.sort_values(
        ["procurement", "category", "storage_subcategory", "project_name"], ignore_index=True
    )

    # lineterminator="\n": same file on Windows, Mac and Linux.
    lt2.to_csv(LT2_OUTPUT, index=False, lineterminator="\n")
    earlier.to_csv(EARLIER_OUTPUT, index=False, lineterminator="\n")

    # Short summary in the terminal, to eyeball the result.
    for name, df, group in [
        (LT2_OUTPUT, lt2, ["procurement", "listing_status", "technology"]),
        (EARLIER_OUTPUT, earlier, ["procurement", "category", "storage_subcategory"]),
    ]:
        print(f"Saved {name.relative_to(PROJECT_ROOT)}: {len(df)} rows")
        summary = df.groupby(group, dropna=False).agg(
            projects=("project_name", "count"), mw=("contract_capacity_mw", "sum")
        )
        print(summary.to_string(), "\n")


if __name__ == "__main__":
    main()
