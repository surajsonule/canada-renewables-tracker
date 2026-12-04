# Data Sources

Every file in `data/raw/` is listed here with its publisher, URL and the date it was
accessed. Raw files are never edited: all cleaning happens in `scripts/`.
To re-download, run `python scripts/00_download_data.py`.

## IESO (Independent Electricity System Operator, Ontario)

Publisher: IESO. All files accessed **2026-12-04** with `scripts/00_download_data.py`.

| File (in `data/raw/ieso/`) | What it is | Pages | URL |
|---|---|---|---|
| `LT2e-1-20260409-Public-Result-Table.pdf` | LT2 Energy stream, Window 1, final results (April 9, 2026), no prices | 3 | https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/energy/LT2e-1-20260409-Public-Result-Table.pdf |
| `LT2e-1-Public-Result-Table-with-Prices-2026-05-08.pdf` | LT2 Energy stream, Window 1, final results **with fixed prices** (May 8, 2026) | 4 | https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/energy/LT2e-1-Public-Result-Table-with-Prices-2026-05-08.pdf |
| `LT2c-1-20260702-Public-Result-Table-With-Individual-Prices.pdf` | LT2 Capacity stream, Window 1, final results with individual prices (July 2, 2026) | 1 | https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/capacity/LT2c-1-20260702-Public-Result-Table-With-Individual-Prices.pdf |
| `LT2-W1-results-overview.pdf` | "Results of the IESO's Long-Term 2 Window 1 Energy Stream" (April 2026). **Energy stream only**: used to validate energy-stream totals | 11 | https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/LT2-W1-results-overview.pdf |
| `LT1-RFP-results-table-20260417.pdf` | LT1 RFP final results (version dated April 17, 2026), for comparison | 5 | https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/LT1-RFP-results-table-20260417.pdf |
| `ELT1-RFP-Selected-Proponents.pdf` | Expedited LT1 (E-LT1) RFP final results (page footer dated September 18, 2023), for comparison | 3 | https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/ELT1-RFP-Selected-Proponents.pdf |

IESO LT RFP landing page (where the LT1/E-LT1 links were found):
https://www.ieso.ca/Sector-Participants/Resource-Acquisition-and-Contracts/Long-Term-RFP-and-Expedited-Process

Notes:
- The older LT1 table URL `.../LT1-RFP-results-table-20250611.pdf` now redirects to an
  IESO 404 page; the landing page links to the 2026-04-17 version instead.
- `ieso.ca` could only be reached through a Canadian (Toronto) VPN connection; from the
  original network its DNS lookups failed.

## AESO (Alberta Electric System Operator)

| File (in `data/raw/aeso/`) | Period | Rows (hours) | Accessed |
|---|---|---|---|
| `aeso_pool_price_2023.csv` | 2023-01-01 HE01 to 2023-12-31 HE24 | 8,760 | 2026-12-04 |
| `aeso_pool_price_2024.csv` | 2024-01-01 HE01 to 2024-12-31 HE24 | 8,784 (leap year) | 2026-12-04 |
| `aeso_pool_price_2025.csv` | 2025-01-01 HE01 to 2025-12-31 HE24 | 8,760 | 2026-12-04 |
| `aeso_pool_price_2026_jan-nov.csv` | 2026-01-01 HE01 to 2026-11-30 HE24 (partial year) | 8,015 (correct: no fall-back hour in Nov 2026, see "Alberta Time" below) | 2026-12-04 |
| `2024-Annual-Market-Statistics.pdf` | AESO 2024 Annual Market Statistics (March 2025). Table 1 gives annual average pool prices (2023: $133.63, 2024: $62.78), used to validate our averages | n/a | 2026-12-04 |

Annual statistics URL: https://www.aeso.ca/download/listedfiles/2024-Annual-Market-Statistics.pdf
(the same URL pattern for 2023 and 2025 returned 404 on 2026-12-04).

- **Publisher:** AESO, Energy Trading System (ETS) public reports, "Historical Pool Price" report.
- **URL pattern:** `http://ets.aeso.ca/ets_web/ip/Market/Reports/HistoricalPoolPriceReportServlet?beginDate=MMDDYYYY&endDate=MMDDYYYY&contentType=csv`
- **Columns:** `Date (HE)` (date + hour ending), `Price ($)` (pool price, $/MWh),
  `30Ravg ($)` (30-day rolling average price), `AIL Demand (MW)` (Alberta Internal Load).
- **Notes found while downloading:**
  - `endDate` is **exclusive**: each request ends on the 1st day of the next period.
  - Times are hour-ending (HE01 = 00:00-01:00) in Alberta local time. On the autumn
    daylight-saving change the repeated hour appears as `02*`
    (e.g. `11/05/2023 02*`). On the spring change, HE02 is skipped. Handled in
    `scripts/03_clean_aeso.py`.
  - The HTTPS version of the ETS site fails the TLS handshake with modern Python,
    so the script uses `http://`.

## Reference documents (facts used in code and tests, not downloaded)

| Fact | Source | Accessed |
|---|---|---|
| Alberta pool price: administrative price cap **$1,000/MWh**, offer cap **$999.99/MWh**, offer and price floor **$0/MWh** | AESO, *Pricing Framework Recommendation to the Minister*, July 31, 2020, p. 4: https://www.aeso.ca/assets/Uploads/Pricing-Framework-Recommendation-Report-2020-FINAL4.pdf | 2026-12-04 |
| **Alberta Time:** from November 1, 2026 Alberta no longer falls back to Mountain Standard Time and stays on UTC−6 year-round | Government of Alberta, "Alberta's new time system (ABT)": https://www.alberta.ca/albertas-new-time-system (found via web search); corroborated by the IANA time zone database 2026f (`tzdata` 2026.6), which has America/Edmonton at UTC−6 after 2026-11-01 | 2026-12-04 |
- **Other AESO sources (not used, for reference):**
  - Market and System Reporting: https://www.aeso.ca/market/market-and-system-reporting/
  - Data requests (historical hourly files): https://www.aeso.ca/market/market-and-system-reporting/data-requests/
