"""Tests for the DuckDB database and the SQL analysis queries (scripts/08_build_duckdb.py).

Run:  pytest tests/test_sql.py

The database is rebuilt in a temporary folder, so these tests also prove that
08_build_duckdb.py works from the processed CSV files alone. Every query result is
checked against figures verified elsewhere (IESO's and AESO's published numbers, the
processed tables), and the READMEs must show each query and its result exactly.
"""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = PROJECT_ROOT / "sql"
RESULTS_DIR = SQL_DIR / "results"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
QUERY_FILES = sorted(SQL_DIR.glob("*.sql"))
NBSP = " "  # non-breaking space: Canadian French typography (OQLF)


def load_build_script():
    """Import scripts/08_build_duckdb.py (a file name that starts with a digit)."""
    path = PROJECT_ROOT / "scripts" / "08_build_duckdb.py"
    spec = importlib.util.spec_from_file_location("build_duckdb", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def rebuilt(tmp_path_factory):
    """Build the database and run every query in a temporary folder."""
    folder = tmp_path_factory.mktemp("duckdb")
    script = load_build_script()
    con = script.build_database(folder / "tracker.duckdb")
    script.run_queries(con, folder / "results")
    yield con, folder / "results"
    con.close()


def result(name: str) -> pd.DataFrame:
    return pd.read_csv(RESULTS_DIR / f"{name}.csv")


# --- The database ----------------------------------------------------------------------
def test_tables_hold_every_csv_row(rebuilt):
    con, _ = rebuilt
    for table, (file_name, _types) in load_build_script().TABLES.items():
        expected = len(pd.read_csv(PROCESSED_DIR / file_name))
        assert con.execute(f"SELECT COUNT(*) FROM {table}").fetchall()[0][0] == expected, table
    assert con.execute("SELECT COUNT(*) FROM ieso_projects").fetchall()[0][0] == 47


def test_repeated_autumn_hour_stays_text(rebuilt):
    con, _ = rebuilt
    labels = con.execute(
        "SELECT hour_ending_label FROM aeso_hourly WHERE hour_ending_label LIKE '%*'"
    ).fetchall()
    assert [row[0] for row in labels] == ["02*"] * 3  # one per autumn clock change, 2023-2025


def test_committed_results_are_current(rebuilt):
    """sql/results/ must be what the queries give today (run python run_all.py if not)."""
    _, folder = rebuilt
    for query_file in QUERY_FILES:
        name = f"{query_file.stem}.csv"
        assert (folder / name).read_bytes() == (RESULTS_DIR / name).read_bytes(), name


# --- Each query against verified figures ------------------------------------------------
def test_weighted_prices_match_published_figures():
    df = result("q1_weighted_price_by_technology").set_index(["procurement", "technology"])
    price = df["weighted_avg_price"]
    assert price["LT2e-1", "Solar"] == 86.71  # IESO results table
    assert price["LT2e-1", "Wind"] == 94.95
    assert price["LT2c-1", "Battery Storage"] == 563.48
    assert price["LT1", "Battery Storage"] == 672.32
    assert price["E-LT1", "Battery Storage"] == 881.09
    assert price["E-LT1", "Gas"] == 1093.22
    # one price unit per row: $/MWh and $/MW-business day are never averaged together
    assert set(df.loc["LT2e-1", "price_unit"]) == {"$/MWh"}


def test_weighted_prices_match_pandas():
    """The same calculation done independently in pandas gives the same prices."""
    projects = pd.concat(
        [
            pd.read_csv(PROCESSED_DIR / "ieso_lt2_projects.csv"),
            pd.read_csv(PROCESSED_DIR / "ieso_lt1_elt1_projects.csv"),
        ]
    ).dropna(subset=["price"])
    energy = projects["price_unit"] == "$/MWh"
    projects["weight"] = projects["contract_capacity_mw"].where(
        ~energy, projects["expected_annual_production_mwh"]
    )
    for (procurement, technology), rows in projects.groupby(["procurement", "technology"]):
        expected = round((rows["price"] * rows["weight"]).sum() / rows["weight"].sum(), 2)
        df = result("q1_weighted_price_by_technology")
        row = df[(df["procurement"] == procurement) & (df["technology"] == technology)]
        key = (procurement, technology)
        assert row["weighted_avg_price"].item() == pytest.approx(expected), key
        assert row["projects"].item() == len(rows)


def test_storage_price_trend_matches_ieso_statement():
    df = result("q2_storage_price_trend").set_index("procurement")
    assert list(df.index) == ["E-LT1", "LT1", "LT2c-1"]  # date order
    # IESO: the LT2c-1 battery price is 36% below E-LT1 and 16% below LT1
    assert round(df.loc["LT2c-1", "change_vs_e_lt1_pct"]) == -36
    assert round(df.loc["LT2c-1", "change_vs_previous_round_pct"]) == -16


def test_extreme_hours_match_annual_table():
    df = result("q3_extreme_price_hours").set_index("year")
    annual = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv").set_index("year")
    assert (df["hours"] == annual["hours_with_price"]).all()
    assert (df["hours_at_0"] == annual["hours_at_or_below_0"]).all()
    assert (df["hours_above_500"] == annual["hours_above_500"]).all()
    assert df.loc[2026, "months"] == "Jan–Nov"  # the partial year is labelled


def test_evening_premium():
    df = result("q4_evening_premium").set_index("year")
    assert df.loc[2023, "evening_to_average_ratio"] == 1.7
    assert df.loc[2026, "evening_to_average_ratio"] == 2.0
    assert df["most_expensive_hour"].between(17, 19).all()  # hours beginning 17:00 to 19:00
    assert (df["cheapest_hour"] == 3).all()


def test_price_fell_while_demand_rose():
    df = result("q5_price_vs_demand").set_index("year")
    annual = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv").set_index("year")
    assert (df["avg_price"] == annual["avg_price_cad_mwh"].round(2)).all()
    assert list(df["price_change_pct"].dropna()) == [-53.0, -30.4, -23.3]
    assert df.loc[2026, "same_months_year_before_price"] == 44.11  # January to November 2025
    assert (df["demand_change_pct"].dropna() > 0).all()


# --- The READMEs show each query and its result ------------------------------------------
FRENCH_TEXT = {
    "Battery Storage": "Stockage par batteries",
    "Gas": "Gaz",
    "Other": "Autre",
    "Solar": "Solaire",
    "Wind": "Éolien",
    "$/MW-business day": "$/MW-jour ouvrable",
    "contract MW": "MW contractuels",
    "expected MWh": "MWh prévus",
    "Jan–Dec": "janv.–déc.",
    "Jan–Nov": "janv.–nov.",
}
UNGROUPED_COLUMNS = {"year", "most_expensive_hour", "cheapest_hour"}


def format_cell(value: str, column: str, language: str) -> str:
    """One result value as the README shows it: 1,093.22 (English) or 1 093,22 (French)."""
    if value == "":
        return "n/a" if language == "en" else "s.o."
    try:
        number = float(value)
    except ValueError:
        return FRENCH_TEXT.get(value, value) if language == "fr" else value
    if column in UNGROUPED_COLUMNS:
        return value
    decimals = len(value.split(".")[1]) if "." in value else 0
    text = f"{abs(number):,.{decimals}f}"
    if language == "fr":
        text = text.replace(",", NBSP).replace(".", ",")
    return ("−" if number < 0 else "") + text  # − is the minus sign used in the READMEs


def result_rows(query_file: Path, language: str) -> str:
    """The body rows of the README table for one query result."""
    df = pd.read_csv(RESULTS_DIR / f"{query_file.stem}.csv", dtype=str, keep_default_na=False)
    return "\n".join(
        "| " + " | ".join(format_cell(row[c], c, language) for c in df.columns) + " |"
        for _, row in df.iterrows()
    )


@pytest.mark.parametrize("readme, language", [("README.md", "en"), ("README_FR.md", "fr")])
def test_readmes_show_each_query_and_its_result(readme, language):
    text = (PROJECT_ROOT / readme).read_text(encoding="utf-8")
    for query_file in QUERY_FILES:
        query = query_file.read_text(encoding="utf-8").strip()
        assert f"```sql\n{query}\n```" in text, f"{readme}: query {query_file.name} differs"
        assert result_rows(query_file, language) in text, f"{readme}: result of {query_file.name}"
