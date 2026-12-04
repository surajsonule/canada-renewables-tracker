"""Download the raw source files into data/raw/.

Run:  python scripts/00_download_data.py

- Files that already exist are skipped (raw data is never overwritten).
- If a download fails, the script prints the URL so you can download it
  manually in a browser and save it to the path shown.
"""

from pathlib import Path

import requests

# Project root = the folder above scripts/
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

# Some websites block requests that do not look like a browser,
# so we send a normal browser-style User-Agent header.
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

# Each entry: (where to save it, URL to download from)
FILES_TO_DOWNLOAD = [
    (
        RAW_DIR / "ieso" / "LT2e-1-20260409-Public-Result-Table.pdf",
        "https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/energy/"
        "LT2e-1-20260409-Public-Result-Table.pdf",
    ),
    (
        RAW_DIR / "ieso" / "LT2c-1-20260702-Public-Result-Table-With-Individual-Prices.pdf",
        "https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/capacity/"
        "LT2c-1-20260702-Public-Result-Table-With-Individual-Prices.pdf",
    ),
    (
        RAW_DIR / "ieso" / "LT2-W1-results-overview.pdf",
        "https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/"
        "LT2-W1-results-overview.pdf",
    ),
    # Later version of the LT2 energy-stream table that adds individual prices.
    (
        RAW_DIR / "ieso" / "LT2e-1-Public-Result-Table-with-Prices-2026-05-08.pdf",
        "https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/energy/"
        "LT2e-1-Public-Result-Table-with-Prices-2026-05-08.pdf",
    ),
    # LT1 final results (for comparison with LT2). IESO replaced the June 2025
    # version (LT1-RFP-results-table-20250611.pdf, now a 404) with this one.
    (
        RAW_DIR / "ieso" / "LT1-RFP-results-table-20260417.pdf",
        "https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/"
        "LT1-RFP-results-table-20260417.pdf",
    ),
    # Expedited LT1 (E-LT1) selected proponents, the companion to LT1.
    (
        RAW_DIR / "ieso" / "ELT1-RFP-Selected-Proponents.pdf",
        "https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/"
        "ELT1-RFP-Selected-Proponents.pdf",
    ),
]

# AESO Historical Pool Price report (public ETS site, no API key needed).
# One CSV per calendar year. Dates in the URL are MMDDYYYY.
# IMPORTANT: endDate is EXCLUSIVE (found by testing: endDate=12312023 stops at
# Dec 30). So each period ends on the 1st day of the next period.
# 2026 is a partial year: Jan 1 to Nov 30 (last full month before download).
# Note: plain http:// is used on purpose - the ETS server's HTTPS uses old TLS
# settings that modern Python refuses. The data is public and we check the
# content (header row) before saving.
AESO_REPORT_URL = (
    "http://ets.aeso.ca/ets_web/ip/Market/Reports/HistoricalPoolPriceReportServlet"
    "?beginDate={begin}&endDate={end}&contentType=csv"
)
AESO_PERIODS = [
    ("2023", "01012023", "01012024"),
    ("2024", "01012024", "01012025"),
    ("2025", "01012025", "01012026"),
    ("2026_jan-nov", "01012026", "12012026"),
]
# AESO 2024 Annual Market Statistics (March 2025): its Table 1 gives the official
# annual average pool prices for 2015-2024, used to validate our averages.
FILES_TO_DOWNLOAD.append(
    (
        RAW_DIR / "aeso" / "2024-Annual-Market-Statistics.pdf",
        "https://www.aeso.ca/download/listedfiles/2024-Annual-Market-Statistics.pdf",
    )
)

for label, begin, end in AESO_PERIODS:
    FILES_TO_DOWNLOAD.append(
        (
            RAW_DIR / "aeso" / f"aeso_pool_price_{label}.csv",
            AESO_REPORT_URL.format(begin=begin, end=end),
        )
    )


def download_file(save_path: Path, url: str) -> bool:
    """Download one file. Return True if the file is now on disk."""
    if save_path.exists():
        print(f"SKIP (already exists): {save_path.relative_to(PROJECT_ROOT)}")
        return True

    try:
        response = requests.get(url, headers=HEADERS, timeout=60)
        response.raise_for_status()  # raise an error for 404, 403, 500 ...
    except requests.RequestException as error:
        print(f"FAILED: {url}\n        reason: {error}")
        return False

    # Make sure we really received a PDF, not an HTML error page.
    is_pdf = response.content[:5] == b"%PDF-"
    if save_path.suffix == ".pdf" and not is_pdf:
        print(f"FAILED: {url}\n        reason: server did not return a PDF")
        return False

    # Make sure an AESO CSV really contains the pool price table header.
    if save_path.suffix == ".csv" and b"Date (HE)" not in response.content:
        print(f"FAILED: {url}\n        reason: response is not the pool price CSV")
        return False

    save_path.parent.mkdir(parents=True, exist_ok=True)
    save_path.write_bytes(response.content)
    size_kb = len(response.content) / 1024
    print(f"OK ({size_kb:,.0f} KB): {save_path.relative_to(PROJECT_ROOT)}")
    return True


def main() -> None:
    failures = []
    for save_path, url in FILES_TO_DOWNLOAD:
        if not download_file(save_path, url):
            failures.append((save_path, url))

    if failures:
        print("\nDownload these manually in your browser and save them here:")
        for save_path, url in failures:
            print(f"  {url}\n    -> {save_path.relative_to(PROJECT_ROOT)}")
    else:
        print("\nAll files are in data/raw/.")


if __name__ == "__main__":
    main()
