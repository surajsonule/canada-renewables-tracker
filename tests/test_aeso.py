"""Data-quality tests for the cleaned AESO pool price tables.

Run:  pytest            (or use the Testing panel in VS Code)

Reference figures:
  - Price floor $0/MWh and administrative price cap $1,000/MWh (offer cap
    $999.99/MWh): AESO, "Pricing Framework Recommendation to the Minister",
    July 31, 2020, page 4.
  - Annual average pool prices 2023 and 2024: AESO 2024 Annual Market
    Statistics (March 2025), Table 1 "Daily Average"
    (data/raw/aeso/2024-Annual-Market-Statistics.pdf).
"""

from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
TIMEZONE = "America/Edmonton"

PRICE_FLOOR = 0.0  # $/MWh
PRICE_CAP = 1000.0  # $/MWh (administrative price cap; offers are capped at $999.99)

# Hours per year in Alberta local time:
#   normal year 8,760; leap year (2024) 8,784. Spring-forward (-1 hour) and
#   fall-back (+1 hour) cancel out. 2026 runs Jan 1 to Nov 30: 334 days x 24 =
#   8,016, minus the spring-forward hour, and NO fall-back hour, because Alberta
#   stays on UTC-6 from 2026-11-01 -> 8,015.
EXPECTED_HOURS_PER_YEAR = {2023: 8760, 2024: 8784, 2025: 8760, 2026: 8015}

# AESO 2024 Annual Market Statistics, Table 1, pool price "Daily Average" ($/MWh)
AESO_PUBLISHED_ANNUAL_AVERAGE = {2023: 133.63, 2024: 62.78}

# Published averages are rounded to the cent.
PRICE_TOLERANCE = 0.005


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def hourly() -> pd.DataFrame:
    path = PROCESSED_DIR / "aeso_pool_price_hourly.csv"
    assert path.exists(), "Run scripts/03_clean_aeso.py first"
    df = pd.read_csv(path)
    df["datetime_utc"] = pd.to_datetime(df["datetime_utc"], utc=True)
    # Local times carry different offsets (-07:00 / -06:00), so parse via UTC
    # and convert back to Alberta time.
    df["datetime_local"] = pd.to_datetime(df["datetime"], utc=True).dt.tz_convert(TIMEZONE)
    df["year"] = df["datetime_local"].dt.year
    return df


@pytest.fixture(scope="module")
def monthly() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "aeso_pool_price_monthly.csv")


@pytest.fixture(scope="module")
def annual() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv").set_index("year")


# ---------------------------------------------------------------------------
# 1. Hourly timeline
# ---------------------------------------------------------------------------
def test_no_duplicate_timestamps(hourly):
    assert not hourly["datetime_utc"].duplicated().any()


def test_hours_are_consecutive(hourly):
    """Every row is exactly 1 hour after the previous one (in UTC)."""
    steps = hourly["datetime_utc"].diff().dropna()
    assert (steps == pd.Timedelta(hours=1)).all()


def test_expected_hour_count_per_year(hourly):
    counts = hourly.groupby("year").size().to_dict()
    assert counts == EXPECTED_HOURS_PER_YEAR


def test_expected_hours_match_time_zone_rules(hourly):
    """Cross-check the hand-written counts above against the time zone database."""
    for year, group in hourly.groupby("year"):
        first, last = group["datetime_local"].min(), group["datetime_local"].max()
        expected = pd.date_range(first, last, freq="h")
        assert len(group) == len(expected), year


def test_no_gaps_in_prices(hourly):
    """Flag gaps: hours in the timeline with no published price."""
    gaps = hourly.loc[hourly["pool_price_cad_mwh"].isna(), "datetime"]
    assert gaps.empty, f"{len(gaps)} hours without a price, e.g. {gaps.head().tolist()}"


def test_local_time_matches_utc(hourly):
    assert (hourly["datetime_local"].dt.tz_convert("UTC") == hourly["datetime_utc"]).all()


# ---------------------------------------------------------------------------
# 2. Daylight saving time handled correctly
# ---------------------------------------------------------------------------
def test_dst_days_have_23_or_25_hours(hourly):
    hours_per_day = hourly.groupby("date").size()
    spring_days = ["2023-03-12", "2024-03-10", "2025-03-09", "2026-03-08"]
    fall_days = ["2023-11-05", "2024-11-03", "2025-11-02"]
    assert (hours_per_day[spring_days] == 23).all()
    assert (hours_per_day[fall_days] == 25).all()
    # Alberta stopped changing clocks: 2026-11-01 is a normal 24-hour day.
    assert hours_per_day["2026-11-01"] == 24
    # Every other day has 24 hours.
    others = hours_per_day.drop(spring_days + fall_days)
    assert (others == 24).all()


def test_repeated_fall_hour_is_two_different_hours(hourly):
    """'02' and '02*' show the same clock time but are an hour apart in UTC."""
    day = hourly[hourly["date"] == "2025-11-02"].set_index("hour_ending_label")
    gap = day.loc["02*", "datetime_utc"] - day.loc["02", "datetime_utc"]
    assert gap == pd.Timedelta(hours=1)


def test_no_utc_offset_change_after_alberta_time(hourly):
    """From 2026-11-01 Alberta stays on UTC-6."""
    after = hourly[hourly["datetime_utc"] >= pd.Timestamp("2026-11-01 06:00", tz="UTC")]
    assert after["datetime"].str.endswith("-06:00").all()


# ---------------------------------------------------------------------------
# 3. Prices
# ---------------------------------------------------------------------------
def test_prices_within_floor_and_cap(hourly):
    price = hourly["pool_price_cad_mwh"].dropna()
    assert price.min() >= PRICE_FLOOR
    assert price.max() <= PRICE_CAP


def test_demand_is_plausible(hourly):
    """Alberta Internal Load: positive, and below 20,000 MW (peak is ~12,400 MW)."""
    demand = hourly["ail_demand_mw"].dropna()
    assert demand.between(1, 20_000).all()


@pytest.mark.parametrize("year", sorted(AESO_PUBLISHED_ANNUAL_AVERAGE))
def test_annual_average_matches_aeso_published(hourly, annual, year):
    published = AESO_PUBLISHED_ANNUAL_AVERAGE[year]
    ours = hourly.loc[hourly["year"] == year, "pool_price_cad_mwh"].mean()
    assert ours == pytest.approx(published, abs=PRICE_TOLERANCE)
    assert annual.loc[year, "avg_price_cad_mwh"] == pytest.approx(published, abs=PRICE_TOLERANCE)


# ---------------------------------------------------------------------------
# 4. Monthly table adds up to the hourly data
# ---------------------------------------------------------------------------
def test_monthly_counts_add_up_to_hourly(hourly, monthly):
    price = hourly["pool_price_cad_mwh"]
    assert monthly["hours_in_period"].sum() == len(hourly)
    assert monthly["hours_with_price"].sum() == price.notna().sum()
    assert monthly["hours_above_500"].sum() == (price > 500).sum()
    assert monthly["hours_at_or_below_0"].sum() == (price <= 0).sum()
    assert (
        monthly["missing_hours"] == monthly["hours_in_period"] - monthly["hours_with_price"]
    ).all()


def test_monthly_values_match_hourly_recalculation(hourly, monthly):
    month = hourly["datetime_local"].dt.strftime("%Y-%m")
    recalculated = hourly.groupby(month)["pool_price_cad_mwh"].agg(["mean", "min", "max", "size"])
    table = monthly.set_index("month")
    assert table.index.tolist() == recalculated.index.tolist()
    assert (table["hours_in_period"] == recalculated["size"]).all()
    assert (table["avg_price_cad_mwh"] - recalculated["mean"]).abs().max() <= PRICE_TOLERANCE
    assert (table["min_price_cad_mwh"] == recalculated["min"]).all()
    assert (table["max_price_cad_mwh"] == recalculated["max"]).all()


def test_monthly_min_avg_max_in_order(monthly):
    assert (monthly["min_price_cad_mwh"] <= monthly["avg_price_cad_mwh"]).all()
    assert (monthly["avg_price_cad_mwh"] <= monthly["max_price_cad_mwh"]).all()


def test_monthly_hours_follow_calendar(monthly):
    """March loses 1 hour (spring forward); November gains 1 (fall back) up to 2025."""
    hours = monthly.set_index("month")["hours_in_period"]
    for year in (2023, 2024, 2025, 2026):
        assert hours[f"{year}-03"] == 743
    for year in (2023, 2024, 2025):
        assert hours[f"{year}-11"] == 721
    assert hours["2026-11"] == 720  # no fall back under Alberta Time
    assert hours["2024-02"] == 696  # leap year: 29 days


# ---------------------------------------------------------------------------
# 5. Annual table
# ---------------------------------------------------------------------------
def test_annual_totals_match_monthly(monthly, annual):
    by_year = monthly.groupby("year")[["hours_in_period", "hours_above_500"]].sum()
    by_year["hours_at_or_below_0"] = monthly.groupby("year")["hours_at_or_below_0"].sum()
    for column in by_year.columns:
        assert (annual[column] == by_year[column]).all(), column


def test_full_year_flag(annual):
    assert annual["is_full_year"].to_dict() == {2023: True, 2024: True, 2025: True, 2026: False}
