"""Load the processed data into a DuckDB database and run the SQL analysis queries.

Run (from the project root, with the .venv active):
    python scripts/08_build_duckdb.py

Input   data/processed/*.csv          (made by scripts 02 and 03)
        sql/*.sql                     (the analysis queries, one question per file)
Output  data/tracker.duckdb           (the database; rebuilt every run, not kept in git)
        sql/results/<query name>.csv  (the result of each query)

What is DuckDB? A database that lives in a single file and needs no server, like
SQLite, but built for analysis: it reads CSV files directly and runs SQL quickly on
millions of rows. Anyone can open data/tracker.duckdb and write their own queries.
"""

from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DB_PATH = PROJECT_ROOT / "data" / "tracker.duckdb"
SQL_DIR = PROJECT_ROOT / "sql"
RESULTS_DIR = SQL_DIR / "results"

# table name -> (CSV file, columns whose type must not be guessed)
TABLES = {
    "ieso_lt2_projects": ("ieso_lt2_projects.csv", {}),
    "ieso_lt1_elt1_projects": ("ieso_lt1_elt1_projects.csv", {}),
    # Timestamps stay text: DuckDB would otherwise convert them to the computer's time
    # zone. "02*" (the repeated autumn hour) must stay text too.
    "aeso_hourly": (
        "aeso_pool_price_hourly.csv",
        {
            "datetime": "VARCHAR",
            "datetime_utc": "VARCHAR",
            "date": "DATE",
            "hour_ending_label": "VARCHAR",
        },
    ),
    "aeso_monthly": ("aeso_pool_price_monthly.csv", {"month": "VARCHAR"}),
    "aeso_annual": ("aeso_pool_price_annual.csv", {}),
}

# One view with every IESO project: the two tables share their column names, and
# UNION ALL BY NAME fills the columns only one of them has with NULL.
# round_order puts the procurements in date order (E-LT1 2023 first).
IESO_VIEW = """
CREATE VIEW ieso_projects AS
SELECT
    *,
    CASE procurement
        WHEN 'E-LT1' THEN 1
        WHEN 'LT1' THEN 2
        WHEN 'LT2e-1' THEN 3
        WHEN 'LT2c-1' THEN 4
    END AS round_order
FROM (
    SELECT * FROM ieso_lt1_elt1_projects
    UNION ALL BY NAME
    SELECT * FROM ieso_lt2_projects
)
"""


def build_database(db_path: Path = DB_PATH) -> duckdb.DuckDBPyConnection:
    """Create the database from scratch, so it always matches the CSV files."""
    db_path.unlink(missing_ok=True)
    con = duckdb.connect(str(db_path))
    for table, (file_name, types) in TABLES.items():
        path = (PROCESSED_DIR / file_name).as_posix()
        con.read_csv(path, header=True, dtype=types or None).create(table)
        rows = con.execute(f"SELECT COUNT(*) FROM {table}").fetchall()[0][0]
        print(f"  table {table:<24} {rows:>7,} rows")
    con.execute(IESO_VIEW)
    rows = con.execute("SELECT COUNT(*) FROM ieso_projects").fetchall()[0][0]
    print(f"  view  {'ieso_projects':<24} {rows:>7,} rows")
    return con


def run_queries(con: duckdb.DuckDBPyConnection, results_dir: Path = RESULTS_DIR) -> None:
    """Run every sql/*.sql file and save its result as a CSV file."""
    results_dir.mkdir(parents=True, exist_ok=True)
    for query_file in sorted(SQL_DIR.glob("*.sql")):
        result = con.execute(query_file.read_text(encoding="utf-8")).df()
        out = results_dir / f"{query_file.stem}.csv"
        # lineterminator="\n": same file on Windows, Mac and Linux
        result.to_csv(out, index=False, lineterminator="\n")
        print(f"  {query_file.name:<38} -> {len(result)} rows")


def main() -> None:
    print("Building the DuckDB database:")
    con = build_database()
    print("Running the SQL queries:")
    run_queries(con)
    con.close()
    print(f"Done: {DB_PATH.relative_to(PROJECT_ROOT)} and {RESULTS_DIR.relative_to(PROJECT_ROOT)}/")


if __name__ == "__main__":
    main()
