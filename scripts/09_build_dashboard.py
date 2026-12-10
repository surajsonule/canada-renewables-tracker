"""Build the interactive dashboard: one web page that anyone can open with a link.

Run (from the project root, with the .venv active):
    python scripts/09_build_dashboard.py

Input   data/processed/*.csv           (made by scripts 02 and 03)
Template scripts/dashboard_template.html (layout, styles and JavaScript)
Output  docs/index.html                 (published by GitHub Pages from the docs/ folder)

How it works
------------
The page carries its own data: small summary tables, written into the page as JSON
(the 47 projects, 47 monthly averages, 96 hour-of-day averages and 4 yearly counts),
instead of all 34,319 hourly prices, so it stays light and loads quickly. The charts
are drawn in the visitor's browser by plotly.js, loaded from the plotly CDN. When a
visitor changes a filter, a short JavaScript function picks the matching rows and
redraws the chart. There is no server: the page works from any static host.

Every number in the text (findings, "Data as of" date) is calculated from the data.
"""

import html
import json
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_PATH = PROJECT_ROOT / "docs" / "index.html"
# The page layout, styles and JavaScript; the __NAME__ tokens are filled in below
TEMPLATE_PATH = Path(__file__).resolve().parent / "dashboard_template.html"

REPO_URL = "https://github.com/surajsonule/canada-renewables-tracker"
FRENCH_README_URL = f"{REPO_URL}/blob/main/README_FR.md"
# Same plotly.js version as the HTML charts (plotly 7.2.0), pinned with its hash
PLOTLY_JS = (
    '<script src="https://cdn.plot.ly/plotly-4.1.1.min.js" '
    'integrity="sha256-O24V1F27f8pb0glCkelh3cVHLNiHAJ5gCaVtq2aNch8=" '
    'crossorigin="anonymous"></script>'
)

# Same colours as the PNG and HTML charts (scripts/05_build_charts.py)
TECH_COLOURS = {
    "Solar": "#257de0",
    "Wind": "#f47230",
    "Battery Storage": "#00b894",
    "Gas": "#f2a600",  # categorical slot 4 (yellow): only in E-LT1 and LT1
    "Other": "#8c8c8c",  # neutral grey: one LT1 biogas project
}
YEAR_COLOURS = {2023: "#84b9f3", 2024: "#338ced", 2025: "#1b64be", 2026: "#0e3d7e"}
SERIES_COLOURS = {"at_0": "#257de0", "above_500": "#f47230"}
PROCUREMENT_ORDER = ["E-LT1", "LT1", "LT2e-1", "LT2c-1"]
PROCUREMENT_NAMES = {
    "E-LT1": "E-LT1 (2023, capacity)",
    "LT1": "LT1 (capacity)",
    "LT2e-1": "LT2e-1 (2026, energy)",
    "LT2c-1": "LT2c-1 (2026, capacity)",
}
EVENING_HOURS = (17, 20)  # hours beginning 17:00 to 20:00, as in the Power BI report


# ---------------------------------------------------------------------------
# 1. Summary tables (the data written into the page)
# ---------------------------------------------------------------------------
def load_projects() -> pd.DataFrame:
    projects = pd.concat(
        [
            pd.read_csv(PROCESSED_DIR / "ieso_lt1_elt1_projects.csv"),
            pd.read_csv(PROCESSED_DIR / "ieso_lt2_projects.csv"),
        ]
    )
    # The weight IESO uses for its averages: expected MWh for energy, contract MW for capacity
    energy = projects["price_unit"] == "$/MWh"
    projects["weight"] = projects["contract_capacity_mw"].where(
        ~energy, projects["expected_annual_production_mwh"]
    )
    order = {name: i for i, name in enumerate(PROCUREMENT_ORDER)}
    return projects.sort_values(
        ["procurement", "project_name"],
        key=lambda s: s.map(order) if s.name == "procurement" else s,
    )


def read_hourly() -> pd.DataFrame:
    path = PROCESSED_DIR / "aeso_pool_price_hourly.csv"
    return pd.read_csv(path, dtype={"hour_ending_label": str})


def weighted_price(rows: pd.DataFrame) -> float:
    rows = rows.dropna(subset=["price"])
    return (rows["price"] * rows["weight"]).sum() / rows["weight"].sum()


def year_labels(annual: pd.DataFrame) -> dict[int, str]:
    """2023 -> "2023"; a partial year -> "2026 (Jan–Nov)"."""
    labels = {}
    for row in annual.itertuples():
        if row.is_full_year:
            labels[row.year] = str(row.year)
        else:
            first = pd.Timestamp(row.first_hour).strftime("%b")
            last = pd.Timestamp(row.last_hour).strftime("%b")
            labels[row.year] = f"{row.year} ({first}–{last})"
    return labels


def build_data() -> dict:
    projects = load_projects()
    monthly = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_monthly.csv")
    annual = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv")
    hourly = pd.read_csv(
        PROCESSED_DIR / "aeso_pool_price_hourly.csv", dtype={"hour_ending_label": str}
    )
    hourly["year"] = hourly["date"].str[:4].astype(int)
    # hour beginning, Alberta time: "2023-01-01 17:00:00-07:00" -> 17
    hourly["hour"] = hourly["datetime"].str[11:13].astype(int)

    storage = projects[projects["technology"] == "Battery Storage"]
    by_hour = hourly.groupby(["year", "hour"])["pool_price_cad_mwh"].mean().round(2)
    return {
        "procurements": PROCUREMENT_ORDER,
        "procurement_names": PROCUREMENT_NAMES,
        "technologies": [t for t in TECH_COLOURS if t in set(projects["technology"])],
        "years": [int(y) for y in annual["year"]],
        "year_labels": {str(k): v for k, v in year_labels(annual).items()},
        "colours": {
            "technology": TECH_COLOURS,
            "year": {str(k): v for k, v in YEAR_COLOURS.items()},
            "series": SERIES_COLOURS,
        },
        "projects": [
            {
                "procurement": r.procurement,
                "project": r.project_name,
                "technology": r.technology,
                "mw": round(r.contract_capacity_mw, 3),
                "price": None if pd.isna(r.price) else round(r.price, 2),
                "unit": r.price_unit,
                "weight": None if pd.isna(r.weight) else round(r.weight, 2),
                "zone": r.zone,
            }
            for r in projects.itertuples()
        ],
        "storage": [
            {
                "procurement": name,
                "price": round(weighted_price(rows), 2),
                "mw": round(rows["contract_capacity_mw"].sum(), 1),
                "projects": len(rows),
            }
            for name in PROCUREMENT_ORDER
            if not (rows := storage[storage["procurement"] == name]).empty
        ],
        "monthly": [
            {"month": r.month_start, "year": int(r.year), "price": round(r.avg_price_cad_mwh, 2)}
            for r in monthly.itertuples()
        ],
        "extremes": [
            {
                "year": int(r.year),
                "at_0": int(r.hours_at_or_below_0),
                "above_500": int(r.hours_above_500),
            }
            for r in annual.itertuples()
        ],
        "hour_of_day": [
            {"year": int(year), "hour": int(hour), "price": float(price)}
            for (year, hour), price in by_hour.items()
        ],
    }


# ---------------------------------------------------------------------------
# 2. Findings and "Data as of", calculated from the data
# ---------------------------------------------------------------------------
def long_date(value: str) -> str:
    """'2026-11-30 23:00' -> 'November 30, 2026' (Canadian English date style)."""
    day = pd.Timestamp(value)
    return f"{day:%B} {day.day}, {day.year}"


def build_text() -> dict:
    projects = load_projects()
    annual = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv")
    hourly = pd.read_csv(
        PROCESSED_DIR / "aeso_pool_price_hourly.csv", dtype={"hour_ending_label": str}
    )
    labels = year_labels(annual)
    first, last = annual.iloc[0], annual.iloc[-1]

    lt2 = projects[projects["procurement"].isin(["LT2e-1", "LT2c-1"])]
    lt2_mw = lt2["contract_capacity_mw"].sum()
    solar = lt2[lt2["technology"] == "Solar"]
    solar_mw = solar["contract_capacity_mw"].sum()
    lt2e = projects[projects["procurement"] == "LT2e-1"]
    storage = projects[projects["technology"] == "Battery Storage"]
    storage_first = weighted_price(storage[storage["procurement"] == "E-LT1"])
    storage_last = weighted_price(storage[storage["procurement"] == "LT2c-1"])

    hour = hourly["datetime"].str[11:13].astype(int)
    evening = hour.between(*EVENING_HOURS)
    year = hourly["date"].str[:4].astype(int)

    def evening_ratio(y: int) -> float:
        prices = hourly.loc[year == y, "pool_price_cad_mwh"]
        return prices[evening[year == y]].mean() / prices.mean()

    # The newest IESO results document used (dates from data/SOURCES.md, kept in the file names)
    ieso_latest = "2026-07-02"  # LT2c-1-20260702-Public-Result-Table-With-Individual-Prices.pdf
    assert ieso_latest.replace("-", "") in " ".join(projects["source_file"]), "check IESO date"

    y_first, y_last = labels[first["year"]], labels[last["year"]]
    zero_first, zero_last = first["hours_at_or_below_0"], last["hours_at_or_below_0"]
    high_first, high_last = first["hours_above_500"], last["hours_above_500"]
    evening_first, evening_last = evening_ratio(first["year"]), evening_ratio(last["year"])

    return {
        "as_of": (
            f"Data as of {long_date(last['last_hour'])} for Alberta prices and "
            f"{long_date(ieso_latest)} for the latest IESO results."
        ),
        "tiles": [
            (f"{lt2_mw:,.0f} MW", "selected in Ontario's LT2 Window 1 (2026)"),
            (f"${weighted_price(lt2e):,.2f}/MWh", "average LT2 energy contract price"),
            (
                f"−{1 - storage_last / storage_first:.0%}",
                "battery storage capacity price, LT2c-1 (2026) vs E-LT1 (2023)",
            ),
            (
                f"${first['avg_price_cad_mwh']:,.2f} → ${last['avg_price_cad_mwh']:,.2f}",
                f"Alberta average pool price ($/MWh), {y_first} to {y_last}",
            ),
        ],
        "findings": [
            f"Solar is {solar_mw / lt2_mw:.0%} of the capacity selected in LT2 Window 1 "
            f"({len(solar)} projects), and each solar project has at least "
            f"{solar['indigenous_participation_pct'].min():.0f}% Indigenous participation.",
            f"Battery storage capacity got cheaper in each procurement: "
            f"${storage_first:,.2f} (E-LT1) to ${storage_last:,.2f}/MW-business day (LT2c-1).",
            f"Alberta hours at a $0 price rose from {zero_first:,} in {y_first} to "
            f"{zero_last:,} in {y_last}, while hours above $500 fell from "
            f"{high_first:,} to {high_last:,}.",
            f"Prices fell while average demand rose, from {first['avg_ail_demand_mw']:,.0f} MW "
            f"in {y_first} to {last['avg_ail_demand_mw']:,.0f} MW in {y_last}.",
            f"Evening hours (beginning 17:00 to 20:00) were worth {evening_last:.1f} times "
            f"the average hour in {y_last}, up from {evening_first:.1f} in {y_first}.",
        ],
    }


# ---------------------------------------------------------------------------
# 3. The page
# ---------------------------------------------------------------------------


def checkbox(name: str, value: str, label: str, colour: str) -> str:
    return (
        f'<label><input type="checkbox" name="{name}" value="{html.escape(value)}" checked>'
        f'<span class="swatch" style="background:{colour}"></span>{html.escape(label)}</label>'
    )


def build_page() -> str:
    data = build_data()
    text = build_text()
    options = ['<option value="All">All procurements</option>'] + [
        f'<option value="{p}"{" selected" if p == "LT2e-1" else ""}>'
        f"{html.escape(PROCUREMENT_NAMES[p])}</option>"
        for p in PROCUREMENT_ORDER
    ]
    tech_boxes = [checkbox("technology", t, t, TECH_COLOURS[t]) for t in data["technologies"]]
    year_boxes = [
        checkbox("year", str(y), data["year_labels"][str(y)], YEAR_COLOURS[y])
        for y in data["years"]
    ]
    tiles = [
        f'<div class="tile"><div class="value">{html.escape(v)}</div>'
        f'<div class="label">{html.escape(label)}</div></div>'
        for v, label in text["tiles"]
    ]
    findings = [f"<li>{html.escape(f)}</li>" for f in text["findings"]]
    # "</" must not appear inside the JSON script block (it would end the block early)
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = TEMPLATE_PATH.read_text(encoding="utf-8")
    for token, value in {
        "__PLOTLY_JS__": PLOTLY_JS,
        "__AS_OF__": html.escape(text["as_of"]),
        "__REPO_URL__": REPO_URL,
        "__FRENCH_URL__": FRENCH_README_URL,
        "__TILES__": "".join(tiles),
        "__FINDINGS__": "".join(findings),
        "__PROCUREMENT_OPTIONS__": "".join(options),
        "__TECH_BOXES__": "".join(tech_boxes),
        "__YEAR_BOXES__": "".join(year_boxes),
        "__DATA__": data_json,
    }.items():
        page = page.replace(token, value)
    return page


def main(output_path: Path = OUTPUT_PATH) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n": same bytes on Windows, Mac and Linux
    output_path.write_text(build_page(), encoding="utf-8", newline="\n")
    # .nojekyll: GitHub Pages serves the files as they are (no Jekyll processing)
    (output_path.parent / ".nojekyll").write_text("", encoding="utf-8")
    size_kb = output_path.stat().st_size / 1024
    print(f"Dashboard written: {output_path} ({size_kb:,.0f} KB)")


if __name__ == "__main__":
    main()
