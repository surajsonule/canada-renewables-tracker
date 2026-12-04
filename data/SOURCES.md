# Data Sources

Every file in `data/raw/` is listed here with its publisher, URL and the date it was
accessed. Raw files are never edited: all cleaning happens in `scripts/`.
To re-download, run `python scripts/00_download_data.py`.

## IESO (Independent Electricity System Operator, Ontario)

| File (in `data/raw/ieso/`) | What it is | URL | Accessed | Status |
|---|---|---|---|---|
| `LT2e-1-20260409-Public-Result-Table.pdf` | LT2 Energy stream, Window 1, final results table (April 9, 2026) | https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/energy/LT2e-1-20260409-Public-Result-Table.pdf | - | **Manual download needed** |
| `LT2e-1-Public-Result-Table-with-Prices-2026-05-08.pdf` | LT2 Energy stream, Window 1, results table with prices (May 8, 2026) | https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/energy/LT2e-1-Public-Result-Table-with-Prices-2026-05-08.pdf | - | **Manual download needed** |
| `LT2c-1-20260702-Public-Result-Table-With-Individual-Prices.pdf` | LT2 Capacity stream, Window 1, final results with individual prices (July 2, 2026) | https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/capacity/LT2c-1-20260702-Public-Result-Table-With-Individual-Prices.pdf | - | **Manual download needed** |
| `LT2-W1-results-overview.pdf` | LT2 Window 1 results overview (headline figures, used to validate totals) | https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/LT2-W1-results-overview.pdf | - | **Manual download needed** |
| `LT1-RFP-results-table-20250611.pdf` | LT1 RFP final results table (June 11, 2025), for comparison | https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/LT1-RFP-results-table-20250611.pdf | - | **Manual download needed** |

IESO LT RFP landing page (context): https://www.ieso.ca/Sector-Participants/Resource-Acquisition-and-Contracts/Long-Term-RFP-and-Expedited-Process

> On 2026-12-04, automated download failed: `www.ieso.ca` did not resolve (DNS server
> failure, also via Google DNS 8.8.8.8). Fill in the "Accessed" date when the files are
> downloaded manually.

## AESO (Alberta Electric System Operator)

| File (in `data/raw/aeso/`) | Period | Rows (hours) | Accessed |
|---|---|---|---|
| `aeso_pool_price_2023.csv` | 2023-01-01 HE01 to 2023-12-31 HE24 | 8,760 | 2026-12-04 |
| `aeso_pool_price_2024.csv` | 2024-01-01 HE01 to 2024-12-31 HE24 | 8,784 (leap year) | 2026-12-04 |
| `aeso_pool_price_2025.csv` | 2025-01-01 HE01 to 2025-12-31 HE24 | 8,760 | 2026-12-04 |
| `aeso_pool_price_2026_jan-nov.csv` | 2026-01-01 HE01 to 2026-11-30 HE24 (partial year) | 8,015 (8,016 expected; to investigate in Phase 3) | 2026-12-04 |

- **Publisher:** AESO, Energy Trading System (ETS) public reports, "Historical Pool Price" report.
- **URL pattern:** `http://ets.aeso.ca/ets_web/ip/Market/Reports/HistoricalPoolPriceReportServlet?beginDate=MMDDYYYY&endDate=MMDDYYYY&contentType=csv`
- **Columns:** `Date (HE)` (date + hour ending), `Price ($)` (pool price, $/MWh),
  `30Ravg ($)` (30-day rolling average price), `AIL Demand (MW)` (Alberta Internal Load).
- **Notes found while downloading:**
  - `endDate` is **exclusive**: each request ends on the 1st day of the next period.
  - Times are hour-ending (HE01 = 00:00-01:00) in Alberta local time. On the autumn
    daylight-saving change the repeated hour appears as `02*`
    (e.g. `11/05/2023 02*`). To be handled in Phase 3.
  - The HTTPS version of the ETS site fails the TLS handshake with modern Python,
    so the script uses `http://`.
- **Other AESO sources (not used, for reference):**
  - Market and System Reporting: https://www.aeso.ca/market/market-and-system-reporting/
  - Data requests (historical hourly files): https://www.aeso.ca/market/market-and-system-reporting/data-requests/
