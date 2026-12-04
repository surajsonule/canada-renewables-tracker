"""Tests for the Excel workbook outputs/excel/Canada_Renewables_Tracker.xlsx.

Run:  pytest            (after python scripts/04_build_excel.py)

The Summary and IESO_by_Technology sheets contain FORMULAS. openpyxl saves
formulas without calculated values (Excel calculates them when the file is
opened), so these tests use pycel, a Python package that evaluates Excel
formulas, and compare the results with totals computed by pandas from the
processed CSV files. If the formulas point at the wrong column or rows, the
numbers will not match and the test fails.
"""

import ast
from pathlib import Path

# pycel 1.0b30 still uses ast.Str, which was removed in Python 3.14.
# This small stand-in makes it work on newer Python versions.
if not hasattr(ast, "Str"):

    class _Str(ast.Constant):
        def __init__(self, s=None, **kwargs):
            super().__init__(value=s, **kwargs)

    ast.Str = _Str

import pandas as pd  # noqa: E402
import pytest  # noqa: E402
from openpyxl import load_workbook  # noqa: E402
from pycel import ExcelCompiler  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
WORKBOOK_PATH = PROJECT_ROOT / "outputs" / "excel" / "Canada_Renewables_Tracker.xlsx"

REQUIRED_SHEETS = ["Summary", "IESO_LT2_Projects", "IESO_by_Technology", "AESO_Monthly"]
EXCEL_ERRORS = ("#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#N/A", "#NUM!", "#NULL!")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def workbook():
    assert WORKBOOK_PATH.exists(), "Run python scripts/04_build_excel.py first"
    return load_workbook(WORKBOOK_PATH)


@pytest.fixture(scope="module")
def excel():
    """Formula calculator for the workbook."""
    return ExcelCompiler(filename=str(WORKBOOK_PATH))


@pytest.fixture(scope="module")
def kpi(workbook, excel):
    """kpi("kpi_LT2e_all_mw") -> the calculated value of that named cell."""

    def value_of(name: str):
        destination = next(iter(workbook.defined_names[name].destinations))
        sheet, cell = destination
        return excel.evaluate(f"{sheet}!{cell.replace('$', '')}")

    return value_of


@pytest.fixture(scope="module")
def lt2() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "ieso_lt2_projects.csv")


@pytest.fixture(scope="module")
def earlier() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "ieso_lt1_elt1_projects.csv")


@pytest.fixture(scope="module")
def monthly() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "aeso_pool_price_monthly.csv")


@pytest.fixture(scope="module")
def annual() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv")


def weighted_average(df: pd.DataFrame, weight: str) -> float:
    """Price weighted by a column (MWh or MW), using only rows with a price."""
    priced = df.dropna(subset=["price"])
    return (priced["price"] * priced[weight]).sum() / priced[weight].sum()


# ---------------------------------------------------------------------------
# 1. Structure
# ---------------------------------------------------------------------------
def test_workbook_exists():
    assert WORKBOOK_PATH.exists()


def test_required_sheets_present(workbook):
    for sheet in REQUIRED_SHEETS:
        assert sheet in workbook.sheetnames, sheet
    assert workbook.sheetnames[:4] == REQUIRED_SHEETS  # in the order of the spec


@pytest.mark.parametrize(
    ("sheet", "csv_name"),
    [
        ("IESO_LT2_Projects", "ieso_lt2_projects.csv"),
        ("AESO_Monthly", "aeso_pool_price_monthly.csv"),
        ("IESO_LT1_ELT1_Projects", "ieso_lt1_elt1_projects.csv"),
    ],
)
def test_data_sheets_have_every_row(workbook, sheet, csv_name):
    df = pd.read_csv(PROCESSED_DIR / csv_name)
    ws = workbook[sheet]
    assert ws.max_row - 1 == len(df)  # minus the header row
    assert ws.freeze_panes == "A2"
    assert ws.auto_filter.ref is not None


def test_data_sheet_values_match_csv(workbook, lt2):
    """Spot check: MW and price columns are copied exactly."""
    ws = workbook["IESO_LT2_Projects"]
    headers = [cell.value for cell in ws[1]]
    mw_col = headers.index("Contract capacity (MW)") + 1
    price_col = headers.index("Price") + 1
    sheet_mw = [ws.cell(row=r, column=mw_col).value for r in range(2, ws.max_row + 1)]
    sheet_price = [ws.cell(row=r, column=price_col).value for r in range(2, ws.max_row + 1)]
    assert sheet_mw == pytest.approx(lt2["contract_capacity_mw"].tolist())
    expected_price = [None if pd.isna(p) else p for p in lt2["price"]]
    assert sheet_price == expected_price


# ---------------------------------------------------------------------------
# 2. Summary totals equal the processed CSV totals
# ---------------------------------------------------------------------------
def test_lt2_energy_all_selected(kpi, lt2):
    energy = lt2[lt2["procurement"] == "LT2e-1"]
    assert kpi("kpi_LT2e_all_projects") == len(energy)
    assert kpi("kpi_LT2e_all_mw") == pytest.approx(energy["contract_capacity_mw"].sum())
    assert kpi("kpi_LT2e_all_mwh") == pytest.approx(energy["expected_annual_production_mwh"].sum())


def test_lt2_energy_final_table(kpi, lt2):
    final = lt2[(lt2["procurement"] == "LT2e-1") & (lt2["listing_status"] == "In final table")]
    assert kpi("kpi_LT2e_final_projects") == len(final)
    assert kpi("kpi_LT2e_final_mw") == pytest.approx(final["contract_capacity_mw"].sum())
    assert kpi("kpi_LT2e_final_mwh") == pytest.approx(final["expected_annual_production_mwh"].sum())
    expected = weighted_average(final, "expected_annual_production_mwh")
    assert kpi("kpi_LT2e_final_price") == pytest.approx(expected)


def test_lt2_capacity(kpi, lt2):
    capacity = lt2[lt2["procurement"] == "LT2c-1"]
    assert kpi("kpi_LT2c_projects") == len(capacity)
    assert kpi("kpi_LT2c_mw") == pytest.approx(capacity["contract_capacity_mw"].sum())
    expected = weighted_average(capacity, "contract_capacity_mw")
    assert kpi("kpi_LT2c_price") == pytest.approx(expected)


def test_lt2_grand_total(kpi, lt2):
    assert kpi("kpi_LT2_total_projects") == len(lt2)
    assert kpi("kpi_LT2_total_mw") == pytest.approx(lt2["contract_capacity_mw"].sum())


@pytest.mark.parametrize("technology", ["Solar", "Wind", "Battery Storage"])
def test_lt2_by_technology(kpi, lt2, technology):
    rows = lt2[lt2["technology"] == technology]
    key = technology.replace(" ", "_")
    assert kpi(f"kpi_tech_{key}_projects") == len(rows)
    assert kpi(f"kpi_tech_{key}_mw") == pytest.approx(rows["contract_capacity_mw"].sum())


def test_technology_rows_cover_all_lt2_projects(lt2):
    """The Summary lists Solar, Wind and Battery Storage: nothing else may exist."""
    assert set(lt2["technology"]) == {"Solar", "Wind", "Battery Storage"}


@pytest.mark.parametrize(
    ("name", "source", "procurement"),
    [
        ("kpi_storage_ELT1", "earlier", "E-LT1"),
        ("kpi_storage_LT1", "earlier", "LT1"),
        ("kpi_storage_LT2c", "lt2", "LT2c-1"),
    ],
)
def test_storage_prices(kpi, lt2, earlier, name, source, procurement):
    df = {"lt2": lt2, "earlier": earlier}[source]
    rows = df[(df["procurement"] == procurement) & (df["technology"] == "Battery Storage")]
    assert kpi(f"{name}_mw") == pytest.approx(rows["contract_capacity_mw"].sum())
    assert kpi(f"{name}_price") == pytest.approx(weighted_average(rows, "contract_capacity_mw"))


def test_aeso_annual_averages(kpi, annual):
    """Annual average rebuilt in Excel from monthly rows = the annual CSV (to the cent)."""
    for record in annual.itertuples():
        year = int(record.year)
        assert kpi(f"kpi_AESO_{year}_avg") == pytest.approx(record.avg_price_cad_mwh, abs=0.005)
        assert kpi(f"kpi_AESO_{year}_hours") == record.hours_in_period
        assert kpi(f"kpi_AESO_{year}_hours_above_500") == record.hours_above_500
        assert kpi(f"kpi_AESO_{year}_hours_at_0") == record.hours_at_or_below_0


# ---------------------------------------------------------------------------
# 3. No formula errors anywhere
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("sheet", ["Summary", "IESO_by_Technology"])
def test_no_formula_errors(workbook, excel, sheet):
    ws = workbook[sheet]
    formula_cells = [
        cell.coordinate
        for row in ws.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and cell.value.startswith("=")
    ]
    assert formula_cells, f"{sheet} has no formulas"
    for coordinate in formula_cells:
        value = excel.evaluate(f"{sheet}!{coordinate}")
        assert str(value) not in EXCEL_ERRORS, f"{sheet}!{coordinate} = {value}"


def test_by_technology_matches_published_ieso_averages(workbook, excel):
    """The 'All technologies' rows reproduce the averages tested in Phase 2."""
    ws = workbook["IESO_by_Technology"]
    found = {}
    for row in range(5, ws.max_row + 1):
        if ws.cell(row=row, column=3).value == "All technologies":
            procurement = ws.cell(row=row, column=1).value
            found[procurement] = excel.evaluate(f"IESO_by_Technology!I{row}")
    # IESO published weighted averages (see tests/test_ieso.py and data/SOURCES.md)
    assert found["LT2e-1"] == pytest.approx(88.84, abs=0.005)
    assert found["LT2c-1"] == pytest.approx(563.48, abs=0.005)
    assert set(found) == {"LT2e-1", "LT2c-1", "E-LT1", "LT1"}
