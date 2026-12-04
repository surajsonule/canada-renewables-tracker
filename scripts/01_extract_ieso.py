"""Step 1 of the IESO pipeline: extract the results tables from the IESO PDFs.

Run:  python scripts/01_extract_ieso.py

Output (in data/processed/extracted/):
  - one "<table>_raw.csv" per PDF: one row per project, values kept as TEXT,
    as close to the PDF as possible (cleaning happens in 02_clean_ieso.py)
  - reported_totals.csv: the "Total ..." and "Weighted Average ..." lines that
    IESO prints under each table. The tests compare our sums to these.

How the PDF tables are read
---------------------------
The IESO tables have no vertical lines, only thin horizontal rules between
rows. pdfplumber's default table finder needs both, so it finds nothing.
Instead we:
  1. find the horizontal rules on the page. Each rule is drawn as several
     segments, one per column, so the segment edges give us the COLUMN edges;
  2. tell pdfplumber to use those edges as invisible vertical lines, and the
     horizontal rules as row borders. Text that wraps onto several lines
     inside a cell stays in the same cell.
"""

import csv
import re
from pathlib import Path

import pdfplumber

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "ieso"
OUT_DIR = PROJECT_ROOT / "data" / "processed" / "extracted"

# ---------------------------------------------------------------------------
# Which PDFs to read, and what their columns are called.
# Column names are keyed by the NUMBER of columns found on a page, because the
# LT1 PDF has 9 columns on its storage pages and 10 on its non-storage page.
# ---------------------------------------------------------------------------
PDF_TABLES = [
    {
        "table": "lt2e1_2026-04-09",
        "file": "LT2e-1-20260409-Public-Result-Table.pdf",
        "columns": {
            9: [
                "proponent",
                "project_name",
                "energy_source",
                "contract_capacity_mw",
                "expected_annual_production_mwh",
                "indigenous_participation",
                "closest_city_town",
                "municipality",
                "zone",
            ],
        },
    },
    {
        "table": "lt2e1_2026-05-08",
        "file": "LT2e-1-Public-Result-Table-with-Prices-2026-05-08.pdf",
        "columns": {
            10: [
                "proponent",
                "project_name",
                "energy_source",
                "contract_capacity_mw",
                "expected_annual_production_mwh",
                "price",
                "indigenous_participation",
                "closest_city_town",
                "municipality",
                "zone",
            ],
        },
    },
    {
        "table": "lt2c1_2026-07-02",
        "file": "LT2c-1-20260702-Public-Result-Table-With-Individual-Prices.pdf",
        "columns": {
            9: [
                "proponent",
                "project_name",
                "energy_source",
                "contract_capacity_mw",  # PDF header: "Maximum Contract Capacity (MW)"
                "price",
                "indigenous_participation",
                "closest_city_town",
                "municipality",
                "zone",
            ],
        },
    },
    {
        "table": "lt1_2026-04-17",
        "file": "LT1-RFP-results-table-20260417.pdf",
        "columns": {
            # Storage Category pages: no technology column (all are storage).
            9: [
                "proponent",
                "qualified_applicant",
                "project_name",
                "nameplate_capacity_mw",
                "contract_capacity_mw",  # PDF header: "Maximum Contract Capacity (MW)"
                "price",
                "indigenous_participation",
                "municipality",
                "zone",
            ],
            # Non-Storage Category page: has an extra "Technology" column.
            10: [
                "proponent",
                "qualified_applicant",
                "project_name",
                "energy_source",
                "nameplate_capacity_mw",
                "contract_capacity_mw",
                "price",
                "indigenous_participation",
                "municipality",
                "zone",
            ],
        },
    },
]

# Rows whose first cell starts with one of these are totals, not projects.
# (Compared without spaces and in lower case, because pdfplumber sometimes
# splits these long labels across cells, e.g. "Total Contr" + "act Capacity".)
TOTAL_ROW_PREFIXES = ("total", "weighted", "storagecategory", "non-storagecatego")


def find_column_edges(page) -> list[float]:
    """Return the x positions of the column edges on one page.

    The row rules are thin rectangles (height < 1.5 points). The top rule of
    the table is split into one segment per column, so the segments' left
    edges, plus the right edge of the last one, are the column edges.
    """
    rules = [r for r in page.rects if r["height"] < 1.5 and r["width"] > 20]
    if not rules:
        return []

    # Use the top-most rule of the table (the line above the header).
    top_y = min(round(r["top"]) for r in rules)
    segments = [r for r in rules if round(r["top"]) == top_y]

    edges = sorted({s["x0"] for s in segments} | {max(s["x1"] for s in segments)})

    # Neighbouring segments overlap by ~0.5 pt, so merge edges closer than 2 pt.
    merged_edges = []
    for edge in edges:
        if not merged_edges or edge - merged_edges[-1] > 2:
            merged_edges.append(round(edge, 1))
    return merged_edges


def join_cell_lines(cell_text: str | None) -> str:
    """Join the wrapped lines of one cell into a single line of text.

    Lines are joined with a space, except after a hyphen at the end of a line
    ("Sables-" + "Spanish Rivers" -> "Sables-Spanish Rivers").
    """
    if not cell_text:
        return ""
    joined = ""
    for line in cell_text.split("\n"):
        line = line.strip()
        if not line:
            continue
        if joined == "" or joined.endswith("-"):
            joined += line
        else:
            joined += " " + line
    return joined


def is_total_row(first_cell: str) -> bool:
    """True if this row is a 'Total ...' / 'Weighted Average ...' row."""
    compact = first_cell.replace(" ", "").lower()
    return compact.startswith(TOTAL_ROW_PREFIXES)


def extract_project_rows(pdf_path: Path, columns_by_count: dict, table_name: str) -> list[dict]:
    """Read every page of one PDF and return one dict per project row."""
    project_rows = []

    with pdfplumber.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            edges = find_column_edges(page)
            n_columns = len(edges) - 1
            if n_columns not in columns_by_count:
                # Not a results-table page (or an unexpected layout): skip it,
                # but say so, so a layout change in a new PDF is not silent.
                print(f"  page {page_number}: {n_columns} columns found, skipped")
                continue
            column_names = columns_by_count[n_columns]

            settings = {
                "vertical_strategy": "explicit",
                "explicit_vertical_lines": edges,
                "horizontal_strategy": "lines",
            }
            for table in page.extract_tables(settings):
                for raw_row in table:
                    cells = [join_cell_lines(cell) for cell in raw_row]

                    if all(cell == "" for cell in cells):
                        continue  # empty row below the last rule
                    if cells[0] == "Proponent":
                        continue  # header row, repeated on every page
                    if is_total_row(cells[0]):
                        continue  # totals are read separately from the text

                    row = dict(zip(column_names, cells, strict=True))
                    row["source_table"] = table_name
                    row["source_file"] = pdf_path.name
                    row["page"] = page_number
                    project_rows.append(row)

    return project_rows


# A number like 1,115.10 or $88.84 or 1883.15 (must have decimals, so page
# numbers and footnote markers are not picked up).
NUMBER_PATTERN = r"\$?\d[\d,]*\.\d+"


def extract_reported_totals(pdf_path: Path, table_name: str) -> list[dict]:
    """Find the 'Total ...' and 'Weighted Average ...' lines in the PDF text.

    Example line: "Storage Category Total MW 1883.15 1784.22"
      -> label "Storage Category Total MW", value_1 "1883.15", value_2 "1784.22"
    """
    totals = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            for line in (page.extract_text() or "").splitlines():
                is_totals_line = line.startswith(("Total", "Weighted")) or (
                    "Category Total" in line or "Category Weighted" in line
                )
                # The numbers must be at the END of the line.
                match = re.search(rf"((?:\s+{NUMBER_PATTERN})+)\s*$", line)
                if not (is_totals_line and match):
                    continue

                values = match.group(1).split()
                label = line[: match.start()].strip()
                # Remove a footnote marker glued to the last word: "Price2" -> "Price"
                label = re.sub(r"(?<=[A-Za-z])\d$", "", label)

                totals.append(
                    {
                        "source_table": table_name,
                        "label": label,
                        "value_1": values[0],
                        "value_2": values[1] if len(values) > 1 else "",
                    }
                )
    return totals


def save_csv(rows: list[dict], path: Path) -> None:
    """Save a list of dicts as a CSV file (columns = keys of the first dict,
    plus any extra keys found in later rows)."""
    fieldnames = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", newline="", encoding="utf-8") as f:
        # lineterminator="\n": same file on Windows, Mac and Linux.
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    all_totals = []

    for spec in PDF_TABLES:
        pdf_path = RAW_DIR / spec["file"]
        print(f"Reading {spec['file']}")

        rows = extract_project_rows(pdf_path, spec["columns"], spec["table"])
        out_path = OUT_DIR / f"{spec['table']}_raw.csv"
        save_csv(rows, out_path)
        print(f"  -> {len(rows)} project rows saved to {out_path.relative_to(PROJECT_ROOT)}")

        totals = extract_reported_totals(pdf_path, spec["table"])
        all_totals.extend(totals)
        print(f"  -> {len(totals)} reported total lines found")

    totals_path = OUT_DIR / "reported_totals.csv"
    save_csv(all_totals, totals_path)
    print(f"Saved {totals_path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
