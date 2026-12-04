"""Clean AESO hourly pool prices into tidy hourly, monthly and annual tables.

Run:  python scripts/03_clean_aeso.py

Input  (data/raw/aeso/): aeso_pool_price_<year>.csv, from the AESO ETS
       "Historical Pool Price" report (see data/SOURCES.md)
Output (data/processed/):
  - aeso_pool_price_hourly.csv  : one row per hour, complete timeline
  - aeso_pool_price_monthly.csv : one row per month (Alberta local time)
  - aeso_pool_price_annual.csv  : one row per calendar year (2026 is partial)

How AESO writes time, and how we convert it
-------------------------------------------
AESO labels each hour by its HOUR ENDING (HE) in Alberta local time:
  "01/01/2025 01" = the hour from 00:00 to 01:00 on Jan 1, 2025.
Daylight saving time (DST) makes this tricky:
  - Spring forward: the clock jumps from 02:00 to 03:00, so HE02 does not exist.
    The hour after HE01 (01:00-02:00 standard time) is labelled HE03.
  - Fall back: 01:00-02:00 happens twice. AESO labels the second one "02*".
  - From 2026-11-01, Alberta stays on UTC-6 all year ("Alberta Time"), so there
    is no repeated hour in November 2026.
We turn each label into the hour's START time in Alberta local time, attach
the time zone (America/Edmonton, from the tzdata package), and also store it in
UTC. UTC has no gaps or repeats, so it is the safe key for sorting and joining.
"""

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "aeso"
OUT_DIR = PROJECT_ROOT / "data" / "processed"

HOURLY_OUTPUT = OUT_DIR / "aeso_pool_price_hourly.csv"
MONTHLY_OUTPUT = OUT_DIR / "aeso_pool_price_monthly.csv"
ANNUAL_OUTPUT = OUT_DIR / "aeso_pool_price_annual.csv"

TIMEZONE = "America/Edmonton"  # Alberta
HIGH_PRICE_THRESHOLD = 500  # $/MWh: "price spike" hours counted per month
LOW_PRICE_THRESHOLD = 0  # $/MWh: AESO's price floor is $0, so "<= 0" means "at the floor"


# ---------------------------------------------------------------------------
# 1. Read the raw files
# ---------------------------------------------------------------------------
def read_raw_file(path: Path) -> pd.DataFrame:
    """Read one AESO CSV. The file starts with a few title lines before the
    real header row ("Date (HE),Price ($),..."), so we find that row first."""
    lines = path.read_text(encoding="utf-8").splitlines()
    header_row = next(i for i, line in enumerate(lines) if line.startswith("Date (HE)"))
    df = pd.read_csv(path, skiprows=header_row, dtype=str)
    df["source_file"] = path.name
    return df


def read_all_raw_files() -> pd.DataFrame:
    files = sorted(RAW_DIR.glob("aeso_pool_price_*.csv"))
    if not files:
        raise FileNotFoundError(f"No AESO files in {RAW_DIR}: run 00_download_data.py")
    raw = pd.concat([read_raw_file(f) for f in files], ignore_index=True)
    print(f"Read {len(raw):,} rows from {len(files)} files")
    return raw


# ---------------------------------------------------------------------------
# 2. Convert "MM/DD/YYYY HE" labels to real timestamps
# ---------------------------------------------------------------------------
def add_timestamps(raw: pd.DataFrame) -> pd.DataFrame:
    """Add datetime (Alberta local time, hour beginning) and datetime_utc."""
    df = raw.copy()
    label = df["Date (HE)"].str.strip()

    # "11/02/2025 02*" -> date "11/02/2025", hour-ending label "02*"
    df["date_raw"] = pd.to_datetime(label.str[:10], format="%m/%d/%Y")
    df["hour_ending_label"] = label.str[11:]
    is_repeated_hour = df["hour_ending_label"].str.endswith("*")
    hour_ending = df["hour_ending_label"].str.rstrip("*").astype(int)

    # Hour BEGINNING as a clock time: HE01 starts at 00:00, HE24 at 23:00.
    clock_time = df["date_raw"] + pd.to_timedelta(hour_ending - 1, unit="h")

    # Attach the Alberta time zone. Two special cases:
    #  - ambiguous (fall back): clock time 01:00 happens twice. The first one
    #    (label "02") is still daylight time (True); the repeat ("02*") is not.
    #  - nonexistent (spring forward): HE03 would start at 02:00, which does not
    #    exist. It really starts at 01:00 standard time, i.e. 1 hour earlier.
    df["datetime"] = clock_time.dt.tz_localize(
        TIMEZONE,
        ambiguous=(~is_repeated_hour).to_numpy(),
        nonexistent=pd.Timedelta(hours=-1),
    )
    df["datetime_utc"] = df["datetime"].dt.tz_convert("UTC")
    return df


# ---------------------------------------------------------------------------
# 3. Duplicates, numbers, missing hours
# ---------------------------------------------------------------------------
def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Drop repeated hours (e.g. if two downloads overlap).

    The same hour with DIFFERENT prices would mean a real data problem, so
    the script stops in that case instead of guessing which one is right.
    """
    duplicated = df["datetime_utc"].duplicated(keep=False)
    if duplicated.any():
        conflicts = df[duplicated].groupby("datetime_utc")["Price ($)"].nunique()
        if (conflicts > 1).any():
            raise ValueError(f"Same hour, different prices: {conflicts[conflicts > 1].index[:5]}")
    n_before = len(df)
    df = df.drop_duplicates(subset="datetime_utc", keep="first")
    print(f"Duplicate hours removed: {n_before - len(df)}")
    return df


def convert_numbers(df: pd.DataFrame) -> pd.DataFrame:
    """Prices and demand are stored as text in quotes -> numbers.

    errors="raise": a value that is not a number stops the script.
    """
    df = df.copy()
    df["pool_price_cad_mwh"] = pd.to_numeric(df["Price ($)"], errors="raise")
    df["ail_demand_mw"] = pd.to_numeric(df["AIL Demand (MW)"], errors="raise")
    return df


def complete_timeline(df: pd.DataFrame) -> pd.DataFrame:
    """Make sure there is one row for EVERY hour between the first and last.

    Hours missing from AESO's files get a row with an empty price, so gaps are
    visible (and counted) instead of silently disappearing. We never invent a
    price for a missing hour.
    """
    df = df.set_index("datetime_utc").sort_index()
    all_hours = pd.date_range(df.index.min(), df.index.max(), freq="h", tz="UTC")
    missing = all_hours.difference(df.index)
    print(f"Missing hours (no price published): {len(missing)}")
    for hour in missing[:10]:
        print(f"  missing: {hour.tz_convert(TIMEZONE)}")

    df = df.reindex(all_hours)
    df.index.name = "datetime_utc"
    df = df.reset_index()

    # Recompute local time for every row (including any added empty rows).
    df["datetime"] = df["datetime_utc"].dt.tz_convert(TIMEZONE)
    df["date"] = df["datetime"].dt.strftime("%Y-%m-%d")
    return df


# ---------------------------------------------------------------------------
# 4. Summaries
# ---------------------------------------------------------------------------
def summarize(hourly: pd.DataFrame, period_column: str) -> pd.DataFrame:
    """Price statistics per period (month or year)."""
    price = hourly["pool_price_cad_mwh"]
    stats = hourly.assign(
        is_high=price > HIGH_PRICE_THRESHOLD,
        is_low=price <= LOW_PRICE_THRESHOLD,
    ).groupby(period_column)
    summary = stats.agg(
        hours_in_period=("datetime_utc", "size"),
        hours_with_price=("pool_price_cad_mwh", "count"),
        avg_price_cad_mwh=("pool_price_cad_mwh", "mean"),
        min_price_cad_mwh=("pool_price_cad_mwh", "min"),
        max_price_cad_mwh=("pool_price_cad_mwh", "max"),
        hours_above_500=("is_high", "sum"),
        hours_at_or_below_0=("is_low", "sum"),
        avg_ail_demand_mw=("ail_demand_mw", "mean"),
    )
    summary.insert(2, "missing_hours", summary["hours_in_period"] - summary["hours_with_price"])
    # Averages: simple mean over the hours (each hour counts once), as AESO does.
    # 4 decimals (not 2), so that an annual average rebuilt from monthly
    # averages (e.g. in Excel) is still exact to the cent.
    summary["avg_price_cad_mwh"] = summary["avg_price_cad_mwh"].round(4)
    summary["avg_ail_demand_mw"] = summary["avg_ail_demand_mw"].round(1)
    return summary.reset_index()


def build_monthly(hourly: pd.DataFrame) -> pd.DataFrame:
    """One row per calendar month, in Alberta local time."""
    hourly = hourly.assign(month=hourly["datetime"].dt.strftime("%Y-%m"))
    monthly = summarize(hourly, "month")
    monthly.insert(1, "year", monthly["month"].str[:4].astype(int))
    monthly.insert(2, "month_start", monthly["month"] + "-01")  # a date, for charts
    return monthly


def build_annual(hourly: pd.DataFrame) -> pd.DataFrame:
    """One row per calendar year, flagging years that are not complete."""
    hourly = hourly.assign(year=hourly["datetime"].dt.year)
    annual = summarize(hourly, "year")

    # A year is complete if the data runs from Jan 1 00:00 to Dec 31 23:00 local time.
    first = hourly.groupby("year")["datetime"].min()
    last = hourly.groupby("year")["datetime"].max()
    complete = (first.dt.strftime("%m-%d %H") == "01-01 00") & (
        last.dt.strftime("%m-%d %H") == "12-31 23"
    )
    annual.insert(1, "first_hour", first.dt.strftime("%Y-%m-%d %H:%M").to_numpy())
    annual.insert(2, "last_hour", last.dt.strftime("%Y-%m-%d %H:%M").to_numpy())
    annual.insert(3, "is_full_year", complete.to_numpy())
    return annual


def main() -> None:
    raw = read_all_raw_files()
    df = add_timestamps(raw)
    df = remove_duplicates(df)
    df = convert_numbers(df)
    hourly = complete_timeline(df)

    hourly = hourly[
        [
            "datetime",
            "datetime_utc",
            "date",
            "hour_ending_label",
            "pool_price_cad_mwh",
            "ail_demand_mw",
        ]
    ]
    monthly = build_monthly(hourly)
    annual = build_annual(hourly)

    # Timestamps are written in ISO format with their UTC offset, e.g.
    # "2025-11-02 01:00:00-06:00" and "2025-11-02 01:00:00-07:00" (fall back).
    hourly.to_csv(HOURLY_OUTPUT, index=False, lineterminator="\n")
    monthly.to_csv(MONTHLY_OUTPUT, index=False, lineterminator="\n")
    annual.to_csv(ANNUAL_OUTPUT, index=False, lineterminator="\n")

    for path, table in [
        (HOURLY_OUTPUT, hourly),
        (MONTHLY_OUTPUT, monthly),
        (ANNUAL_OUTPUT, annual),
    ]:
        print(f"Saved {path.relative_to(PROJECT_ROOT)}: {len(table):,} rows")
    print(annual.drop(columns=["avg_ail_demand_mw"]).to_string(index=False))


if __name__ == "__main__":
    main()
