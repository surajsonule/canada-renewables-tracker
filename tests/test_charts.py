"""Tests for the charts made by scripts/05_build_charts.py.

Run:  pytest            (after python scripts/05_build_charts.py)

Checks that every chart exists as a valid PNG and HTML file, and that the
key numbers shown in the titles match the processed data.
"""

from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
PNG_DIR = PROJECT_ROOT / "outputs" / "charts" / "png"
HTML_DIR = PROJECT_ROOT / "outputs" / "charts" / "html"

CHARTS = [
    "01_lt2_mw_by_technology",
    "02_lt2e1_project_prices",
    "03_storage_capacity_prices",
    "04_aeso_monthly_price",
    "05_aeso_price_extremes",
    "06_aeso_hour_of_day",
]
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"  # the first 8 bytes of every PNG file


def read_html(name: str) -> str:
    return (HTML_DIR / f"{name}.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", CHARTS)
def test_png_exists_and_is_valid(name):
    path = PNG_DIR / f"{name}.png"
    assert path.exists(), "Run python scripts/05_build_charts.py first"
    data = path.read_bytes()
    assert data.startswith(PNG_SIGNATURE)
    assert len(data) > 20_000  # an empty or failed figure is much smaller


@pytest.mark.parametrize("name", CHARTS)
def test_html_exists_and_is_interactive(name):
    path = HTML_DIR / f"{name}.html"
    assert path.exists(), "Run python scripts/05_build_charts.py first"
    html = read_html(name)
    assert "plotly" in html.lower()
    assert "Source:" in html  # every chart cites its source


def test_no_extra_chart_files():
    """Old charts with other names would be confusing in outputs/."""
    assert sorted(p.stem for p in PNG_DIR.glob("*.png")) == CHARTS
    assert sorted(p.stem for p in HTML_DIR.glob("*.html")) == CHARTS


# ---------------------------------------------------------------------------
# Numbers in the chart titles come from the data
# ---------------------------------------------------------------------------
def test_lt2e1_price_chart_shows_weighted_average():
    lt2 = pd.read_csv(PROCESSED_DIR / "ieso_lt2_projects.csv")
    priced = lt2[(lt2["procurement"] == "LT2e-1")].dropna(subset=["price"])
    weights = priced["expected_annual_production_mwh"]
    average = (priced["price"] * weights).sum() / weights.sum()
    html = read_html("02_lt2e1_project_prices")
    assert f"${average:,.2f}" in html
    assert f"${priced['price'].min():,.2f}" in html


def test_aeso_monthly_chart_shows_annual_averages():
    annual = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv")
    html = read_html("04_aeso_monthly_price")
    for average in annual["avg_price_cad_mwh"]:
        assert f"${average:,.2f}" in html


def test_aeso_extremes_chart_shows_first_and_last_year():
    annual = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv")
    html = read_html("05_aeso_price_extremes")
    first, last = annual.iloc[0], annual.iloc[-1]
    expected = (
        f"Hours at $0 rose from {first.hours_at_or_below_0:,} ({first.year}) "
        f"to {last.hours_at_or_below_0:,} ({last.year})"
    )
    assert expected in html
