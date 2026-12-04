# Data Quality Report: IESO procurement results

Pipeline: `scripts/01_extract_ieso.py` (PDF → raw text tables) →
`scripts/02_clean_ieso.py` (raw → tidy CSVs) → `tests/test_ieso.py` (checks).
Sources: see `data/SOURCES.md`. All raw PDFs accessed 2026-12-04.

## 1. Rows per source

| Source PDF | Extracted table | Project rows | Reported totals read |
|---|---|---|---|
| LT2e-1 final results, 2026-04-09 (no prices) | `extracted/lt2e1_2026-04-09_raw.csv` | 14 | 3 |
| LT2e-1 final results with prices, 2026-05-08 | `extracted/lt2e1_2026-05-08_raw.csv` | 13 | 5 |
| LT2c-1 final results with prices, 2026-07-02 | `extracted/lt2c1_2026-07-02_raw.csv` | 3 | 2 |
| LT1 final results, 2026-04-17 | `extracted/lt1_2026-04-17_raw.csv` | 13 (10 storage + 3 non-storage) | 4 |
| LT2 Window 1 results overview (Apr 2026) | not extracted; headline figures typed into the tests (pages 5 and 10) | n/a | n/a |
| E-LT1 selected proponents (2023) | **not extracted** (see Limitations) | n/a | n/a |

Cleaned outputs:

| File | Rows | Content |
|---|---|---|
| `ieso_lt2_projects.csv` | 17 | 14 LT2e-1 energy projects + 3 LT2c-1 capacity projects |
| `ieso_lt1_projects.csv` | 13 | LT1 projects, for comparison |

## 2. Missing values (after cleaning)

| File | Column | Missing | Why (expected) |
|---|---|---|---|
| `ieso_lt2_projects.csv` | `expected_annual_production_mwh` | 3 | Capacity-stream contracts have no production figure |
| `ieso_lt2_projects.csv` | `price` | 1 | Gichigami Wind Project: no individual price published (see 4.1) |
| `ieso_lt1_projects.csv` | `indigenous_communities` | 4 | Projects listed as "No Indigenous Participation" (participation % = 0) |

All other columns are complete. `tests/test_ieso.py` checks this.

## 3. Cleaning decisions

| # | Issue found | Decision | Why |
|---|---|---|---|
| 1 | pdfplumber's default table finder finds **no tables**: the PDFs draw only horizontal rules, no vertical lines | Column edges are taken from the segments of the horizontal rules and passed to pdfplumber as explicit vertical lines | Robust to text wrapping inside cells; no hand-typed x-coordinates, so it adapts to each PDF's layout |
| 2 | Cell text wraps over several lines (e.g. "CarbonFree / Fort / Frances / Ltd.") | Lines joined with a space; **no space after a trailing hyphen** ("Sables-" + "Spanish Rivers" → "Sables-Spanish Rivers") | Restores the original text |
| 3 | Header row repeated on every page; tables split across pages | Rows whose first cell is "Proponent" are dropped; rows from all pages are combined | One continuous table per PDF |
| 4 | Totals rows inside the table, with labels split across cells ("Total Contr" + "act Capacity") | Dropped from project rows; totals are read **separately from the page text** into `reported_totals.csv` | Totals must not be counted as projects, but are kept to validate our sums |
| 5 | Footnote markers glued to labels ("Weighted Average Fixed Price**2**") | Trailing digit removed from labels | Clean labels for lookups |
| 6 | Numbers stored as text: `$98.75`, `28,504.60`, `1315.10` (with and without thousands separators), `50.00%` | `$`, `,`, `%` removed, then `pd.to_numeric(errors="raise")` | A value that is not a number stops the script instead of becoming blank |
| 7 | Proponent `1001285733 Ontario Inc.` wraps **inside the number** in the May table → `100128573 3 Ontario Inc.` | Corrected in `TEXT_CORRECTIONS` | Verified against the April table and the overview, which both print `1001285733 Ontario Inc.` |
| 8 | Technology wording differs: `Windpower` (Apr) vs `Wind` (May); `Storage`; `Natural Gas`; `Biogas` | Mapped to the standard list: Solar, Wind, Battery Storage, Gas, Hydro, Other. `Biogas` → `Other`. LT1 storage-category rows (no technology column) → `Battery Storage`. The raw label is kept in `energy_source_raw` | Consistent categories across documents; an unknown label stops the script |
| 9 | Indigenous participation cell mixes a % and community names ("50.00% Chippewas of ...") | Split into `indigenous_participation_pct` (number) and `indigenous_communities` (text); "No Indigenous Participation" → 0 % | One value per column |
| 10 | Zone spelled `South-West` in LT1, `Southwest` in LT2 | Standardised to `Southwest` | Same IESO zone; needed for grouping |
| 11 | Capacity column header differs: "Contract Capacity" (LT2e-1) vs "**Maximum** Contract Capacity" (LT2c-1, LT1) | Both stored as `contract_capacity_mw` (LT1 also keeps `nameplate_capacity_mw`) | Contracted MW is the comparable figure; IESO's own totals use it |
| 12 | Prices are in different units by stream | `price_unit` column: `$/MWh` (energy), `$/MW-business day` (capacity, LT1) | Prices from different streams must never be compared or averaged together |
| 13 | Two versions of the LT2e-1 table (Apr: 14 projects, no prices; May: 13 projects, with prices) | All 14 April projects kept; prices taken from the May table (matched on `project_name`); `listing_status` flags the project not in the May table | Keeps the full list behind the overview's headline figures while using the latest prices |
| 14 | Risk that IESO changed figures between the two versions | Script checks that proponent, MW and MWh are **identical** for all 13 projects in both tables; it stops if not | Passed: no differences |

## 4. Observations

### 4.1 Gichigami Wind Project is not in the May 2026 table
The April 9 table and the overview list 14 projects (1,315.10 MW; 3,020,156.91 MWh;
weighted average $87.80/MWh). The May 8 table with prices lists 13 (1,115.10 MW;
2,372,267.31 MWh; $88.84/MWh). The missing project is **Gichigami Wind Project**
(Gichigami Wind Limited Partnership, 200 MW, 647,889.60 MWh, Nipigon, Northwest zone).
The overview lists "May 7: Deadline for proponents to execute contracts", but **no
document in this project states why the project is absent: to verify.**

*Derived estimate (not in the dataset):* back-calculating from the overview's wind average
($89.33, 2 projects) and from the April overall average ($87.80) both imply a Gichigami
price of about **$84.0/MWh** ($83.97–84.02 given rounding). This is a calculation, not
a published figure.

### 4.2 How IESO weights its average prices (reproduced by the tests)
- **Energy stream:** weighted by **expected annual production (MWh)**. MWh-weighting gives
  $88.84 (matches); MW-weighting gives $88.14 (does not).
- **Capacity stream (LT2c-1) and LT1:** weighted by **contract MW** ($563.48 and
  $672.32 / $1,681.14 match; LT1 nameplate-weighting does not).

### 4.3 Other notes
- The LT2c-1 file is named `...20260702...`, but its page footer reads **July 13, 2026**.
- The overview covers the **Energy stream only**. Capacity totals are validated against the
  totals printed under the LT2c-1 table itself.

## 5. Tests (`tests/test_ieso.py`, 21 checks)
- Energy totals = overview: 14 projects, 1,315.10 MW, 3,020,156.91 MWh; Solar 12 / 915.10 MW /
  1.76 TWh; Wind 2 / 400.00 MW / 1.26 TWh (tolerance 0.01 MW/MWh, 0.005 TWh)
- May-table subset = its reported totals (1,115.10 MW; 2,372,267.31 MWh)
- Capacity = 640.00 MW; LT1 storage 1,883.15 / 1,784.22 MW, non-storage 435.99 / 410.69 MW
- Weighted average prices reproduced: $88.84, $86.71 (solar), $94.95 (wind), $563.48,
  $672.32, $1,681.14
- No duplicate projects; required columns complete; production present for all energy
  projects; price present exactly where published
- Technology values only from the allowed list; MW and prices positive; units match stream;
  participation between 0 and 100 %

## 6. Limitations
- **E-LT1 (2023) not extracted.** Its layout centres text vertically in cells and reports
  separate summer and winter capacity, so it needs a different method. The file is kept in
  `data/raw/ieso/` for a later extension.
- Individual prices exist only for projects in the final price tables; the April-only
  project has none.
- Matching April and May rows relies on identical project names; the script stops if a May
  project has no April match.
- Region is IESO's **zone** as printed; no geocoding was done.
