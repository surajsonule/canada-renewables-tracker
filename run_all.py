"""Rebuild everything from the raw data, in order.

Run (from the project root, with the .venv active):
    python run_all.py              # scripts 01-09: processed data, Excel, charts, Power BI, SQL
    python run_all.py --download   # first download missing raw files (script 00)
    python run_all.py --test       # also run the pytest data-quality tests at the end

Each script runs in its own Python process, exactly as if you typed
"python scripts/<name>.py". If one fails, the rebuild stops there, so later
steps never use half-built inputs.
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

DOWNLOAD_STEP = ("00_download_data.py", "Download raw IESO and AESO files (skips existing)")
BUILD_STEPS = [
    ("01_extract_ieso.py", "Extract tables from the IESO PDFs"),
    ("02_clean_ieso.py", "Clean and combine the IESO projects"),
    ("03_clean_aeso.py", "Clean AESO hourly prices; monthly and annual tables"),
    ("04_build_excel.py", "Build the Excel workbook"),
    ("05_build_charts.py", "Build the PNG and HTML charts"),
    ("06_prepare_powerbi.py", "Prepare the Power BI tables"),
    ("07_build_powerbi_report.py", "Build the Power BI report (PBIP project)"),
    ("08_build_duckdb.py", "Build the DuckDB database and run the SQL queries"),
    ("09_build_dashboard.py", "Build the web dashboard (docs/index.html)"),
]


def run(command: list[str], label: str) -> float:
    """Run one command; stop the whole rebuild if it fails. Returns seconds taken."""
    print(f"\n=== {label} ===", flush=True)
    start = time.perf_counter()
    result = subprocess.run(command, cwd=PROJECT_ROOT)
    seconds = time.perf_counter() - start
    if result.returncode != 0:
        print(f"\nFAILED: {label} (exit code {result.returncode}). Rebuild stopped.")
        sys.exit(result.returncode)
    return seconds


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild all outputs from data/raw/.")
    parser.add_argument("--download", action="store_true", help="run 00_download_data.py first")
    parser.add_argument("--test", action="store_true", help="run pytest at the end")
    args = parser.parse_args()

    steps = ([DOWNLOAD_STEP] if args.download else []) + BUILD_STEPS
    timings = []
    for script, label in steps:
        # sys.executable = the Python running this file (the .venv one, if active)
        seconds = run([sys.executable, str(PROJECT_ROOT / "scripts" / script)], label)
        timings.append((script, seconds))
    if args.test:
        timings.append(("pytest", run([sys.executable, "-m", "pytest", "-q"], "Run tests")))

    print("\n=== Done ===")
    width = max(len(name) for name, _ in timings)  # widest script name, so columns line up
    for name, seconds in timings:
        print(f"  {name:<{width}} {seconds:6.1f} s")
    print(f"  {'total':<{width}} {sum(s for _, s in timings):6.1f} s")


if __name__ == "__main__":
    main()
