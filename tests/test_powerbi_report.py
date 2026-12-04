"""Data-quality tests for the Power BI project (PBIP) written by scripts/07_build_powerbi_report.py.

Checks that:
- the committed project is exactly what the script builds (nothing edited by hand),
- every file is valid JSON/TMDL, with the file-format versions the script declares,
- the data model matches the CSV files (every column, with the right type),
- the DAX measures are identical to POWER_BI_GUIDE.md,
- every field a visual uses exists in the model,
- the data source is the public GitHub address (no local path is published).

The last test asks Power BI's own model library to read the TMDL files; it only runs on a
computer with Power BI Desktop installed.

Run:  pytest tests/test_powerbi_report.py
"""

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
POWERBI_DIR = PROJECT_ROOT / "powerbi"
SCRIPT = PROJECT_ROOT / "scripts" / "07_build_powerbi_report.py"
GUIDE = POWERBI_DIR / "POWER_BI_GUIDE.md"
TABULAR_DLL = Path(r"C:\Program Files\Microsoft Power BI Desktop\bin\Microsoft.PowerBI.Tabular.dll")


def load_script():
    """Import 07_build_powerbi_report.py (its name starts with a digit, so no plain import)."""
    spec = importlib.util.spec_from_file_location("build_powerbi_report", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BUILD = load_script()
MODEL_DIR = POWERBI_DIR / f"{BUILD.PROJECT_NAME}.SemanticModel" / "definition"
REPORT_DIR = POWERBI_DIR / f"{BUILD.PROJECT_NAME}.Report"
GENERATED = [
    POWERBI_DIR / f"{BUILD.PROJECT_NAME}.pbip",
    POWERBI_DIR / f"{BUILD.PROJECT_NAME}.SemanticModel",
    REPORT_DIR,
]


def generated_files(root: Path) -> dict[str, bytes]:
    """All files of the project (relative path -> content), without Power BI's local .pbi/ files."""
    files = {}
    for item in GENERATED:
        item = root / item.relative_to(POWERBI_DIR)
        paths = [item] if item.is_file() else item.rglob("*")
        for path in paths:
            if path.is_file() and ".pbi" not in path.parts:
                files[path.relative_to(root).as_posix()] = path.read_bytes()
    return files


def visual_files() -> list[Path]:
    return sorted((REPORT_DIR / "definition" / "pages").glob("*/visuals/*/visual.json"))


def model_columns() -> dict[str, set[str]]:
    """Table -> column names, read from the CSV files the model loads."""
    columns = {}
    for table in BUILD.TABLE_ORDER:
        csv = POWERBI_DIR / "tables" / f"{table}.csv"
        columns[table] = set(pd.read_csv(csv, nrows=0, encoding="utf-8-sig").columns)
    return columns


def field_refs(node) -> list[tuple[str, str, str]]:
    """Every (kind, table, name) a visual refers to: kind is Column or Measure."""
    found = []
    if isinstance(node, dict):
        for kind in ("Column", "Measure"):
            ref = node.get(kind)
            if isinstance(ref, dict) and "Entity" in ref.get("Expression", {}).get("SourceRef", {}):
                found.append((kind, ref["Expression"]["SourceRef"]["Entity"], ref["Property"]))
        for value in node.values():
            found += field_refs(value)
    elif isinstance(node, list):
        for value in node:
            found += field_refs(value)
    return found


def normalize_dax(text: str) -> str:
    return " ".join(text.split())


def guide_measures() -> dict[str, str]:
    """Measure name -> DAX, from the ```dax blocks of POWER_BI_GUIDE.md."""
    measures = {}
    for block in re.findall(r"```dax\n(.*?)```", GUIDE.read_text(encoding="utf-8"), re.S):
        name, expression = block.split("=", 1)
        measures[name.strip()] = normalize_dax(expression)
    return measures


# --- the committed project = what the script builds ------------------------------------
def test_committed_project_matches_the_script(tmp_path):
    """Rebuild into a temporary folder: every file must be byte-identical to the committed one."""
    subprocess.run(
        [sys.executable, str(SCRIPT), "--output-dir", str(tmp_path)],
        check=True,
        capture_output=True,
        cwd=PROJECT_ROOT,
    )
    rebuilt, committed = generated_files(tmp_path), generated_files(POWERBI_DIR)
    assert sorted(rebuilt) == sorted(committed), "files added or missing: rerun script 07"
    changed = [name for name in rebuilt if rebuilt[name] != committed[name]]
    assert not changed, f"rerun scripts/07_build_powerbi_report.py; changed: {changed}"


# --- file formats --------------------------------------------------------------------
def test_every_json_file_parses_and_declares_a_known_schema():
    known = set(BUILD.SCHEMAS.values())
    json_files = [POWERBI_DIR / f"{BUILD.PROJECT_NAME}.pbip", *REPORT_DIR.rglob("*.pbir")]
    json_files += [*REPORT_DIR.joinpath("definition").rglob("*.json")]
    json_files += [MODEL_DIR.parent / "definition.pbism"]
    for path in json_files:
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["$schema"] in known, f"{path.name}: unexpected schema {data['$schema']}"


def test_project_paths_point_to_existing_folders():
    pbip = json.loads((POWERBI_DIR / f"{BUILD.PROJECT_NAME}.pbip").read_text(encoding="utf-8"))
    assert (POWERBI_DIR / pbip["artifacts"][0]["report"]["path"]).is_dir()
    pbir = json.loads((REPORT_DIR / "definition.pbir").read_text(encoding="utf-8"))
    assert (REPORT_DIR / pbir["datasetReference"]["byPath"]["path"]).resolve().is_dir()


def test_theme_files_are_where_report_json_says():
    report = json.loads((REPORT_DIR / "definition" / "report.json").read_text(encoding="utf-8"))
    for package in report["resourcePackages"]:
        for item in package["items"]:
            folder = "SharedResources" if package["type"] == "SharedResources" else package["name"]
            assert (REPORT_DIR / "StaticResources" / folder / item["path"]).is_file()


# --- data model ----------------------------------------------------------------------
def test_every_csv_column_is_in_the_model_with_a_type():
    for table, columns in model_columns().items():
        tmdl = (MODEL_DIR / "tables" / f"{table}.tmdl").read_text(encoding="utf-8")
        in_model = set(re.findall(r"^\tcolumn '?([^'\n]+?)'?$", tmdl, re.M))
        assert in_model == columns, f"{table}: model and CSV columns differ"
        assert tmdl.count("\t\tdataType: ") == len(columns)


def test_hour_ending_label_stays_text():
    """'HE02*' must never be read as a number (see POWER_BI_GUIDE.md)."""
    tmdl = (MODEL_DIR / "tables" / "fact_aeso_hourly.tmdl").read_text(encoding="utf-8")
    block = tmdl.split("\tcolumn hour_ending_label\n")[1].split("\tcolumn ")[0]
    assert "dataType: string" in block
    assert '{"hour_ending_label", type text}' in tmdl


def test_exactly_the_three_star_schema_relationships():
    text = (MODEL_DIR / "relationships.tmdl").read_text(encoding="utf-8")
    pairs = re.findall(r"fromColumn: (\S+)\n\ttoColumn: (\S+)", text)
    assert sorted(pairs) == sorted(
        [
            ("fact_aeso_hourly.date", "dim_date.date"),
            ("fact_ieso_projects.procurement", "dim_procurement.procurement"),
            ("fact_ieso_projects.technology", "dim_technology.technology"),
        ]
    )


def test_date_table_is_marked():
    tmdl = (MODEL_DIR / "tables" / "dim_date.tmdl").read_text(encoding="utf-8")
    assert "\tdataCategory: Time" in tmdl
    assert "\t\tisKey" in tmdl.split("\tcolumn date\n")[1].split("\tcolumn ")[0]


def test_measures_are_identical_to_the_guide():
    in_script = {name: normalize_dax(dax) for name, dax, _fmt, _folder in BUILD.MEASURES}
    assert in_script == guide_measures()


def test_data_source_is_github_not_a_local_path():
    text = (MODEL_DIR / "expressions.tmdl").read_text(encoding="utf-8")
    assert f'expression DataLocation = "{BUILD.GITHUB_DATA_URL}"' in text
    every_file = b"".join(generated_files(POWERBI_DIR).values()).decode("utf-8", "replace")
    assert not re.search(r"[A-Za-z]:\\\\?Users", every_file), "a local path would be published"


# --- report ----------------------------------------------------------------------------
def test_three_pages_in_order():
    pages = json.loads((REPORT_DIR / "definition" / "pages" / "pages.json").read_text("utf-8"))
    assert pages["pageOrder"] == ["ontario_procurement", "battery_storage", "alberta_pool_price"]
    assert pages["activePageName"] == "ontario_procurement"


def test_visual_names_match_their_folders():
    for path in visual_files():
        assert json.loads(path.read_text(encoding="utf-8"))["name"] == path.parent.name


def test_every_field_used_by_a_visual_exists_in_the_model():
    columns = model_columns()
    measures = {name for name, *_ in BUILD.MEASURES}
    files = visual_files() + sorted((REPORT_DIR / "definition" / "pages").glob("*/page.json"))
    used = 0
    for path in files:
        for kind, table, name in field_refs(json.loads(path.read_text(encoding="utf-8"))):
            used += 1
            if kind == "Measure":
                assert table == BUILD.MEASURE_TABLE and name in measures, f"{path}: {name}"
            else:
                assert name in columns.get(table, set()), f"{path}: {table}[{name}]"
    assert used > 30


def test_storage_page_is_filtered_to_battery_storage():
    page = json.loads(
        (REPORT_DIR / "definition" / "pages" / "battery_storage" / "page.json").read_text("utf-8")
    )
    text = json.dumps(page["filterConfig"])
    assert "'Battery Storage'" in text and '"Property": "technology"' in text


def test_screenshots_exist_and_are_png():
    for n in (1, 2, 3):
        data = (POWERBI_DIR / "screenshots" / f"page{n}.png").read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 20_000


# --- Power BI's own check (only where Power BI Desktop is installed) -----------------------
@pytest.mark.skipif(not TABULAR_DLL.exists(), reason="Power BI Desktop is not installed")
def test_power_bi_model_library_reads_the_tmdl():
    command = (
        f"Add-Type -Path '{TABULAR_DLL}'; "
        "$db = [Microsoft.AnalysisServices.Tabular.TmdlSerializer]::"
        f"DeserializeDatabaseFromFolder('{MODEL_DIR}'); "
        "'{0} tables, {1} relationships, {2} measures' -f $db.Model.Tables.Count, "
        "$db.Model.Relationships.Count, "
        "($db.Model.Tables | ForEach-Object { $_.Measures.Count } | Measure-Object -Sum).Sum"
    )
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", command], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"6 tables, 3 relationships, {len(BUILD.MEASURES)} measures"
