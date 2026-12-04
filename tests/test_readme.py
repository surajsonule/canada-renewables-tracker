"""Tests for README.md and README_FR.md.

Run:  pytest

The READMEs are written by hand, so these tests make sure (1) the headline
numbers still match the processed data, in both languages, and (2) every
local link and image path points to a file that exists.
"""

import re
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
READMES = ["README.md", "README_FR.md"]


def read(name: str) -> str:
    return (PROJECT_ROOT / name).read_text(encoding="utf-8")


def english_money(value: float) -> str:
    return f"${value:,.2f}"  # $1,093.22


NBSP = " "  # non-breaking space: Canadian French typography (OQLF)


def french_money(value: float) -> str:
    # 1 093,22 $ with non-breaking spaces, so the number never splits across two lines
    return f"{value:,.2f}".replace(",", NBSP).replace(".", ",") + NBSP + "$"


def weighted(rows: pd.DataFrame, weight: str) -> float:
    rows = rows.dropna(subset=["price"])
    return (rows["price"] * rows[weight]).sum() / rows[weight].sum()


@pytest.fixture(scope="module")
def headline_prices() -> list[float]:
    """Key prices quoted in both READMEs, recomputed from the processed data."""
    lt2 = pd.read_csv(PROCESSED_DIR / "ieso_lt2_projects.csv")
    earlier = pd.read_csv(PROCESSED_DIR / "ieso_lt1_elt1_projects.csv")
    annual = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv")
    final = lt2[(lt2["procurement"] == "LT2e-1") & (lt2["listing_status"] == "In final table")]
    capacity = lt2[lt2["procurement"] == "LT2c-1"]
    storage = earlier[earlier["technology"] == "Battery Storage"]
    return [
        weighted(final, "expected_annual_production_mwh"),  # 88.84
        weighted(capacity, "contract_capacity_mw"),  # 563.48
        weighted(storage[storage["procurement"] == "E-LT1"], "contract_capacity_mw"),  # 881.09
        weighted(storage[storage["procurement"] == "LT1"], "contract_capacity_mw"),  # 672.32
        *annual["avg_price_cad_mwh"].tolist(),  # 133.63, 62.78, 43.68, 33.84
    ]


def test_english_readme_prices_match_data(headline_prices):
    text = read("README.md")
    for price in headline_prices:
        assert english_money(price) in text, english_money(price)


def test_french_readme_prices_match_data(headline_prices):
    text = read("README_FR.md")
    for price in headline_prices:
        assert french_money(price) in text, french_money(price)


def test_hour_counts_match_data():
    annual = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv")
    for name in READMES:
        text = read(name)
        for column in ["hours_at_or_below_0", "hours_above_500"]:
            for value in annual[column]:
                assert re.search(rf"\b{value}\b", text), (name, column, value)


@pytest.mark.parametrize("name", READMES)
def test_local_links_exist(name):
    """[text](path) and ![alt](path): every local path must exist."""
    targets = re.findall(r"\]\(([^)]+)\)", read(name))
    local = [t for t in targets if not t.startswith(("http://", "https://", "#"))]
    assert local, "no local links found"
    for target in local:
        assert (PROJECT_ROOT / target).exists(), target
