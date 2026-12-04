"""Build the Power BI report as a Power BI Project (PBIP): plain text files, no clicking.

Run:  python scripts/07_build_powerbi_report.py   (after 06_prepare_powerbi.py)

Output (open the .pbip file with Power BI Desktop, then click Home -> Refresh)
------
  powerbi/Canada_Renewables_Tracker.pbip              the file you open
  powerbi/Canada_Renewables_Tracker.SemanticModel/    the data model, in TMDL
      definition/tables/*.tmdl                        tables, column types, measures (DAX)
      definition/relationships.tmdl                   the 3 star-schema relationships
      definition/expressions.tmdl                     where the CSV files are read from
  powerbi/Canada_Renewables_Tracker.Report/           the 3 report pages, in PBIR (JSON)
      definition/pages/<page>/visuals/<visual>/visual.json

What is PBIP? Power BI Desktop can save a report as a folder of text files instead of one
binary .pbix file. TMDL (Tabular Model Definition Language) describes the data model and
PBIR (Power BI enhanced report format) describes the pages and visuals. Because they are
text, this script can write them, git can show what changed, and tests can check them.

Data source: by default the report reads the CSV files from this project's public GitHub
repository, so it works on any computer. To use your local files instead, in Power BI
Desktop: Home -> Transform data -> Edit parameters -> DataLocation = the full path of
powerbi/tables/ ending with a backslash.

The DAX measures below are the same as in powerbi/POWER_BI_GUIDE.md (a test checks this).
"""

import argparse
import json
import shutil
import uuid
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
POWERBI_DIR = PROJECT_ROOT / "powerbi"
TABLES_DIR = POWERBI_DIR / "tables"
ASSETS_DIR = POWERBI_DIR / "report_assets"
THEME_PATH = POWERBI_DIR / "theme.json"

PROJECT_NAME = "Canada_Renewables_Tracker"
GITHUB_DATA_URL = (
    "https://raw.githubusercontent.com/surajsonule/canada-renewables-tracker/main/powerbi/tables/"
)
BASE_THEME = "Fluent2-CY26SU11"  # Power BI Desktop's built-in theme, November 2026
CUSTOM_THEME_FILE = "CanadianRenewablesTheme.json"
CULTURE = "en-CA"  # Canadian English: number and date formats, CSV parsing

# Fixed namespace: the same object name always gets the same ID (reproducible files)
ID_NAMESPACE = uuid.UUID("6f1c2a4e-3b7d-4c55-9a8e-2d5f0b9e7c11")

# Microsoft's published file formats (https://github.com/microsoft/json-schemas)
SCHEMA_BASE = "https://developer.microsoft.com/json-schemas/fabric"
SCHEMAS = {
    "pbip": f"{SCHEMA_BASE}/pbip/pbipProperties/1.0.0/schema.json",
    "pbir": f"{SCHEMA_BASE}/item/report/definitionProperties/2.0.0/schema.json",
    "pbism": f"{SCHEMA_BASE}/item/semanticModel/definitionProperties/1.0.0/schema.json",
    "version": f"{SCHEMA_BASE}/item/report/definition/versionMetadata/1.0.0/schema.json",
    "report": f"{SCHEMA_BASE}/item/report/definition/report/3.3.0/schema.json",
    "pages": f"{SCHEMA_BASE}/item/report/definition/pagesMetadata/1.1.0/schema.json",
    "page": f"{SCHEMA_BASE}/item/report/definition/page/2.1.0/schema.json",
    "visual": f"{SCHEMA_BASE}/item/report/definition/visualContainer/2.13.0/schema.json",
}

# --------------------------------------------------------------------------------------
# 1. The data model: column types (same as the table in POWER_BI_GUIDE.md, section 2)
# --------------------------------------------------------------------------------------
TEXT, DECIMAL, WHOLE, BOOL, DATE, DATETIME = "text", "decimal", "whole", "bool", "date", "datetime"

# kind -> (TMDL dataType, Power Query type, default format string, default summarizeBy)
KINDS = {
    TEXT: ("string", "type text", None, "none"),
    DECIMAL: ("double", "type number", "#,0.00", "sum"),
    WHOLE: ("int64", "Int64.Type", "0", "none"),
    BOOL: ("boolean", "type logical", None, "none"),
    DATE: ("dateTime", "type date", "yyyy-mm-dd", "none"),
    DATETIME: ("dateTime", "type datetime", "yyyy-mm-dd hh:nn", "none"),
}

COLUMN_KINDS = {
    "fact_ieso_projects": {
        "contract_capacity_mw": DECIMAL,
        "expected_annual_production_mwh": DECIMAL,
        "price": DECIMAL,
        "indigenous_participation": DECIMAL,
        "has_price": BOOL,
        # every other column: text
    },
    "fact_aeso_hourly": {
        "datetime_utc": DATETIME,
        "datetime_local": DATETIME,
        "date": DATE,
        "hour_beginning": WHOLE,
        "hour_ending": WHOLE,
        "is_repeated_hour": BOOL,
        "pool_price_cad_mwh": DECIMAL,
        "ail_demand_mw": DECIMAL,
        # utc_offset, hour_ending_label ("HE02*" must stay text): text
    },
    "dim_procurement": {"document_date": DATE, "procurement_sort": WHOLE},
    "dim_technology": {"technology_sort": WHOLE},
    "dim_date": {
        "date": DATE,
        "month_start": DATE,
        "year": WHOLE,
        "month_number": WHOLE,
        "day_of_week_number": WHOLE,
        "is_weekend": BOOL,
        "is_full_year": BOOL,
    },
}
TABLE_ORDER = list(COLUMN_KINDS)

# Format and summarization that differ from the defaults above: (format, summarizeBy)
COLUMN_OVERRIDES = {
    ("fact_ieso_projects", "contract_capacity_mw"): ("#,0.0##", "sum"),
    ("fact_ieso_projects", "expected_annual_production_mwh"): ("#,0", "sum"),
    ("fact_ieso_projects", "price"): ("#,0.00", "none"),  # never add prices together
    ("fact_ieso_projects", "indigenous_participation"): ("0%", "none"),
    ("fact_aeso_hourly", "pool_price_cad_mwh"): ("#,0.00", "average"),
    ("fact_aeso_hourly", "ail_demand_mw"): ("#,0", "average"),
}

# Fact-table keys are hidden: always filter with the dimension columns (guide, step 3.5)
HIDDEN_COLUMNS = {
    ("fact_ieso_projects", "procurement"),
    ("fact_ieso_projects", "technology"),
    ("fact_aeso_hourly", "date"),
    ("dim_procurement", "procurement_sort"),
    ("dim_technology", "technology_sort"),
}

# Text columns that must sort in a set order, not alphabetically (guide, step 3.4)
SORT_BY = {
    ("dim_procurement", "procurement"): "procurement_sort",
    ("dim_technology", "technology"): "technology_sort",
    ("dim_date", "month_name"): "month_number",
    ("dim_date", "day_name"): "day_of_week_number",
    ("dim_date", "year_label"): "year",
}

# Many-to-one relationships: (from fact column) -> (to dimension key). Single direction.
RELATIONSHIPS = [
    ("fact_ieso_projects", "procurement", "dim_procurement", "procurement"),
    ("fact_ieso_projects", "technology", "dim_technology", "technology"),
    ("fact_aeso_hourly", "date", "dim_date", "date"),
]

# --------------------------------------------------------------------------------------
# 2. Measures (DAX): identical to POWER_BI_GUIDE.md, section 4
# --------------------------------------------------------------------------------------
IESO_FOLDER, AESO_FOLDER = "IESO procurement", "AESO pool price"
CURRENCY, WHOLE_NUMBER, PERCENT = r"\$#,0.00", "#,0", "0.0%"

MEASURES = [
    # (name, DAX expression, format string, display folder)
    ("Projects", "COUNTROWS ( fact_ieso_projects )", WHOLE_NUMBER, IESO_FOLDER),
    ("Contract MW", "SUM ( fact_ieso_projects[contract_capacity_mw] )", "#,0.0", IESO_FOLDER),
    (
        "Expected Annual MWh",
        "SUM ( fact_ieso_projects[expected_annual_production_mwh] )",
        WHOLE_NUMBER,
        IESO_FOLDER,
    ),
    (
        "Projects With Price",
        "CALCULATE ( [Projects], fact_ieso_projects[has_price] = TRUE () )",
        WHOLE_NUMBER,
        IESO_FOLDER,
    ),
    (
        "Share Of MW",
        """DIVIDE (
    [Contract MW],
    CALCULATE ( [Contract MW], REMOVEFILTERS ( dim_technology ) )
)""",
        PERCENT,
        IESO_FOLDER,
    ),
    (
        "Price Unit",
        """CALCULATE (
    SELECTEDVALUE ( fact_ieso_projects[price_unit], "Mixed units: select one stream" ),
    fact_ieso_projects[has_price] = TRUE ()
)""",
        None,
        IESO_FOLDER,
    ),
    (
        "Weighted Avg Price",
        """-- IESO's method: energy prices weighted by expected annual MWh,
-- capacity prices weighted by contract MW. Only projects with a published price.
-- Returns BLANK if the selection mixes $/MWh and $/MW-business day.
VAR PricedProjects =
    FILTER ( fact_ieso_projects, fact_ieso_projects[has_price] = TRUE () )
VAR Unit =
    CALCULATE (
        SELECTEDVALUE ( fact_ieso_projects[price_unit] ),
        fact_ieso_projects[has_price] = TRUE ()
    )
VAR EnergyAverage =
    DIVIDE (
        SUMX ( PricedProjects, fact_ieso_projects[price] * fact_ieso_projects[expected_annual_production_mwh] ),
        SUMX ( PricedProjects, fact_ieso_projects[expected_annual_production_mwh] )
    )
VAR CapacityAverage =
    DIVIDE (
        SUMX ( PricedProjects, fact_ieso_projects[price] * fact_ieso_projects[contract_capacity_mw] ),
        SUMX ( PricedProjects, fact_ieso_projects[contract_capacity_mw] )
    )
RETURN
    SWITCH (
        Unit,
        "$/MWh", EnergyAverage,
        "$/MW-business day", CapacityAverage,
        BLANK ()
    )""",  # noqa: E501 (DAX lines copied unchanged from the guide)
        CURRENCY,
        IESO_FOLDER,
    ),
    ("Technology Colour", "SELECTEDVALUE ( dim_technology[colour_hex] )", None, IESO_FOLDER),
    ("Hours", "COUNTROWS ( fact_aeso_hourly )", WHOLE_NUMBER, AESO_FOLDER),
    ("Avg Pool Price", "AVERAGE ( fact_aeso_hourly[pool_price_cad_mwh] )", CURRENCY, AESO_FOLDER),
    ("Max Pool Price", "MAX ( fact_aeso_hourly[pool_price_cad_mwh] )", CURRENCY, AESO_FOLDER),
    (
        "Hours At $0",
        "CALCULATE ( [Hours], fact_aeso_hourly[pool_price_cad_mwh] <= 0 )",
        WHOLE_NUMBER,
        AESO_FOLDER,
    ),
    (
        "Hours Above $500",
        "CALCULATE ( [Hours], fact_aeso_hourly[pool_price_cad_mwh] > 500 )",
        WHOLE_NUMBER,
        AESO_FOLDER,
    ),
    ("Share Of Hours At $0", "DIVIDE ( [Hours At $0], [Hours] )", PERCENT, AESO_FOLDER),
    (
        "Avg Price Evening (17:00-20:59)",
        """-- Hours beginning 17:00 to 20:00 (= HE18 to HE21 in AESO's hour-ending terms):
-- the highest-price hours of the day in this data (see chart 06).
-- Our own definition, not an AESO "on-peak" definition.
CALCULATE (
    [Avg Pool Price],
    fact_aeso_hourly[hour_beginning] >= 17,
    fact_aeso_hourly[hour_beginning] <= 20
)""",
        CURRENCY,
        AESO_FOLDER,
    ),
    ("Avg Demand MW", "AVERAGE ( fact_aeso_hourly[ail_demand_mw] )", WHOLE_NUMBER, AESO_FOLDER),
    (
        "Avg Price Previous Year",
        "CALCULATE ( [Avg Pool Price], SAMEPERIODLASTYEAR ( dim_date[date] ) )",
        CURRENCY,
        AESO_FOLDER,
    ),
    (
        "Avg Price YoY %",
        """-- Only meaningful for one year (or part of one year): blank for several years
IF (
    HASONEVALUE ( dim_date[year] ),
    DIVIDE ( [Avg Pool Price] - [Avg Price Previous Year], [Avg Price Previous Year] )
)""",
        PERCENT,
        AESO_FOLDER,
    ),
]
MEASURE_TABLE = "_Measures"


# --------------------------------------------------------------------------------------
# 3. Small helpers
# --------------------------------------------------------------------------------------
def stable_id(*parts: str) -> str:
    """Same input -> same ID, so rebuilding gives identical files."""
    return str(uuid.uuid5(ID_NAMESPACE, "/".join(parts)))


def tmdl_name(name: str) -> str:
    """TMDL needs quotes around names with spaces or symbols: Avg Pool Price -> 'Avg Pool Price'."""
    simple = name.replace("_", "a").isalnum() and not name[0].isdigit()
    return name if simple else "'" + name.replace("'", "''") + "'"


def indent(text: str, tabs: int) -> list[str]:
    """Indent every line of a multi-line expression (DAX or Power Query) with tabs."""
    return ["\t" * tabs + line if line.strip() else "" for line in text.splitlines()]


def write_text(path: Path, text: str) -> None:
    """UTF-8 without BOM, Windows-independent line endings (\\n)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as file:
        file.write(text.rstrip("\n") + "\n")


def write_json(path: Path, data: dict) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False))


def csv_columns(table: str) -> list[str]:
    """Column names, in file order, read from the CSV written by 06_prepare_powerbi.py."""
    return list(pd.read_csv(TABLES_DIR / f"{table}.csv", nrows=0, encoding="utf-8-sig").columns)


# --------------------------------------------------------------------------------------
# 4. Semantic model files (TMDL)
# --------------------------------------------------------------------------------------
LOAD_CSV_FUNCTION = """(fileName as text) as table =>
let
    // DataLocation is a web address (default: this project's GitHub repository)
    // or a local folder path ending with a backslash, for example C:\\...\\powerbi\\tables\\
    Raw =
        if Text.StartsWith(DataLocation, "http") then
            Web.Contents(DataLocation & fileName)
        else
            File.Contents(DataLocation & fileName),
    Csv = Csv.Document(Raw, [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Csv, [PromoteAllScalars = true]),
    // Empty cells become null (blank in Power BI) instead of empty text
    Cleaned = Table.TransformColumns(Promoted, {}, each if _ = "" then null else _)
in
    Cleaned"""


def expressions_tmdl(data_location: str) -> str:
    """The DataLocation parameter and the shared CSV-loading function."""
    value = '"' + data_location.replace('"', '""') + '"'
    meta = 'meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]'
    lines = [
        "/// Where the CSV files are read from: a web address or a local folder ending with \\",
        f"expression DataLocation = {value} {meta}",
        f"\tlineageTag: {stable_id('expression', 'DataLocation')}",
        "",
        "\tannotation PBI_ResultType = Text",
        "",
        "/// Reads one CSV file from DataLocation (UTF-8, header row, empty cells as null)",
        "expression LoadCsv =",
        *indent(LOAD_CSV_FUNCTION, 2),
        f"\tlineageTag: {stable_id('expression', 'LoadCsv')}",
        "",
        "\tannotation PBI_ResultType = Function",
    ]
    return "\n".join(lines)


def table_tmdl(table: str) -> str:
    """One data table: its columns (type, format, sort order) and the query that loads it."""
    lines = [f"table {tmdl_name(table)}", f"\tlineageTag: {stable_id('table', table)}", ""]
    if table == "dim_date":
        lines[1:1] = ["\tdataCategory: Time"]  # = "Mark as date table" (key: the date column)

    type_pairs = []
    for column in csv_columns(table):
        kind = COLUMN_KINDS[table].get(column, TEXT)
        data_type, m_type, fmt, summarize = KINDS[kind]
        fmt, summarize = COLUMN_OVERRIDES.get((table, column), (fmt, summarize))
        type_pairs.append(f'{{"{column}", {m_type}}}')

        lines.append(f"\tcolumn {tmdl_name(column)}")
        lines.append(f"\t\tdataType: {data_type}")
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        if (table, column) in HIDDEN_COLUMNS:
            lines.append("\t\tisHidden")
        if table == "dim_date" and column == "date":
            lines.append("\t\tisKey")
        lines.append(f"\t\tlineageTag: {stable_id('column', table, column)}")
        lines.append(f"\t\tsummarizeBy: {summarize}")
        lines.append(f"\t\tsourceColumn: {column}")
        if (table, column) in SORT_BY:
            lines.append(f"\t\tsortByColumn: {tmdl_name(SORT_BY[(table, column)])}")
        lines += ["", "\t\tannotation SummarizationSetBy = Automatic"]
        if kind == DATE:
            lines.append("\t\tannotation UnderlyingDateTimeDataType = Date")
        lines.append("")

    # Power Query: read the CSV, then set every column's type with Canadian parsing rules
    type_list = ",\n".join(f"        {pair}" for pair in type_pairs)
    query = (
        "let\n"
        f'    Source = LoadCsv("{table}.csv"),\n'
        "    Typed = Table.TransformColumnTypes(\n"
        "        Source,\n"
        "        {\n"
        f"{type_list.replace('        {', '            {')}\n"
        "        },\n"
        f'        "{CULTURE}"\n'
        "    )\n"
        "in\n"
        "    Typed"
    )
    lines += [
        f"\tpartition {tmdl_name(table)} = m",
        "\t\tmode: import",
        "\t\tsource =",
        *indent(query, 4),
        "",
        "\tannotation PBI_ResultType = Table",
    ]
    return "\n".join(lines)


def measures_table_tmdl() -> str:
    """_Measures: an empty table that only holds the measures, so they are easy to find."""
    lines = [f"table {MEASURE_TABLE}", f"\tlineageTag: {stable_id('table', MEASURE_TABLE)}", ""]
    for name, dax, fmt, folder in MEASURES:
        if "\n" in dax:
            lines.append(f"\tmeasure {tmdl_name(name)} =")
            lines += indent(dax, 3)
        else:
            lines.append(f"\tmeasure {tmdl_name(name)} = {dax}")
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        lines.append(f"\t\tdisplayFolder: {folder}")
        lines += [f"\t\tlineageTag: {stable_id('measure', name)}", ""]
    lines += [
        "\tcolumn Measures",
        "\t\tdataType: string",
        "\t\tisHidden",
        f"\t\tlineageTag: {stable_id('column', MEASURE_TABLE, 'Measures')}",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: Measures",
        "",
        f"\tpartition {MEASURE_TABLE} = m",
        "\t\tmode: import",
        "\t\tsource =",
        *indent("let\n    Source = #table(type table [Measures = text], {})\nin\n    Source", 4),
        "",
        "\tannotation PBI_ResultType = Table",
    ]
    return "\n".join(lines)


def relationships_tmdl() -> str:
    lines = []
    for from_table, from_col, to_table, to_col in RELATIONSHIPS:
        lines += [
            f"relationship {stable_id('relationship', from_table, from_col)}",
            f"\tfromColumn: {tmdl_name(from_table)}.{tmdl_name(from_col)}",
            f"\ttoColumn: {tmdl_name(to_table)}.{tmdl_name(to_col)}",
            "",
        ]
    return "\n".join(lines)


def model_tmdl() -> str:
    query_order = json.dumps(["DataLocation", "LoadCsv", *TABLE_ORDER, MEASURE_TABLE])
    lines = [
        "model Model",
        f"\tculture: {CULTURE}",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        f"\tsourceQueryCulture: {CULTURE}",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        f"annotation PBI_QueryOrder = {query_order}",
        "",
        "annotation __PBI_TimeIntelligenceEnabled = 0",  # no hidden auto date tables
        "",
        *[f"ref table {tmdl_name(t)}" for t in [*TABLE_ORDER, MEASURE_TABLE]],
    ]
    return "\n".join(lines)


def write_semantic_model(model_dir: Path, data_location: str) -> None:
    definition = model_dir / "definition"
    if definition.exists():
        shutil.rmtree(definition)  # .pbi/ (Power BI's local cache and settings) is kept
    write_json(model_dir / "definition.pbism", {"$schema": SCHEMAS["pbism"], "version": "4.2"})
    write_text(definition / "database.tmdl", "database\n\tcompatibilityLevel: 1600")
    write_text(definition / "model.tmdl", model_tmdl())
    write_text(definition / "expressions.tmdl", expressions_tmdl(data_location))
    write_text(definition / "relationships.tmdl", relationships_tmdl())
    for table in TABLE_ORDER:
        write_text(definition / "tables" / f"{table}.tmdl", table_tmdl(table))
    write_text(definition / "tables" / f"{MEASURE_TABLE}.tmdl", measures_table_tmdl())


# --------------------------------------------------------------------------------------
# 5. Report helpers (PBIR JSON): fields, formatting values, visual containers
# --------------------------------------------------------------------------------------
def column(table: str, name: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}


def measure(name: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": MEASURE_TABLE}}, "Property": name}}


def projection(field: dict, display_name: str | None = None) -> dict:
    """One field placed in a visual (for example on the X-axis)."""
    ref = field.get("Column") or field.get("Measure")
    table, name = ref["Expression"]["SourceRef"]["Entity"], ref["Property"]
    result = {"field": field, "queryRef": f"{table}.{name}", "nativeQueryRef": name}
    if display_name:
        result["displayName"] = display_name
    return result


def literal(value: str) -> dict:
    """A fixed formatting value. Text is written 'like this', numbers like 12D."""
    return {"expr": {"Literal": {"Value": value}}}


def text_value(text: str) -> dict:
    return literal("'" + text.replace("'", "''") + "'")


def colour(hex_code: str) -> dict:
    return {"solid": {"color": text_value(hex_code)}}


def container(name: str, visual_type: str, box: tuple, order: int, **visual) -> dict:
    """A visual on the page. box = (x, y, width, height) in pixels on a 1280 x 720 page."""
    x, y, width, height = box
    data = {"visualType": visual_type, **visual}
    if visual_type not in ("textbox", "slicer"):
        data.setdefault("drillFilterOtherVisuals", True)
    return {
        "$schema": SCHEMAS["visual"],
        "name": name,
        "position": {
            "x": x,
            "y": y,
            "z": order * 1000,
            "width": width,
            "height": height,
            "tabOrder": order * 1000,
        },
        "visual": data,
    }


def titled(title: str) -> dict:
    """Container formatting: show a title (with the unit, as the guide asks), no subtitle.

    Without this, the built-in theme adds a subtitle made of raw names ("Avg Pool Price by
    year_month").
    """
    return {
        "title": [{"properties": {"show": literal("true"), "text": text_value(title)}}],
        "subTitle": [{"properties": {"show": literal("false")}}],
    }


def text_box(name: str, text: str, box: tuple, order: int, size: int, bold: bool = False) -> dict:
    style = {"fontSize": f"{size}pt"}
    if bold:
        style["fontWeight"] = "bold"
    paragraphs = [{"textRuns": [{"value": text, "textStyle": style}]}]
    return container(
        name,
        "textbox",
        box,
        order,
        objects={"general": [{"properties": {"paragraphs": paragraphs}}]},
    )


def card(name: str, measure_name: str, box: tuple, order: int) -> dict:
    return container(
        name,
        "card",
        box,
        order,
        query={"queryState": {"Values": {"projections": [projection(measure(measure_name))]}}},
        objects={"labels": [{"properties": {"displayUnits": literal("1D")}}]},  # no "K"/"M"
    )


def slicer(name: str, field: dict, box: tuple, order: int, title: str) -> dict:
    return container(
        name,
        "slicer",
        box,
        order,
        query={"queryState": {"Values": {"projections": [projection(field)]}}},
        objects={
            "data": [{"properties": {"mode": text_value("Basic")}}],
            "general": [{"properties": {"orientation": literal("1D")}}],  # horizontal tiles
        },
        visualContainerObjects=titled(title),
    )


def chart(
    name: str,
    visual_type: str,
    box: tuple,
    order: int,
    title: str,
    category: dict,
    values: list[dict],
    series: dict | None = None,
    objects: dict | None = None,
    sort: tuple | None = None,
) -> dict:
    """Bar, column or line chart. sort = (field, "Ascending" or "Descending")."""
    state = {
        "Category": {"projections": [projection(category)]},
        "Y": {"projections": [projection(v) for v in values]},
    }
    if series:
        state["Series"] = {"projections": [projection(series)]}
    query = {"queryState": state}
    if sort:
        query["sortDefinition"] = {
            "sort": [{"field": sort[0], "direction": sort[1]}],
            "isDefaultSort": False,
        }
    base_objects = {
        "labels": [{"properties": {"labelDisplayUnits": literal("1D")}}],
        "valueAxis": [{"properties": {"labelDisplayUnits": literal("1D")}}],
    }
    return container(
        name,
        visual_type,
        box,
        order,
        query=query,
        objects={**base_objects, **(objects or {})},
        visualContainerObjects=titled(title),
    )


def series_colour(field_ref: dict, value: str, hex_code: str) -> dict:
    """Colour one series of a chart (for example the 2023 line) with a fixed colour."""
    right = text_value(value)["expr"]  # {"Literal": {"Value": "'2023'"}}
    condition = {"Comparison": {"ComparisonKind": 0, "Left": field_ref, "Right": right}}
    return {
        "properties": {"fill": colour(hex_code)},
        "selector": {"data": [{"scopeId": condition}]},
    }


def measure_colour(measure_name: str, hex_code: str) -> dict:
    """Colour the series of one measure (charts with 2 measures on the Y-axis)."""
    return {
        "properties": {"fill": colour(hex_code)},
        "selector": {"metadata": f"{MEASURE_TABLE}.{measure_name}"},
    }


def page_filter(name: str, field: dict, value: str) -> dict:
    """Filters on this page: field = value (like the Filters pane in Power BI Desktop)."""
    ref = field["Column"]
    table = ref["Expression"]["SourceRef"]["Entity"]
    source_field = {
        "Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": ref["Property"]}
    }
    return {
        "filters": [
            {
                "name": name,
                "field": field,
                "type": "Categorical",
                "filter": {
                    "Version": 2,
                    "From": [{"Name": "t", "Entity": table, "Type": 0}],
                    "Where": [
                        {
                            "Condition": {
                                "In": {
                                    "Expressions": [source_field],
                                    "Values": [[text_value(value)["expr"]]],
                                }
                            }
                        }
                    ],
                },
                "howCreated": "User",
            }
        ]
    }


# --------------------------------------------------------------------------------------
# 6. The 3 report pages (layout of POWER_BI_GUIDE.md, section 6)
# --------------------------------------------------------------------------------------
TECHNOLOGY = column("dim_technology", "technology")
PROCUREMENT = column("dim_procurement", "procurement")
YEAR_LABEL = column("dim_date", "year_label")
YEAR_COLOURS = {  # same blue ramp as chart 06 (light = older)
    "2023": "#84b9f3",
    "2024": "#338ced",
    "2025": "#1b64be",
    "2026 (Jan-Nov)": "#0e3d7e",
}
BATTERY_COLOUR, SERIES_1, SERIES_2 = "#00b894", "#257de0", "#f47230"
CARD_ROW = [(20, 140, 300, 95), (330, 140, 300, 95), (640, 140, 300, 95), (950, 140, 310, 95)]


def page_ontario() -> tuple[dict, list[dict]]:
    page = {"name": "ontario_procurement", "displayName": "Ontario procurement results"}
    by_colour = {
        "dataPoint": [
            {
                "properties": {
                    "fill": {"solid": {"color": {"expr": measure("Technology Colour")}}}
                },
                "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]},
            }
        ],
        "labels": [{"properties": {"show": literal("true"), "labelDisplayUnits": literal("1D")}}],
    }
    table_fields = [
        (PROCUREMENT, "Procurement"),
        (column("fact_ieso_projects", "project_name"), "Project"),
        (TECHNOLOGY, "Technology"),
        (column("fact_ieso_projects", "contract_capacity_mw"), "MW"),
        (column("fact_ieso_projects", "price"), "Price"),  # unit: see the Price Unit card
        (column("fact_ieso_projects", "zone"), "Zone"),
        (column("fact_ieso_projects", "indigenous_participation"), "Indigenous %"),
    ]
    visuals = [
        text_box("title", "Ontario procurement results (IESO)", (20, 10, 900, 50), 1, 20, True),
        slicer("slicer_procurement", PROCUREMENT, (20, 62, 1240, 70), 2, "Procurement"),
        *[
            card(f"card_{i}", m, CARD_ROW[i], 3 + i)
            for i, m in enumerate(["Projects", "Contract MW", "Weighted Avg Price", "Price Unit"])
        ],
        chart(
            "bar_mw_by_technology",
            "clusteredBarChart",
            (20, 250, 470, 420),
            7,
            "Contract capacity by technology (MW)",
            TECHNOLOGY,
            [measure("Contract MW")],
            objects=by_colour,
            sort=(measure("Contract MW"), "Descending"),
        ),
        container(
            "table_projects",
            "tableEx",
            (505, 250, 755, 420),
            8,
            query={
                "queryState": {
                    "Values": {"projections": [projection(f, n) for f, n in table_fields]}
                }
            },
            visualContainerObjects=titled("Selected projects"),
        ),
        text_box(
            "source",
            "Source: IESO results tables (E-LT1 2023, LT1 and LT2 Window 1 2026). "
            "Weighted Avg Price is blank when $/MWh and $/MW-business day are mixed: "
            "select one procurement.",
            (20, 678, 1240, 36),
            9,
            9,
        ),
    ]
    return page, visuals


def page_storage() -> tuple[dict, list[dict]]:
    page = {
        "name": "battery_storage",
        "displayName": "Battery storage capacity prices",
        "filterConfig": page_filter("filter_battery_storage", TECHNOLOGY, "Battery Storage"),
    }
    battery = {
        "dataPoint": [{"properties": {"fill": colour(BATTERY_COLOUR)}}],
        "labels": [{"properties": {"show": literal("true"), "labelDisplayUnits": literal("1D")}}],
    }
    visuals = [
        text_box("title", "Battery storage capacity prices (IESO)", (20, 10, 900, 50), 1, 20, True),
        chart(
            "column_price",
            "clusteredColumnChart",
            (20, 75, 610, 540),
            2,
            "Weighted average price ($/MW-business day)",
            PROCUREMENT,
            [measure("Weighted Avg Price")],
            objects=battery,
        ),
        chart(
            "column_mw",
            "clusteredColumnChart",
            (650, 75, 610, 540),
            3,
            "Contract capacity (MW)",
            PROCUREMENT,
            [measure("Contract MW")],
            objects=battery,
        ),
        text_box(
            "note",
            "Page filter: technology = Battery Storage. Each RFP has its own contract and "
            "rules: compare with care. Capacity prices are weighted by contract MW, as IESO does.",
            (20, 630, 1240, 40),
            4,
            11,
        ),
        text_box(
            "source",
            "Source: IESO results tables (E-LT1 2023, LT1 and LT2c-1 2026).",
            (20, 678, 1240, 36),
            5,
            9,
        ),
    ]
    return page, visuals


def page_alberta() -> tuple[dict, list[dict]]:
    # The year slicer changes the 4 cards only; the charts always compare all years
    # (Power BI Desktop: Format -> Edit interactions -> "None" on each chart)
    charts = ["line_monthly", "column_extreme_hours", "line_hour_of_day"]
    page = {
        "name": "alberta_pool_price",
        "displayName": "Alberta pool price",
        "visualInteractions": [
            {"source": "slicer_year", "target": chart_name, "type": "NoFilter"}
            for chart_name in charts
        ],
    }
    hour = column("fact_aeso_hourly", "hour_beginning")
    # Straight segments between points: the theme's default "smooth" curve can overshoot
    straight = [{"properties": {"lineChartType": text_value("linear")}}]
    year_lines = {
        "dataPoint": [series_colour(YEAR_LABEL, y, c) for y, c in YEAR_COLOURS.items()],
        "categoryAxis": [{"properties": {"axisType": text_value("Categorical")}}],
        "lineStyles": straight,
    }
    visuals = [
        text_box("title", "Alberta pool price (AESO)", (20, 10, 900, 50), 1, 20, True),
        slicer("slicer_year", YEAR_LABEL, (20, 62, 1240, 70), 2, "Year"),
        *[
            card(f"card_{i}", m, CARD_ROW[i], 3 + i)
            for i, m in enumerate(
                ["Avg Pool Price", "Avg Price YoY %", "Hours At $0", "Hours Above $500"]
            )
        ],
        chart(
            "line_monthly",
            "lineChart",
            (20, 245, 615, 200),
            7,
            "Monthly average pool price ($/MWh)",
            column("dim_date", "month_start"),  # a date: continuous time axis, no scroll bar
            [measure("Avg Pool Price")],
            objects={
                "dataPoint": [{"properties": {"fill": colour(SERIES_1)}}],
                "lineStyles": straight,
            },
            sort=(column("dim_date", "month_start"), "Ascending"),
        ),
        chart(
            "column_extreme_hours",
            "clusteredColumnChart",
            (645, 245, 615, 200),
            8,
            "Hours at $0 and above $500 per year",
            YEAR_LABEL,
            [measure("Hours At $0"), measure("Hours Above $500")],
            objects={
                "dataPoint": [
                    measure_colour("Hours At $0", SERIES_1),
                    measure_colour("Hours Above $500", SERIES_2),
                ]
            },
            sort=(YEAR_LABEL, "Ascending"),
        ),
        chart(
            "line_hour_of_day",
            "lineChart",
            (20, 453, 1240, 220),
            9,
            "Average price by hour of day ($/MWh, hour beginning, Alberta time)",
            hour,
            [measure("Avg Pool Price")],
            series=YEAR_LABEL,
            objects=year_lines,
            sort=(hour, "Ascending"),
        ),
        text_box(
            "source",
            "Source: AESO Historical Pool Price report, January 2023 to November 2026. The year "
            "tiles change the cards only. 2026 covers January to November; its YoY % compares "
            "with January to November 2025.",
            (20, 678, 1240, 36),
            10,
            9,
        ),
    ]
    return page, visuals


PAGES = [page_ontario, page_storage, page_alberta]


# --------------------------------------------------------------------------------------
# 7. Report files: definition.pbir, report.json (themes), pages, visuals
# --------------------------------------------------------------------------------------
def write_report(report_dir: Path, active_page: int) -> None:
    for generated in ("definition", "StaticResources"):
        if (report_dir / generated).exists():
            shutil.rmtree(report_dir / generated)  # .pbi/ (local settings) is kept
    definition = report_dir / "definition"
    write_json(
        report_dir / "definition.pbir",
        {
            "$schema": SCHEMAS["pbir"],
            "version": "4.0",
            "datasetReference": {"byPath": {"path": f"../{PROJECT_NAME}.SemanticModel"}},
        },
    )
    write_json(definition / "version.json", {"$schema": SCHEMAS["version"], "version": "2.0.0"})

    # Themes: Power BI's built-in base theme, then our colours on top (powerbi/theme.json)
    theme_version = {"visual": "2.13.0", "page": "2.1.0", "report": "3.3.0"}
    shared = report_dir / "StaticResources" / "SharedResources" / "BaseThemes"
    shared.mkdir(parents=True)
    shutil.copyfile(ASSETS_DIR / f"{BASE_THEME}.json", shared / f"{BASE_THEME}.json")
    registered = report_dir / "StaticResources" / "RegisteredResources"
    registered.mkdir(parents=True)
    shutil.copyfile(THEME_PATH, registered / CUSTOM_THEME_FILE)
    write_json(
        definition / "report.json",
        {
            "$schema": SCHEMAS["report"],
            "themeCollection": {
                "baseTheme": {
                    "name": BASE_THEME,
                    "reportVersionAtImport": theme_version,
                    "type": "SharedResources",
                },
                "customTheme": {
                    "name": CUSTOM_THEME_FILE,
                    "reportVersionAtImport": theme_version,
                    "type": "RegisteredResources",
                },
            },
            "resourcePackages": [
                {
                    "name": "SharedResources",
                    "type": "SharedResources",
                    "items": [
                        {
                            "name": BASE_THEME,
                            "path": f"BaseThemes/{BASE_THEME}.json",
                            "type": "BaseTheme",
                        }
                    ],
                },
                {
                    "name": "RegisteredResources",
                    "type": "RegisteredResources",
                    "items": [
                        {
                            "name": CUSTOM_THEME_FILE,
                            "path": CUSTOM_THEME_FILE,
                            "type": "CustomTheme",
                        }
                    ],
                },
            ],
            "settings": {"useStylableVisualContainerHeader": True},
        },
    )

    page_names = []
    for build_page in PAGES:
        page, visuals = build_page()
        page_names.append(page["name"])
        page_dir = definition / "pages" / page["name"]
        write_json(
            page_dir / "page.json",
            {
                "$schema": SCHEMAS["page"],
                **page,
                "displayOption": "FitToPage",
                "height": 720,
                "width": 1280,
            },
        )
        for visual in visuals:
            write_json(page_dir / "visuals" / visual["name"] / "visual.json", visual)
    write_json(
        definition / "pages" / "pages.json",
        {
            "$schema": SCHEMAS["pages"],
            "pageOrder": page_names,
            "activePageName": page_names[active_page],
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Write the Power BI project (PBIP).")
    parser.add_argument("--output-dir", type=Path, default=POWERBI_DIR, help="default: powerbi/")
    parser.add_argument(
        "--data-location",
        default=GITHUB_DATA_URL,
        help="web address or local folder (ending with \\) of the CSV files",
    )
    parser.add_argument("--active-page", type=int, default=0, help="page shown on opening (0-2)")
    args = parser.parse_args()

    for table in TABLE_ORDER:  # every CSV column must have a known type
        unknown = set(COLUMN_KINDS[table]) - set(csv_columns(table))
        if unknown:
            raise ValueError(f"{table}: COLUMN_KINDS lists columns not in the CSV: {unknown}")

    out = args.output_dir
    write_json(
        out / f"{PROJECT_NAME}.pbip",
        {
            "$schema": SCHEMAS["pbip"],
            "version": "1.0",
            "artifacts": [{"report": {"path": f"{PROJECT_NAME}.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    write_semantic_model(out / f"{PROJECT_NAME}.SemanticModel", args.data_location)
    write_report(out / f"{PROJECT_NAME}.Report", args.active_page)

    n_visuals = sum(len(build()[1]) for build in PAGES)
    print(f"Saved {out / (PROJECT_NAME + '.pbip')}")
    print(f"  model: {len(TABLE_ORDER)} tables + {MEASURE_TABLE} ({len(MEASURES)} measures),")
    print(f"         {len(RELATIONSHIPS)} relationships, data from {args.data_location}")
    print(f"  report: {len(PAGES)} pages, {n_visuals} visuals")


if __name__ == "__main__":
    main()
