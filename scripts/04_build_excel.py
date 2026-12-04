"""Build the Excel workbook outputs/excel/Canada_Renewables_Tracker.xlsx.

Run:  python scripts/04_build_excel.py   (after scripts 01-03)

Sheets
------
  Summary                 key numbers (live formulas on the data sheets)
  IESO_LT2_Projects       the cleaned LT2 project table
  IESO_by_Technology      pivot-style summary by procurement and technology (formulas)
  AESO_Monthly            the monthly pool price table
  IESO_LT1_ELT1_Projects  earlier capacity procurements, for the price comparison
  Sources_Notes           definitions, methods and sources

Design choices
--------------
- Summary and IESO_by_Technology contain FORMULAS (COUNTIFS / SUMIFS), not
  numbers typed in by Python, so the workbook recalculates if the data changes.
  Excel calculates them when the file is opened.
- Weighted average prices use "helper" columns on the data sheets
  (Price x MWh, Price x MW), so every average is SUMIFS(price x weight) / SUMIFS(weight).
  This is IESO's method: energy weighted by MWh, capacity by MW (tested in Phase 2).
- Key Summary cells get a NAME (e.g. kpi_LT2e_final_price, visible in Excel's
  Name Box). tests/test_excel.py looks cells up by these names.
"""

import re
import zipfile
from datetime import date, datetime
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_PATH = PROJECT_ROOT / "outputs" / "excel" / "Canada_Renewables_Tracker.xlsx"

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
FONT_NAME = "Arial"
FONT = Font(name=FONT_NAME, size=10)
FONT_BOLD = Font(name=FONT_NAME, size=10, bold=True)
FONT_TITLE = Font(name=FONT_NAME, size=14, bold=True, color="1F4E78")
FONT_SECTION = Font(name=FONT_NAME, size=11, bold=True, color="1F4E78")
FONT_NOTE = Font(name=FONT_NAME, size=9, italic=True, color="595959")
FONT_HEADER = Font(name=FONT_NAME, size=10, bold=True, color="FFFFFF")
FONT_HELPER_HEADER = Font(name=FONT_NAME, size=10, bold=True, italic=True, color="404040")
FONT_INPUT = Font(name=FONT_NAME, size=10, color="0000FF")  # blue = typed-in reference value
FILL_HEADER = PatternFill("solid", fgColor="1F4E78")
FILL_HELPER = PatternFill("solid", fgColor="D9D9D9")
FILL_TOTAL = PatternFill("solid", fgColor="DDEBF7")
WRAP = Alignment(wrap_text=True, vertical="center")

# Number formats
FMT_MW = "#,##0.0"  # MW with 1 decimal place
FMT_MWH = "#,##0"
FMT_PRICE = "$#,##0.00"
FMT_PCT = "0.0%"
FMT_INT = "#,##0"
FMT_YEAR = "0"  # 2023, not 2,023
FMT_DATE = "yyyy-mm-dd"

# Units, repeated wherever a price appears
ENERGY_UNIT = "$/MWh"
CAPACITY_UNIT = "$/MW-business day"

# ---------------------------------------------------------------------------
# Data sheet layouts: (CSV column, Excel header, number format)
# ---------------------------------------------------------------------------
LT2_LAYOUT = [
    ("procurement", "Procurement", None),
    ("stream", "Stream", None),
    ("listing_status", "Listing status", None),
    ("proponent", "Proponent", None),
    ("project_name", "Project name", None),
    ("energy_source_raw", "Energy source (as published)", None),
    ("technology", "Technology", None),
    ("contract_capacity_mw", "Contract capacity (MW)", FMT_MW),
    ("expected_annual_production_mwh", "Expected annual production (MWh)", FMT_MWH),
    ("price", "Price", FMT_PRICE),
    ("price_unit", "Price unit", None),
    ("indigenous_participation_pct", "Indigenous participation (%)", FMT_PCT),
    ("indigenous_communities", "Indigenous communities", None),
    ("closest_city_town", "Closest city/town", None),
    ("municipality", "Municipality", None),
    ("zone", "IESO zone", None),
    ("source_file", "Source file", None),
]
EARLIER_LAYOUT = [
    ("procurement", "Procurement", None),
    ("stream", "Stream", None),
    ("category", "Category", None),
    ("storage_subcategory", "Storage subcategory", None),
    ("proponent", "Proponent", None),
    ("qualified_applicant", "Qualified applicant", None),
    ("project_name", "Project name", None),
    ("energy_source_raw", "Energy source (as published)", None),
    ("technology", "Technology", None),
    ("nameplate_capacity_mw", "Nameplate capacity (MW)", FMT_MW),
    ("summer_contract_capacity_mw", "Summer contract capacity (MW)", FMT_MW),
    ("winter_contract_capacity_mw", "Winter contract capacity (MW)", FMT_MW),
    ("contract_capacity_mw", "Contract capacity (MW)", FMT_MW),
    ("price", "Price", FMT_PRICE),
    ("price_unit", "Price unit", None),
    ("indigenous_participation_pct", "Indigenous participation (%)", FMT_PCT),
    ("indigenous_communities", "Indigenous communities", None),
    ("municipality", "Municipality", None),
    ("zone", "IESO zone", None),
    ("source_file", "Source file", None),
]
MONTHLY_LAYOUT = [
    ("month", "Month", None),
    ("year", "Year", FMT_YEAR),
    ("month_start", "Month start", FMT_DATE),
    ("hours_in_period", "Hours in month", FMT_INT),
    ("hours_with_price", "Hours with price", FMT_INT),
    ("missing_hours", "Missing hours", FMT_INT),
    ("avg_price_cad_mwh", "Average pool price ($/MWh)", FMT_PRICE),
    ("min_price_cad_mwh", "Minimum pool price ($/MWh)", FMT_PRICE),
    ("max_price_cad_mwh", "Maximum pool price ($/MWh)", FMT_PRICE),
    ("hours_above_500", "Hours above $500/MWh", FMT_INT),
    ("hours_at_or_below_0", "Hours at or below $0/MWh", FMT_INT),
    ("avg_ail_demand_mw", "Average demand, AIL (MW)", FMT_INT),
]


# ---------------------------------------------------------------------------
# Helpers: writing tables
# ---------------------------------------------------------------------------
class DataSheet:
    """Remembers where each column of a data sheet is, to build formulas."""

    def __init__(self, ws, columns: list[str], n_rows: int):
        self.ws = ws
        self.name = ws.title
        self.letters = {col: get_column_letter(i) for i, col in enumerate(columns, start=1)}
        self.first_row = 2
        self.last_row = n_rows + 1

    def range(self, column: str) -> str:
        """Absolute range of one column, e.g. IESO_LT2_Projects!$H$2:$H$18."""
        letter = self.letters[column]
        return f"{self.name}!${letter}${self.first_row}:${letter}${self.last_row}"


def style_header_row(ws, row: int, n_columns: int, start_column: int = 1) -> None:
    for col in range(start_column, start_column + n_columns):
        cell = ws.cell(row=row, column=col)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")


def write_data_sheet(wb, title: str, df: pd.DataFrame, layout: list) -> DataSheet:
    """Write a DataFrame as a formatted table: bold header, frozen top row,
    autofilter, number formats and column widths."""
    ws = wb.create_sheet(title)
    columns = [csv_col for csv_col, _, _ in layout]
    ws.append([header for _, header, _ in layout])

    for record in df[columns].itertuples(index=False):
        values = []
        for value in record:
            values.append(None if pd.isna(value) else value)
        ws.append(values)

    # Number formats per column; percentages are stored as fractions (50% = 0.5).
    for col_index, (csv_col, _, number_format) in enumerate(layout, start=1):
        for row in range(2, len(df) + 2):
            cell = ws.cell(row=row, column=col_index)
            cell.font = FONT
            if csv_col == "indigenous_participation_pct" and cell.value is not None:
                cell.value = cell.value / 100
            if csv_col == "month_start" and cell.value is not None:
                cell.value = date.fromisoformat(cell.value)
            if number_format:
                cell.number_format = number_format

    style_header_row(ws, 1, len(layout))
    ws.row_dimensions[1].height = 42
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(layout))}{len(df) + 1}"
    set_column_widths(ws, layout)
    return DataSheet(ws, columns, len(df))


def set_column_widths(ws, layout: list) -> None:
    """Width from the longest value in each column (between 10 and 45 characters)."""
    for col_index, (_, header, _) in enumerate(layout, start=1):
        letter = get_column_letter(col_index)
        lengths = [len(str(c.value)) for c in ws[letter][1:] if c.value is not None]
        longest = max(lengths + [len(header) // 2])
        ws.column_dimensions[letter].width = min(max(longest + 2, 10), 45)


def add_helper_column(sheet: DataSheet, key: str, header: str, formula_for_row, note: str) -> None:
    """Add a helper formula column at the right of a data sheet (grey header).

    formula_for_row(row_number) returns the formula for that row, or None to
    leave the cell empty (e.g. a project without a published price).
    """
    ws = sheet.ws
    col_index = ws.max_column + 1
    letter = get_column_letter(col_index)
    sheet.letters[key] = letter

    header_cell = ws.cell(row=1, column=col_index, value=header)
    header_cell.font = FONT_HELPER_HEADER
    header_cell.fill = FILL_HELPER
    header_cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    header_cell.comment = Comment(note, "04_build_excel.py")
    for row in range(sheet.first_row, sheet.last_row + 1):
        formula = formula_for_row(row)
        if formula:
            cell = ws.cell(row=row, column=col_index, value=formula)
            cell.font = FONT
            cell.number_format = FMT_MWH
    ws.column_dimensions[letter].width = 18
    ws.auto_filter.ref = f"A1:{letter}{sheet.last_row}"


def name_cell(wb, name: str, ws, cell_ref: str) -> None:
    """Give a cell a workbook-level name (shown in Excel's Name Box)."""
    column, row = (
        "".join(c for c in cell_ref if c.isalpha()),
        "".join(c for c in cell_ref if c.isdigit()),
    )
    wb.defined_names[name] = DefinedName(name, attr_text=f"{ws.title}!${column}${row}")


# ---------------------------------------------------------------------------
# Formula builders
# ---------------------------------------------------------------------------
def criteria_text(sheet: DataSheet, criteria: dict) -> str:
    """{'procurement': '"LT2e-1"'} -> 'IESO_LT2_Projects!$A$2:$A$18,"LT2e-1"'."""
    return ",".join(f"{sheet.range(col)},{value}" for col, value in criteria.items())


def countifs(sheet: DataSheet, criteria: dict) -> str:
    return f"COUNTIFS({criteria_text(sheet, criteria)})"


def sumifs(sheet: DataSheet, sum_column: str, criteria: dict) -> str:
    return f"SUMIFS({sheet.range(sum_column)},{criteria_text(sheet, criteria)})"


def weighted_price(sheet: DataSheet, helper: str, weight: str, criteria: dict) -> str:
    """SUMIFS(price x weight) / SUMIFS(weight), blank if there is nothing to average."""
    numerator = sumifs(sheet, helper, criteria)
    denominator = sumifs(sheet, weight, criteria)
    return f'IFERROR({numerator}/{denominator},"")'


def q(text: str) -> str:
    """Quote a text criterion for a formula: LT2e-1 -> "LT2e-1"."""
    return f'"{text}"'


# ---------------------------------------------------------------------------
# Sheets
# ---------------------------------------------------------------------------
def add_helpers(lt2: DataSheet, earlier: DataSheet, monthly: DataSheet, lt2_df, earlier_df):
    """Helper columns used by the weighted averages."""
    L = lt2.letters  # noqa: N806 (short alias for column letters)

    def lt2_price_x_mwh(row):
        record = lt2_df.iloc[row - 2]
        has_both = pd.notna(record["price"]) and pd.notna(record["expected_annual_production_mwh"])
        return (
            f"={L['price']}{row}*{L['expected_annual_production_mwh']}{row}" if has_both else None
        )

    def lt2_price_x_mw(row):
        # Only for capacity rows: an energy price ($/MWh) x MW would be meaningless.
        record = lt2_df.iloc[row - 2]
        is_priced_capacity = pd.notna(record["price"]) and record["stream"] == "Capacity"
        return (
            f"={L['price']}{row}*{L['contract_capacity_mw']}{row}" if is_priced_capacity else None
        )

    add_helper_column(
        lt2,
        "price_x_mwh",
        "Helper: Price × MWh",
        lt2_price_x_mwh,
        "Energy price weighting: price x expected annual production. "
        "Weighted average = SUMIFS(this) / SUMIFS(MWh). Empty if no price was published.",
    )
    add_helper_column(
        lt2,
        "price_x_mw",
        "Helper: Price × MW",
        lt2_price_x_mw,
        "Capacity price weighting: price x contract MW (capacity stream only). "
        "Weighted average = SUMIFS(this) / SUMIFS(MW).",
    )

    E = earlier.letters  # noqa: N806
    add_helper_column(
        earlier,
        "price_x_mw",
        "Helper: Price × MW",
        lambda row: f"={E['price']}{row}*{E['contract_capacity_mw']}{row}",
        "Capacity price weighting: price x contract MW (for E-LT1, the higher of "
        "summer and winter capacity, which reproduces IESO's averages).",
    )

    M = monthly.letters  # noqa: N806
    add_helper_column(
        monthly,
        "price_x_hours",
        "Helper: Avg price × hours",
        lambda row: f"={M['avg_price_cad_mwh']}{row}*{M['hours_with_price']}{row}",
        "Annual average = SUMIFS(this, year) / SUMIFS(hours with price, year): "
        "each hour counts once, as in AESO's published averages.",
    )


def build_by_technology(wb, lt2: DataSheet, earlier: DataSheet, lt2_df, earlier_df) -> None:
    ws = wb.create_sheet("IESO_by_Technology", 2)
    headers = [
        "Procurement",
        "Stream",
        "Technology",
        "Projects (all selected)",
        "Contract capacity (MW)",
        "Projects with published price",
        "Capacity with published price (MW)",
        "Expected annual production (MWh)",
        "Weighted average price",
        "Price unit",
        "Weighting",
    ]
    ws["A1"] = "IESO procurement results by technology"
    ws["A1"].font = FONT_TITLE
    ws["A2"] = (
        "Formulas on the project sheets. Weighted averages use only projects with a published "
        "price, weighted as IESO does: energy by MWh, capacity by contract MW. "
        "Never compare $/MWh with $/MW-business day."
    )
    ws["A2"].font = FONT_NOTE
    header_row = 4
    for col, header in enumerate(headers, start=1):
        ws.cell(row=header_row, column=col, value=header)
    style_header_row(ws, header_row, len(headers))
    ws.row_dimensions[header_row].height = 42

    def blocks():
        """(sheet, DataFrame, procurement) for every procurement, LT2 first."""
        for procurement in ["LT2e-1", "LT2c-1"]:
            yield lt2, lt2_df, procurement
        for procurement in ["E-LT1", "LT1"]:
            yield earlier, earlier_df, procurement

    row = header_row + 1
    for sheet, df, procurement in blocks():
        rows_of_procurement = df[df["procurement"] == procurement]
        stream = rows_of_procurement["stream"].iloc[0]
        is_energy = stream == "Energy"
        technologies = sorted(rows_of_procurement["technology"].unique())
        # One row per technology, then an "All technologies" subtotal row.
        for technology in technologies + [None]:
            criteria = {"procurement": f"$A{row}"}
            if technology:
                criteria["technology"] = f"$C{row}"
            priced = dict(criteria)
            if sheet is lt2:
                priced["listing_status"] = q("In final table")

            ws.cell(row=row, column=1, value=procurement)
            ws.cell(row=row, column=2, value=stream)
            ws.cell(row=row, column=3, value=technology or "All technologies")
            ws.cell(row=row, column=4, value="=" + countifs(sheet, criteria))
            ws.cell(row=row, column=5, value="=" + sumifs(sheet, "contract_capacity_mw", criteria))
            ws.cell(row=row, column=6, value="=" + countifs(sheet, priced))
            ws.cell(row=row, column=7, value="=" + sumifs(sheet, "contract_capacity_mw", priced))
            if is_energy:
                ws.cell(
                    row=row,
                    column=8,
                    value="=" + sumifs(sheet, "expected_annual_production_mwh", criteria),
                )
                price = weighted_price(
                    sheet, "price_x_mwh", "expected_annual_production_mwh", priced
                )
            else:
                price = weighted_price(sheet, "price_x_mw", "contract_capacity_mw", priced)
            ws.cell(row=row, column=9, value="=" + price)
            ws.cell(row=row, column=10, value=ENERGY_UNIT if is_energy else CAPACITY_UNIT)
            ws.cell(row=row, column=11, value="by MWh" if is_energy else "by contract MW")

            for col, number_format in [
                (4, FMT_INT),
                (5, FMT_MW),
                (6, FMT_INT),
                (7, FMT_MW),
                (8, FMT_MWH),
                (9, FMT_PRICE),
            ]:
                ws.cell(row=row, column=col).number_format = number_format
            for col in range(1, len(headers) + 1):
                cell = ws.cell(row=row, column=col)
                cell.font = FONT_BOLD if technology is None else FONT
                if technology is None:
                    cell.fill = FILL_TOTAL
            row += 1
        row += 1  # blank row between procurements

    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
    widths = [13, 11, 18, 13, 14, 14, 16, 18, 15, 19, 15]
    for col, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(len(headers))}{row - 2}"


def build_summary(wb, lt2: DataSheet, earlier: DataSheet, monthly: DataSheet, annual_df) -> None:
    ws = wb["Summary"]
    ws["A1"] = "Canadian Renewables Market Tracker: Summary"
    ws["A1"].font = FONT_TITLE
    ws["A2"] = (
        "Built by scripts/04_build_excel.py from data/processed/*.csv. Do not edit by hand: "
        "rerun the pipeline (run_all.py). All prices in Canadian dollars."
    )
    ws["A2"].font = FONT_NOTE
    ws.freeze_panes = "A4"

    row = 4

    def section(title: str, headers: list[str]) -> int:
        """Write a section title and its header row; return the first data row."""
        nonlocal row
        ws.cell(row=row, column=1, value=title).font = FONT_SECTION
        row += 1
        for col, header in enumerate(headers, start=1):
            ws.cell(row=row, column=col, value=header)
        style_header_row(ws, row, len(headers))
        ws.row_dimensions[row].height = 32
        row += 1
        return row

    def write_row(values: list, formats: list, bold: bool = False, names: dict | None = None):
        """Write one row; names = {column number: defined name} for key cells."""
        nonlocal row
        for col, (value, number_format) in enumerate(zip(values, formats, strict=True), start=1):
            cell = ws.cell(row=row, column=col, value=value)
            cell.font = FONT_BOLD if bold else FONT
            if bold:
                cell.fill = FILL_TOTAL
            if number_format:
                cell.number_format = number_format
            cell.alignment = Alignment(vertical="center", wrap_text=(col == len(values)))
        for col, name in (names or {}).items():
            name_cell(wb, name, ws, f"{get_column_letter(col)}{row}")
        row += 1

    # --- Section 1: LT2 by stream -------------------------------------------
    section(
        "IESO LT2 Window 1: procurement results by stream",
        [
            "Group",
            "Projects",
            "Contract capacity (MW)",
            "Expected annual production (MWh)",
            "Weighted average price",
            "Price unit",
            "Notes",
        ],
    )
    fmt = [None, FMT_INT, FMT_MW, FMT_MWH, FMT_PRICE, None, None]
    energy = {"procurement": q("LT2e-1")}
    final = {"procurement": q("LT2e-1"), "listing_status": q("In final table")}
    capacity = {"procurement": q("LT2c-1")}
    first_stream_row = row
    write_row(
        [
            "LT2e-1 Energy: all selected (Apr 2026)",
            "=" + countifs(lt2, energy),
            "=" + sumifs(lt2, "contract_capacity_mw", energy),
            "=" + sumifs(lt2, "expected_annual_production_mwh", energy),
            None,
            ENERGY_UNIT,
            "IESO overview (Apr 2026): 14 projects, 1,315.10 MW, 3,020,156.91 MWh",
        ],
        fmt,
        names={2: "kpi_LT2e_all_projects", 3: "kpi_LT2e_all_mw", 4: "kpi_LT2e_all_mwh"},
    )
    write_row(
        [
            "LT2e-1 Energy: in final price table (May 2026)",
            "=" + countifs(lt2, final),
            "=" + sumifs(lt2, "contract_capacity_mw", final),
            "=" + sumifs(lt2, "expected_annual_production_mwh", final),
            "=" + weighted_price(lt2, "price_x_mwh", "expected_annual_production_mwh", final),
            ENERGY_UNIT,
            "Weighted by MWh. Gichigami Wind (200 MW) is in the April table but not the May "
            "table; IESO (Jul 2026) says one selected proponent did not execute its contract",
        ],
        fmt,
        names={
            2: "kpi_LT2e_final_projects",
            3: "kpi_LT2e_final_mw",
            4: "kpi_LT2e_final_mwh",
            5: "kpi_LT2e_final_price",
        },
    )
    write_row(
        [
            "LT2c-1 Capacity (Jul 2026)",
            "=" + countifs(lt2, capacity),
            "=" + sumifs(lt2, "contract_capacity_mw", capacity),
            None,
            "=" + weighted_price(lt2, "price_x_mw", "contract_capacity_mw", capacity),
            CAPACITY_UNIT,
            "Weighted by contract MW. All three are battery storage projects",
        ],
        fmt,
        names={2: "kpi_LT2c_projects", 3: "kpi_LT2c_mw", 5: "kpi_LT2c_price"},
    )
    write_row(
        [
            "LT2 Window 1 total (all selected)",
            f"=B{first_stream_row}+B{first_stream_row + 2}",
            f"=C{first_stream_row}+C{first_stream_row + 2}",
            None,
            None,
            None,
            "Energy (all selected) + capacity. Prices are not combined: different units",
        ],
        fmt,
        bold=True,
        names={2: "kpi_LT2_total_projects", 3: "kpi_LT2_total_mw"},
    )
    total_mw_cell = f"$C${row - 1}"
    row += 1

    # --- Section 2: LT2 by technology ---------------------------------------
    section(
        "IESO LT2 Window 1: contracted capacity by technology (all selected projects)",
        ["Technology", "Projects", "Contract capacity (MW)", "Share of LT2 MW", "", "", "Notes"],
    )
    for technology in ["Solar", "Wind", "Battery Storage"]:
        criteria = {"technology": q(technology)}
        key = technology.replace(" ", "_")
        write_row(
            [
                technology,
                "=" + countifs(lt2, criteria),
                "=" + sumifs(lt2, "contract_capacity_mw", criteria),
                f"=C{row}/{total_mw_cell}",
                None,
                None,
                "Prices by technology: see sheet IESO_by_Technology",
            ],
            [None, FMT_INT, FMT_MW, FMT_PCT, None, None, None],
            names={2: f"kpi_tech_{key}_projects", 3: f"kpi_tech_{key}_mw"},
        )
    row += 1

    # --- Section 3: storage capacity prices across procurements ------------
    section(
        "Battery storage capacity prices across IESO procurements",
        [
            "Procurement",
            "Projects",
            "Contract capacity (MW)",
            "",
            "Weighted average price",
            "Price unit",
            "Notes",
        ],
    )
    storage_rows = [
        (earlier, "E-LT1", "E-LT1 (results Sep 2023)", "kpi_storage_ELT1"),
        (earlier, "LT1", "LT1 (results table Apr 2026)", "kpi_storage_LT1"),
        (lt2, "LT2c-1", "LT2c-1 (results Jul 2026)", "kpi_storage_LT2c"),
    ]
    for sheet, procurement, label, name in storage_rows:
        criteria = {"procurement": q(procurement), "technology": q("Battery Storage")}
        write_row(
            [
                label,
                "=" + countifs(sheet, criteria),
                "=" + sumifs(sheet, "contract_capacity_mw", criteria),
                None,
                "=" + weighted_price(sheet, "price_x_mw", "contract_capacity_mw", criteria),
                CAPACITY_UNIT,
                "Weighted by contract MW. Same unit and method; contract terms differ by RFP",
            ],
            [None, FMT_INT, FMT_MW, None, FMT_PRICE, None, None],
            names={5: f"{name}_price", 3: f"{name}_mw"},
        )
    row += 1

    # --- Section 4: AESO by year ------------------------------------------------
    section(
        "AESO Alberta pool price by year (Alberta local time)",
        [
            "Year",
            "Months of data",
            "Hours",
            "Average pool price ($/MWh)",
            "AESO published average ($/MWh)",
            "Hours above $500 / at $0",
            "Notes",
        ],
    )
    published = {2023: 133.63, 2024: 62.78}  # AESO 2024 Annual Market Statistics, Table 1
    for record in annual_df.itertuples():
        year = int(record.year)
        by_year = {"year": f"$A{row}"}
        note = "" if record.is_full_year else "Jan-Nov only (partial year)"
        average = (
            f"={sumifs(monthly, 'price_x_hours', by_year)}"
            f"/{sumifs(monthly, 'hours_with_price', by_year)}"
        )
        hours_high_low = (
            f'={sumifs(monthly, "hours_above_500", by_year)}&" / "&'
            f"{sumifs(monthly, 'hours_at_or_below_0', by_year)}"
        )
        write_row(
            [
                year,
                "=" + countifs(monthly, by_year),
                "=" + sumifs(monthly, "hours_in_period", by_year),
                average,
                published.get(year),
                hours_high_low,
                note,
            ],
            [FMT_YEAR, FMT_INT, FMT_INT, FMT_PRICE, FMT_PRICE, None, None],
            names={4: f"kpi_AESO_{year}_avg", 3: f"kpi_AESO_{year}_hours"},
        )
        if year in published:
            cell = ws.cell(row=row - 1, column=5)
            cell.font = FONT_INPUT
            cell.comment = Comment(
                "Typed-in reference value (blue). Source: AESO 2024 Annual Market Statistics "
                "(March 2025), Table 1, pool price 'Daily Average'.",
                "04_build_excel.py",
            )
    # Separate named cells for the hour counts (the text column above is for reading).
    row += 1
    section(
        "AESO price extremes by year",
        ["Year", "Hours above $500/MWh", "Hours at or below $0/MWh", "", "", "", "Notes"],
    )
    for record in annual_df.itertuples():
        year = int(record.year)
        by_year = {"year": f"$A{row}"}
        write_row(
            [
                year,
                "=" + sumifs(monthly, "hours_above_500", by_year),
                "=" + sumifs(monthly, "hours_at_or_below_0", by_year),
                None,
                None,
                None,
                "" if record.is_full_year else "Jan-Nov only (partial year)",
            ],
            [FMT_YEAR, FMT_INT, FMT_INT, None, None, None, None],
            names={2: f"kpi_AESO_{year}_hours_above_500", 3: f"kpi_AESO_{year}_hours_at_0"},
        )

    widths = [44, 11, 14, 17, 17, 19, 60]
    for col, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col)].width = width


def build_sources_notes(wb) -> None:
    ws = wb.create_sheet("Sources_Notes")
    ws["A1"] = "Sources, definitions and methods"
    ws["A1"].font = FONT_TITLE
    rows = [
        ("Item", "Details"),
        (
            "IESO LT2 results",
            "LT2e-1 final results 2026-04-09 and with prices 2026-05-08; LT2c-1 final results with "
            "individual prices 2026-07-02; LT2 Window 1 results overview (Apr 2026). ieso.ca",
        ),
        (
            "IESO LT1 / E-LT1 results",
            "LT1 RFP results table (2026-04-17 version); "
            "E-LT1 RFP selected proponents (2023-09-18). ieso.ca",
        ),
        (
            "AESO pool price",
            "AESO ETS 'Historical Pool Price' report, hourly, 2023-01-01 to 2026-11-30 "
            "(Alberta local time).",
        ),
        ("AESO published averages", "AESO 2024 Annual Market Statistics (March 2025), Table 1."),
        (
            "Price units",
            "Energy: $/MWh. Capacity (LT2c-1, LT1, E-LT1): $/MW-business day. Never compare or "
            "average prices with different units.",
        ),
        (
            "Weighted average prices",
            "IESO's method, reproduced by the tests: energy weighted by expected annual production "
            "(MWh); capacity weighted by contract MW.",
        ),
        (
            "LT2e-1 'Listing status'",
            "'In final table' = in the May 2026 price table. Gichigami Wind Project is in the "
            "April 2026 table (and the overview totals) but not in the May table. IESO's "
            "July 8, 2026 Window 2 presentation (slide 13) says one selected proponent did not "
            "execute its contract (target missed by ~628 GWh); the project is not named.",
        ),
        (
            "E-LT1 contract capacity",
            "The higher of summer and winter contract capacity "
            "(equal for storage; winter for gas).",
        ),
        (
            "Storage technology",
            "IESO's storage tables do not name the technology; classified as Battery Storage "
            "(3 E-LT1 project names do not say 'battery': assumption, to verify).",
        ),
        (
            "AESO averages",
            "Simple average over hours (each hour counts once). 2026 covers January-November only.",
        ),
        (
            "Helper columns",
            "Grey columns at the right of the data sheets (Price × MWh, Price × MW, Avg price × "
            "hours) feed the weighted averages.",
        ),
        (
            "Full documentation",
            "data/SOURCES.md, data/processed/DATA_QUALITY_IESO.md, DATA_QUALITY_AESO.md",
        ),
    ]
    for i, (item, details) in enumerate(rows, start=3):
        ws.cell(row=i, column=1, value=item).font = FONT_BOLD
        ws.cell(row=i, column=2, value=details).font = FONT
        ws.cell(row=i, column=2).alignment = WRAP
    style_header_row(ws, 3, 2)
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 110
    ws.freeze_panes = "A4"


def make_reproducible(path: Path, timestamp: datetime) -> None:
    """Make rebuilds byte-identical when the data has not changed.

    An .xlsx file is a zip archive of XML files. openpyxl stamps the current
    time in two places: the "created/modified" properties (docProps/core.xml)
    and the date of every file inside the zip. So each rebuild differed from the
    last even with identical data, and git always showed the workbook as changed.
    Here we rewrite the archive with one fixed timestamp instead.
    """
    with zipfile.ZipFile(path) as source:
        parts = [(info.filename, source.read(info.filename)) for info in source.infolist()]
    stamp = timestamp.strftime("%Y-%m-%dT%H:%M:%SZ").encode()
    with zipfile.ZipFile(path, "w") as target:
        for name, data in parts:
            if name == "docProps/core.xml":
                data = re.sub(
                    rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*", rb"\g<1>" + stamp, data
                )
            entry = zipfile.ZipInfo(name, date_time=timestamp.timetuple()[:6])
            entry.compress_type = zipfile.ZIP_DEFLATED
            target.writestr(entry, data)


def main() -> None:
    lt2_df = pd.read_csv(PROCESSED_DIR / "ieso_lt2_projects.csv")
    earlier_df = pd.read_csv(PROCESSED_DIR / "ieso_lt1_elt1_projects.csv")
    monthly_df = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_monthly.csv")
    annual_df = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv")

    wb = Workbook()
    wb.active.title = "Summary"  # the first, default sheet

    lt2 = write_data_sheet(wb, "IESO_LT2_Projects", lt2_df, LT2_LAYOUT)
    monthly = write_data_sheet(wb, "AESO_Monthly", monthly_df, MONTHLY_LAYOUT)
    earlier = write_data_sheet(wb, "IESO_LT1_ELT1_Projects", earlier_df, EARLIER_LAYOUT)
    add_helpers(lt2, earlier, monthly, lt2_df, earlier_df)

    build_by_technology(wb, lt2, earlier, lt2_df, earlier_df)  # inserted as 3rd sheet
    build_summary(wb, lt2, earlier, monthly, annual_df)
    build_sources_notes(wb)

    # Ask Excel to calculate every formula when the file is opened.
    wb.calculation.fullCalcOnLoad = True

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUTPUT_PATH)
    # Fixed timestamp = the last hour of AESO data, so the same data -> the same file.
    make_reproducible(OUTPUT_PATH, datetime.fromisoformat(annual_df["last_hour"].max()))
    print(f"Saved {OUTPUT_PATH.relative_to(PROJECT_ROOT)}")
    print("Sheets:", ", ".join(wb.sheetnames))
    print(f"Named key cells: {len(wb.defined_names)}")


if __name__ == "__main__":
    main()
