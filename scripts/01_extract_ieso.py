"""Step 1 of the IESO pipeline: extract the results tables from the IESO PDFs.

Run:  python scripts/01_extract_ieso.py

Output (in data/processed/extracted/):
  - one "<table>_raw.csv" per PDF: one row per project, values kept as TEXT,
    as close to the PDF as possible (cleaning happens in 02_clean_ieso.py)
  - reported_totals.csv: the "Total ..." and "Weighted average ..." lines that
    IESO prints under each table. The tests compare our sums to these.

How the PDF tables are read
---------------------------
The IESO tables have no vertical lines, only thin horizontal rules between
rows. pdfplumber's default table finder needs both, so it finds nothing.
Instead we:
  1. find the horizontal rules on the page. Each rule is drawn as several
     segments, one per column, so the segment edges give us the COLUMN edges;
  2. group rules that share the same column edges into a "table region"
     (one page can hold two tables with different columns, e.g. E-LT1 page 3);
  3. for each region, tell pdfplumber to use those edges as invisible vertical
     lines and the rules as row borders. Text that wraps onto several lines
     inside a cell, top-aligned or vertically centred, stays in the same cell.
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
# Column names are keyed by the NUMBER of columns in a table region, because
# LT1 and E-LT1 have 9 columns on their storage pages and 10 (an extra
# technology column) on their non-storage page.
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
                "qualified_applicant",  # "Qualified Applicant/Eligible Expansion Counterparty"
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
    {
        "table": "elt1_2023-09-18",
        "file": "ELT1-RFP-Selected-Proponents.pdf",
        "columns": {
            # Storage Category pages: no technology column. E-LT1 reports
            # separate summer and winter contract capacity, and combines the
            # zone and the municipality in one "Zone – Location" column.
            9: [
                "proponent",
                "qualified_applicant",
                "project_name",
                "nameplate_capacity_mw",
                "summer_contract_capacity_mw",
                "winter_contract_capacity_mw",
                "price",
                "indigenous_participation",
                "zone_location",
            ],
            # Non-Storage Category page: has an extra "Technology" column.
            10: [
                "proponent",
                "qualified_applicant",  # PDF header: "Eligible Expansion Counterparty"
                "project_name",
                "energy_source",
                "nameplate_capacity_mw",
                "summer_contract_capacity_mw",
                "winter_contract_capacity_mw",
                "price",
                "indigenous_participation",
                "zone_location",
            ],
        },
    },
]

# Rows whose first cell starts with one of these are totals, not projects.
# (Compared without spaces and in lower case, because pdfplumber sometimes
# splits these long labels across cells, e.g. "Total Contr" + "act Capacity".)
TOTAL_ROW_PREFIXES = (
    "total",
    "weighted",
    "storagecategory",  # LT1/E-LT1: "Storage Category Total MW", "... weighted average price"
    "non-storagecatego",
    "storagetotal",  # E-LT1: "Storage Total"
)

# Section headings printed above the tables (LT1 and E-LT1), e.g.
# "Storage Category Selected Proponents", "Storage Category 1",
# "Non-Storage Category Suppliers". The captured part ("Storage Category 1")
# is stored in the "section" column of every project row below the heading.
SECTION_HEADING_PATTERN = re.compile(r"^(Non-Storage Category|Storage Category(?: \d)?)\b")


def column_edges_of_rule(segments: list[dict]) -> list[float]:
    """Return the column edges of one horizontal rule, from its segments.

    The segments' left edges, plus the right edge of the last one, are the
    column edges. Neighbouring segments overlap by ~0.5-1.5 pt (tiny joint
    pieces), so edges closer than 2 pt are merged.
    """
    edges = sorted({s["x0"] for s in segments} | {max(s["x1"] for s in segments)})
    merged_edges = []
    for edge in edges:
        if not merged_edges or edge - merged_edges[-1] > 2:
            merged_edges.append(round(edge, 1))
    return merged_edges


def same_layout(edges_a: list[float], edges_b: list[float], tolerance: float = 3) -> bool:
    """True if two rules have the same columns (same count, edges within 3 pt)."""
    if len(edges_a) != len(edges_b):
        return False
    return all(abs(a - b) <= tolerance for a, b in zip(edges_a, edges_b, strict=True))


def find_table_regions(page) -> list[dict]:
    """Group the horizontal rules of a page into table regions.

    Returns a list of {"top", "bottom", "edges", "n_rules"}: consecutive rules
    (top to bottom) with the same column edges belong to the same table.
    """
    # Row rules are thin rectangles (height < 1.5 pt) wider than a joint piece.
    rules = [r for r in page.rects if r["height"] < 1.5 and r["width"] > 20]

    # One horizontal rule = all the segments at the same height.
    segments_by_y: dict[int, list[dict]] = {}
    for segment in rules:
        segments_by_y.setdefault(round(segment["top"]), []).append(segment)

    regions = []
    for y in sorted(segments_by_y):
        edges = column_edges_of_rule(segments_by_y[y])
        if regions and same_layout(regions[-1]["edges"], edges):
            regions[-1]["bottom"] = y  # same columns: the table continues
            regions[-1]["n_rules"] += 1
        else:
            regions.append({"top": y, "bottom": y, "edges": edges, "n_rules": 1})

    # The rule under the LAST row of a table often belongs to the next region
    # (e.g. the totals rows, which have different columns). Use it as the
    # bottom border, otherwise the last row of each table would be lost.
    for region, next_region in zip(regions, regions[1:], strict=False):
        region["bottom"] = next_region["top"]
        region["n_rules"] += 1
    return regions


def join_cell_lines(cell_text: str | None) -> str:
    """Join the wrapped lines of one cell into a single line of text.

    Lines are joined with a space, except after a hyphen that ends a word
    ("Sables-" + "Spanish Rivers" -> "Sables-Spanish Rivers"). A dash with a
    space before it is a separator, so a space is kept
    ("Bruce -" + "Municipality of ..." -> "Bruce - Municipality of ...").
    """
    if not cell_text:
        return ""
    joined = ""
    for line in cell_text.split("\n"):
        line = line.strip()
        if not line:
            continue
        word_hyphen = joined.endswith("-") and not joined.endswith(" -")
        if joined == "" or word_hyphen:
            joined += line
        else:
            joined += " " + line
    return joined


def compact(text: str) -> str:
    """Lower case, no spaces: for comparing labels that PDFs split oddly."""
    return text.replace(" ", "").lower()


def find_section_headings(page) -> list[tuple[float, str]]:
    """Return (vertical position, heading) for each section heading on a page.

    Lines with "total" or "weighted" are totals, not headings
    (e.g. "Storage Category 1 Total 779.997 ...").
    """
    headings = []
    for line in page.extract_text_lines():
        text = line["text"]
        match = SECTION_HEADING_PATTERN.match(text)
        if match and not re.search(r"\b(total|weighted)\b", text.lower()):
            headings.append((line["top"], match.group(1)))
    return headings


def section_for_row(row_top: float, headings: list[tuple[float, str]], current: str) -> str:
    """The section of a row = the last heading printed above it on the page,
    or the section carried over from the previous page if there is none."""
    for heading_top, heading in headings:
        if heading_top < row_top:
            current = heading
    return current


def extract_project_rows(pdf_path: Path, columns_by_count: dict, table_name: str) -> list[dict]:
    """Read every table region of one PDF and return one dict per project row."""
    project_rows = []
    previous_section = ""  # section at the end of the previous page

    with pdfplumber.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            headings = find_section_headings(page)
            for region in find_table_regions(page):
                if region["n_rules"] < 2:
                    continue  # a single line (e.g. above footnotes) is not a table

                n_columns = len(region["edges"]) - 1
                if n_columns not in columns_by_count:
                    # Totals/sub-header areas have their own (merged) columns. Say
                    # so, so that a real layout change in a new PDF is not silent.
                    print(
                        f"  page {page_number}: skipped a {n_columns}-column area "
                        "(not a project-table layout: totals or sub-headers)"
                    )
                    continue
                column_names = columns_by_count[n_columns]

                # Look only at this region (a little margin above and below).
                area = page.crop((0, region["top"] - 2, page.width, region["bottom"] + 2))
                settings = {
                    "vertical_strategy": "explicit",
                    "explicit_vertical_lines": region["edges"],
                    "horizontal_strategy": "lines",
                }
                # find_tables (not extract_tables) also gives each row's
                # position, which we need to match rows to section headings.
                for table in area.find_tables(settings):
                    for row_box, raw_row in zip(table.rows, table.extract(), strict=True):
                        cells = [join_cell_lines(cell) for cell in raw_row]

                        if all(cell == "" for cell in cells):
                            continue  # empty row
                        if cells[0] == "Proponent":
                            continue  # header row, repeated on every page
                        if compact(cells[0]).startswith(TOTAL_ROW_PREFIXES):
                            # totals (read separately from the text) and sub-header
                            # rows such as "Storage Category 1"
                            continue

                        row_top = row_box.bbox[1]
                        row = dict(zip(column_names, cells, strict=True))
                        row["section"] = section_for_row(row_top, headings, previous_section)
                        row["source_table"] = table_name
                        row["source_file"] = pdf_path.name
                        row["page"] = page_number
                        project_rows.append(row)

            # Carry the last heading of this page over to the next page.
            previous_section = section_for_row(page.height, headings, previous_section)

    return project_rows


# A number like 1,115.10 or $88.84 or 1883.15 or 295, preceded by a space.
# (A footnote marker glued to a word, like "Price2", has no space, so it is not
# taken as a value.)
NUMBER_PATTERN = r"\$?\d[\d,]*(?:\.\d+)?"


def extract_reported_totals(pdf_path: Path, table_name: str) -> list[dict]:
    """Find the 'Total ...' and 'Weighted average ...' lines in the PDF text.

    Example line: "Storage Category 1 Total 779.997 739.247 739.247"
      -> label "Storage Category 1 Total", value_1..value_3 = the three numbers
    """
    totals = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            for line in (page.extract_text() or "").splitlines():
                # A totals line contains the word "total" or "weighted" ...
                is_totals_line = re.search(r"\b(total|weighted)\b", line.lower())
                # ... and ends with one or more numbers.
                match = re.search(rf"((?:\s+{NUMBER_PATTERN})+)\s*$", line)
                if not (is_totals_line and match):
                    continue

                values = match.group(1).split()
                label = line[: match.start()].strip()
                # Remove a footnote marker glued to the last word: "Price2" -> "Price"
                label = re.sub(r"(?<=[A-Za-z])\d$", "", label)

                total = {"source_table": table_name, "label": label}
                for i in range(3):  # up to 3 values on one line (E-LT1)
                    total[f"value_{i + 1}"] = values[i] if i < len(values) else ""
                totals.append(total)
    return totals


def save_csv(rows: list[dict], path: Path) -> None:
    """Save a list of dicts as a CSV file (columns = all keys, in order of
    first appearance)."""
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
