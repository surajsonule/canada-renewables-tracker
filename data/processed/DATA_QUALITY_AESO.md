# Data Quality Report: AESO hourly pool prices

Pipeline: `scripts/03_clean_aeso.py` (raw CSV → hourly, monthly, annual tables) →
`tests/test_aeso.py` (19 checks). Sources: see `data/SOURCES.md`. Raw files accessed 2026-12-04.

## 1. Rows per source

| Raw file (`data/raw/aeso/`) | Period (Alberta time) | Rows | Expected |
|---|---|---|---|
| `aeso_pool_price_2023.csv` | 2023-01-01 HE01 → 2023-12-31 HE24 | 8,760 | 8,760 |
| `aeso_pool_price_2024.csv` | 2024-01-01 HE01 → 2024-12-31 HE24 | 8,784 | 8,784 (leap year) |
| `aeso_pool_price_2025.csv` | 2025-01-01 HE01 → 2025-12-31 HE24 | 8,760 | 8,760 |
| `aeso_pool_price_2026_jan-nov.csv` | 2026-01-01 HE01 → 2026-11-30 HE24 | 8,015 | 8,015 (see 3.3) |
| **Total** | | **34,319** | |

Outputs (`data/processed/`):

| File | Rows | Content |
|---|---|---|
| `aeso_pool_price_hourly.csv` | 34,319 | `datetime` (local, hour beginning, with UTC offset), `datetime_utc`, `date`, `hour_ending_label`, `pool_price_cad_mwh`, `ail_demand_mw` |
| `aeso_pool_price_monthly.csv` | 47 | Jan 2023 → Nov 2026: hours, missing hours, average / min / max price, hours > $500, hours ≤ $0, average demand |
| `aeso_pool_price_annual.csv` | 4 | Same statistics per year, plus first/last hour and `is_full_year` (2026 = partial) |

## 2. Missing values, duplicates, gaps
- **Duplicates:** 0 (the script stops if one hour has two different prices)
- **Missing hours:** 0. The timeline is complete: every row is exactly one hour after the
  previous one in UTC. If AESO left an hour out, the script would add a row with an
  **empty** price (never an invented one) and count it in `missing_hours`.
- **Non-numeric values:** none (the conversion stops the script on any).

## 3. Cleaning decisions

| # | Issue | Decision | Why |
|---|---|---|---|
| 1 | Each file starts with title lines before the header row | The header row is found by its text (`Date (HE)`), not by a fixed line number | Robust if AESO changes the title block |
| 2 | Time is given as **hour ending** in Alberta local time (`01/01/2025 01` = 00:00–01:00) | Converted to the hour's **start** (`datetime`, with UTC offset) and to `datetime_utc` | Hour-beginning timestamps are standard for analysis; UTC has no gaps or repeats |
| 3 | **Spring forward:** HE02 does not exist; the hour 01:00–02:00 MST is labelled HE03 | HE03's computed start (02:00) does not exist on the clock, so it is moved 1 hour back to 01:00 MST (`nonexistent = -1 hour`) | Gives the correct, consecutive UTC hour |
| 4 | **Fall back:** 01:00–02:00 happens twice; the second is labelled `02*` | `02` = daylight time (UTC−6), `02*` = standard time (UTC−7) | Two different real hours, one hour apart in UTC (tested) |
| 5 | **Alberta Time from 2026-11-01:** no fall-back hour in Nov 2026 | Handled by the IANA time zone rules (`tzdata` 2026f, **pinned** in `requirements.txt`) | An older `tzdata` would wrongly put Nov 2026 hours at UTC−7 |
| 6 | Prices and demand stored as quoted text | `pd.to_numeric(errors="raise")` | Fail loudly instead of silent blanks |
| 7 | `30Ravg ($)` column (AESO's 30-day rolling average) | Dropped | Derived from the price; any average is recomputed from hourly data |
| 8 | Averages | Simple mean over hours (each hour counts once) | Reproduces AESO's published annual averages exactly (see 4) |
| 9 | Month and year boundaries | Based on **Alberta local time** | Matches how AESO and market participants report months |

## 4. Validation against AESO's published figures

| Year | Our average ($/MWh) | AESO 2024 Annual Market Statistics, Table 1 | Difference |
|---|---|---|---|
| 2023 | 133.63 | 133.63 | 0.00 |
| 2024 | 62.78 | 62.78 | 0.00 |

Price range: minimum **$0.00**, maximum **$999.99** in every year, inside AESO's
$0/MWh floor and $1,000/MWh administrative price cap (offer cap $999.99/MWh).

## 5. Observations (from the cleaned data)

| Year | Avg price ($/MWh) | Hours > $500 | Hours at $0 | Avg demand (MW) |
|---|---|---|---|---|
| 2023 | 133.63 | 606 | 47 | 9,850.8 |
| 2024 | 62.78 | 195 | 376 | 10,112.3 |
| 2025 | 43.68 | 138 | 713 | 10,316.3 |
| 2026 (Jan–Nov) | 33.84 | 85 | 927 | 10,490.0 |

- Average prices fell every year while average demand rose.
- Hours at the $0 floor rose from 47 (2023) to 927 in the first 11 months of 2026, and
  hours above $500 fell from 606 to 85.
- In every year, prices are highest in the early evening (hours starting 17:00–20:00) and
  lowest overnight (`notebooks/02_explore_aeso.ipynb`, section 7).
- 2026 covers 11 months: compare it with full years with care (`is_full_year`).

## 6. Tests (`tests/test_aeso.py`, 19 checks)
- **Timeline:** no duplicate timestamps; every step exactly 1 hour; hours per year = 8,760 /
  8,784 / 8,760 / 8,015, cross-checked against the time zone database; no hours without a price;
  local time = UTC time
- **Daylight saving:** spring days have 23 hours, fall-back days 25, 2026-11-01 has 24, all
  others 24; `02` and `02*` are one hour apart in UTC; UTC−6 throughout after 2026-11-01
- **Prices:** within the $0 floor and $1,000 cap; demand plausible; annual averages = AESO's
  published 2023 and 2024 figures
- **Monthly / annual:** counts add up to the hourly data; averages, minimums and maximums match a
  recalculation; min ≤ avg ≤ max; March 743 hours, November 721 (720 in 2026), Feb 2024 696;
  annual totals = sum of months; `is_full_year` correct

## 7. Limitations
- Pool price only; no ancillary services, intertie or generation-by-fuel data.
- 2026 is partial (to November 30).
- AESO's published annual figures were available for 2023 and 2024 only; 2025 and 2026
  averages are validated by the internal consistency tests, not against an AESO publication.
- The price floor and cap come from AESO's 2020 pricing framework document; the data
  (0 to 999.99) is consistent with them for 2023–2026. The Restructured Energy Market may
  change them in future.
