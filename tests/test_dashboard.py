"""Tests for the web dashboard (scripts/09_build_dashboard.py -> docs/index.html).

Run:  pytest tests/test_dashboard.py

The page carries its own data as JSON, so these tests read that JSON back and check it
against the processed tables, check the "Data as of" date and the findings, and make
sure the page loads nothing from outside apart from the pinned plotly.js library.
"""

import html
import importlib.util
import json
import re
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PAGE_PATH = PROJECT_ROOT / "docs" / "index.html"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
PLOTLY_URL = "https://cdn.plot.ly/plotly-4.1.1.min.js"


def load_build_script():
    """Import scripts/09_build_dashboard.py (a file name that starts with a digit)."""
    path = PROJECT_ROOT / "scripts" / "09_build_dashboard.py"
    spec = importlib.util.spec_from_file_location("build_dashboard", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def page() -> str:
    return PAGE_PATH.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def data(page) -> dict:
    block = re.search(r'<script id="dashboard-data" type="application/json">(.*?)</script>', page)
    return json.loads(block.group(1))


def visible_text(page: str) -> str:
    """The text a visitor reads: tags removed, entities decoded."""
    body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", page, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", body))


# --- The page is up to date and self-contained ------------------------------------------
def test_committed_page_matches_a_rebuild(tmp_path):
    output = tmp_path / "index.html"
    load_build_script().main(output)
    assert output.read_bytes() == PAGE_PATH.read_bytes(), "run scripts/09_build_dashboard.py"
    assert (PAGE_PATH.parent / ".nojekyll").exists()


def test_only_outside_resource_is_pinned_plotly(page):
    sources = re.findall(r'<(?:script|link|img|iframe)[^>]+(?:src|href)="([^"]+)"', page)
    assert sources == [PLOTLY_URL]
    assert 'integrity="sha256-' in page  # the browser refuses a changed file
    # Links are fine (they leave the page), but only to the repository
    for link in re.findall(r'<a href="([^"]+)"', page):
        assert link.startswith("https://github.com/surajsonule/canada-renewables-tracker"), link


def test_page_is_canadian_english(page):
    assert '<html lang="en-CA">' in page
    text = visible_text(page)
    for us, ca in [("color", "colour"), ("center", "centre"), ("labeled", "labelled")]:
        assert not re.search(rf"\b{us}\b", text, re.I), f"use '{ca}'"


# --- The embedded data equals the processed tables --------------------------------------
def test_projects_match_processed_tables(data):
    projects = pd.concat(
        [
            pd.read_csv(PROCESSED_DIR / "ieso_lt1_elt1_projects.csv"),
            pd.read_csv(PROCESSED_DIR / "ieso_lt2_projects.csv"),
        ]
    )
    assert len(data["projects"]) == len(projects) == 47
    embedded = pd.DataFrame(data["projects"])
    for name, group in projects.groupby("procurement"):
        rows = embedded[embedded["procurement"] == name]
        assert rows["mw"].sum() == pytest.approx(group["contract_capacity_mw"].sum()), name
        assert sorted(rows["project"]) == sorted(group["project_name"]), name
    assert set(embedded["technology"]) == set(data["technologies"])


def test_weighted_prices_match_ieso_published(data):
    """IESO's own averages: LT2e-1 $88.84/MWh, LT2c-1 $563.48/MW-business day."""
    embedded = pd.DataFrame(data["projects"]).dropna(subset=["price"])

    def weighted(name):
        rows = embedded[embedded["procurement"] == name]
        return (rows["price"] * rows["weight"]).sum() / rows["weight"].sum()

    assert round(weighted("LT2e-1"), 2) == 88.84
    assert round(weighted("LT2c-1"), 2) == 563.48
    storage = {row["procurement"]: row["price"] for row in data["storage"]}
    assert storage == {"E-LT1": 881.09, "LT1": 672.32, "LT2c-1": 563.48}


def test_alberta_tables_match_processed_tables(data):
    monthly = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_monthly.csv")
    annual = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv")
    assert [r["price"] for r in data["monthly"]] == list(monthly["avg_price_cad_mwh"].round(2))
    assert [r["at_0"] for r in data["extremes"]] == list(annual["hours_at_or_below_0"])
    assert [r["above_500"] for r in data["extremes"]] == list(annual["hours_above_500"])
    # 24 hours for each year; the hour-of-day averages weight each hour equally, like pandas
    hourly = pd.read_csv(
        PROCESSED_DIR / "aeso_pool_price_hourly.csv", dtype={"hour_ending_label": str}
    )
    hourly["hour"] = hourly["datetime"].str[11:13].astype(int)
    evening_2023 = hourly[hourly["date"].str.startswith("2023") & (hourly["hour"] == 18)]
    row = next(r for r in data["hour_of_day"] if r["year"] == 2023 and r["hour"] == 18)
    assert row["price"] == round(evening_2023["pool_price_cad_mwh"].mean(), 2)
    assert len(data["hour_of_day"]) == 24 * len(annual)


def test_filter_options_exist_in_the_data(page, data):
    projects = pd.DataFrame(data["projects"])
    options = re.findall(r'<option value="([^"]+)"', page)
    assert options == ["All", *data["procurements"]]
    assert set(data["procurements"]) == set(projects["procurement"])
    boxes = re.findall(r'name="technology" value="([^"]+)"', page)
    assert boxes == data["technologies"]
    years = [int(y) for y in re.findall(r'name="year" value="(\d+)"', page)]
    assert years == data["years"] == sorted({r["year"] for r in data["monthly"]})
    # Every technology and year has a colour, so a filter never repaints a series
    assert set(boxes) <= set(data["colours"]["technology"])
    assert {str(y) for y in years} <= set(data["colours"]["year"])


# --- Text calculated from the data --------------------------------------------------------
def test_data_as_of_date(page):
    annual = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv")
    assert annual["last_hour"].iloc[-1].startswith("2026-11-30")
    assert "Data as of November 30, 2026 for Alberta prices" in page
    assert "July 2, 2026 for the latest IESO results" in page


def test_findings_quote_verified_figures(page):
    text = " ".join(visible_text(page).split())
    for figure in [
        "1,955 MW",  # LT2 Window 1 (LT2e-1 + LT2c-1)
        "$88.84/MWh",  # IESO's published LT2e-1 average
        "$133.63 → $33.84",  # AESO's published 2023 average; 2026 Jan–Nov
        "from 47 in 2023 to 927 in 2026 (Jan–Nov)",  # sql/results/q3
        "from 606 to 85",
        "2.0 times the average hour in 2026 (Jan–Nov), up from 1.7 in 2023",  # q4
    ]:
        assert figure in text, figure
