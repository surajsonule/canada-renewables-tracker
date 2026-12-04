# Data Quality Report: IESO procurement results

Pipeline: `scripts/01_extract_ieso.py` (PDF → raw text tables) →
`scripts/02_clean_ieso.py` (raw → tidy CSVs) → `tests/test_ieso.py` (36 checks).
Sources: see `data/SOURCES.md`. All raw PDFs accessed 2026-12-04.

## 1. Rows per source

| Source PDF | Extracted table | Project rows | Reported total lines |
|---|---|---|---|
| LT2e-1 final results, 2026-04-09 (no prices) | `extracted/lt2e1_2026-04-09_raw.csv` | 14 | 3 |
| LT2e-1 final results with prices, 2026-05-08 | `extracted/lt2e1_2026-05-08_raw.csv` | 13 | 5 |
| LT2c-1 final results with prices, 2026-07-02 | `extracted/lt2c1_2026-07-02_raw.csv` | 3 | 2 |
| LT1 final results, 2026-04-17 | `extracted/lt1_2026-04-17_raw.csv` | 13 (10 storage + 3 non-storage) | 4 |
| E-LT1 final results, 2023-09-18 | `extracted/elt1_2023-09-18_raw.csv` | 17 (7 storage cat. 1 + 8 storage cat. 2 + 2 non-storage) | 8 |
| LT2 Window 1 results overview (Apr 2026) | not extracted; headline figures typed into the tests (pages 5 and 10) | n/a | n/a |

Cleaned outputs (both files use the same names for the columns they share):

| File | Rows | Content |
|---|---|---|
| `ieso_lt2_projects.csv` | 17 | 14 LT2e-1 energy projects + 3 LT2c-1 capacity projects |
| `ieso_lt1_elt1_projects.csv` | 30 | 17 E-LT1 + 13 LT1 capacity projects, for comparison with LT2 |

## 2. Missing values (after cleaning)

| File | Column | Missing | Why (expected) |
|---|---|---|---|
| `ieso_lt2_projects.csv` | `expected_annual_production_mwh` | 3 | Capacity-stream contracts have no production figure |
| `ieso_lt2_projects.csv` | `price` | 1 | Gichigami Wind Project: no individual price published (see 4.1) |
| `ieso_lt1_elt1_projects.csv` | `summer_` / `winter_contract_capacity_mw` | 13 each | LT1 reports one "Maximum Contract Capacity", not seasonal figures |
| `ieso_lt1_elt1_projects.csv` | `storage_subcategory` | 15 | Only E-LT1 storage rows have Category 1/2 (all 13 LT1 rows + 2 E-LT1 non-storage rows are blank) |
| `ieso_lt1_elt1_projects.csv` | `indigenous_communities` | 12 | Projects listed as "No Indigenous Participation", 0 % (LT1: 4, E-LT1: 8) |

All other columns are complete. `tests/test_ieso.py` checks this.

## 3. Cleaning decisions

| # | Issue found | Decision | Why |
|---|---|---|---|
| 1 | pdfplumber's default table finder finds **no tables**: the PDFs draw only horizontal rules, no vertical lines | Column edges are taken from the segments of the horizontal rules and passed to pdfplumber as explicit vertical lines | Robust to text wrapping; no hand-typed x-coordinates, so it adapts to each PDF |
| 2 | One page can hold **two tables with different columns** (E-LT1 page 3: a summary row, then the non-storage table); totals rows have merged columns | Rules are grouped into **table regions** (consecutive rules with the same column edges); each region is read separately; the first rule of the next region is the bottom border of the last row | Each table is read with its own columns; the last row of a table is not lost. Re-extracting LT2/LT1 with this method gave **identical** results |
| 3 | Cell text wraps over several lines; E-LT1 centres text vertically | Whole cell = everything between two rules, so alignment does not matter. Lines joined with a space, **except after a word hyphen** ("Sables-" + "Spanish Rivers" → "Sables-Spanish Rivers"); a dash with a space before it is a separator ("Bruce -" + "Municipality of…" keeps the space) | Restores the original text |
| 4 | Header row repeated on every page; tables split across pages | Rows whose first cell is "Proponent" are dropped; rows from all pages are combined | One continuous table per PDF |
| 5 | Totals rows and sub-header rows ("Storage Category 1") inside the tables, with labels split across cells | Dropped from project rows; totals read **from the page text** into `reported_totals.csv` (up to 3 values per line, e.g. E-LT1 nameplate / summer / winter) | Totals must not be counted as projects, but are kept to validate our sums |
| 6 | Section headings ("Storage Category 1/2", "Non-Storage Category", LT1 "Storage Category Selected Proponents") | Each row gets the last heading printed **above it** (`section`, carried over page breaks); step 2 turns it into `category` (Storage / Non-Storage) and `storage_subcategory` (Category 1 / 2, E-LT1 only). The script checks that only non-storage rows have a technology column | Uses IESO's own categories rather than guessing |
| 7 | Footnote markers glued to labels ("Weighted Average Fixed Price**2**") | Trailing digit removed from labels. ("Goreway (Battery) LP**1**" was checked: same font size and baseline as the letters, so part of the name, kept) | Clean labels without damaging names |
| 8 | Numbers stored as text: `$98.75`, `28,504.60`, `1315.10`, `4.999`, `300`, `50.00%` | `$`, `,`, `%` removed, then `pd.to_numeric(errors="raise")` | A value that is not a number stops the script instead of becoming blank |
| 9 | Proponent `1001285733 Ontario Inc.` wraps **inside the number** in the May table → `100128573 3 Ontario Inc.` | Corrected in `TEXT_CORRECTIONS` | Verified against the April table and the overview, which both print `1001285733 Ontario Inc.` |
| 10 | Technology wording differs: `Windpower` (Apr) vs `Wind` (May); `Storage`; `Natural Gas`; `Biogas`; LT1/E-LT1 storage rows have no technology column | Mapped to the standard list (Solar, Wind, Battery Storage, Gas, Hydro, Other). `Biogas` → `Other`; storage → `Battery Storage` (see 4.4). Raw label kept in `energy_source_raw` | Consistent categories; an unknown label stops the script |
| 11 | Indigenous participation cell mixes a % and community names | Split into `indigenous_participation_pct` and `indigenous_communities`; "No Indigenous Participation" → 0 % | One value per column |
| 12 | E-LT1 combines zone and municipality ("Southwest – Haldimand County") | Split into `zone` and `municipality` on a dash **with spaces around it** | Same columns as LT1/LT2; "Arran–Elderslie" stays whole |
| 13 | Zone `South-West` (LT1) vs `Southwest` (LT2, E-LT1); municipality `Arran–Elderslie` (en dash, E-LT1) vs `Arran-Elderslie` (LT1) | Standardised to `Southwest` and `Arran-Elderslie` | Same place; needed for grouping |
| 14 | Capacity column differs: "Contract Capacity" (LT2e-1), "**Maximum** Contract Capacity" (LT2c-1, LT1), **summer and winter** contract capacity (E-LT1) | All stored as `contract_capacity_mw`. For E-LT1 = the **higher** of summer and winter (equal for storage; winter for both gas plants). Seasonal and nameplate columns kept | Comparable "maximum contract capacity"; it is also the weight that reproduces IESO's E-LT1 average prices (winter-weighting gives $1,093.22, summer-weighting $1,100.00) |
| 15 | Prices are in different units by stream | `price_unit`: `$/MWh` (LT2 energy), `$/MW-business day` (LT2 capacity, LT1, E-LT1) | Prices in different units must never be compared or averaged together |
| 16 | Two versions of the LT2e-1 table (Apr: 14 projects, no prices; May: 13, with prices) | All 14 April projects kept; prices from the May table (matched on `project_name`); `listing_status` flags the project not in May | Keeps the full list behind the overview's headline figures while using the latest prices |
| 17 | Risk that IESO changed figures between the two LT2e-1 versions | Script checks proponent, MW and MWh are **identical** for the 13 shared projects; it stops if not | Passed: no differences |

## 4. Observations

### 4.1 Gichigami Wind Project is not in the May 2026 table
The April 9 table and the overview list 14 projects (1,315.10 MW; 3,020,156.91 MWh;
weighted average $87.80/MWh). The May 8 table with prices lists 13 (1,115.10 MW;
2,372,267.31 MWh; $88.84/MWh). The missing project is **Gichigami Wind Project**
(Gichigami Wind Limited Partnership, 200 MW, 647,889.60 MWh, Nipigon, Northwest zone).
The overview lists "May 7: Deadline for proponents to execute contracts".

**Update (2026-12-05):** IESO's *LT2 RFP Window 2 Community Engagement* presentation
(July 8, 2026, slide 13) states: "One Selected Proponent under the LT2(e-1) did not execute
their awarded Contract. As a result, the procurement target was not achieved by
approximately 628 GWh" (contracted 2.37 TWh vs a 3.0 TWh target). IESO does not name the
proponent, but Gichigami is the only project missing from the May table, and
3.0 TWh − 2,372,267.31 MWh = 0.628 TWh matches. So Gichigami is **very likely** the
project that did not sign (inference, not an IESO statement). The IESO will add the
shortfall to the Window 2 energy target.

*Derived estimate (not in the dataset):* back-calculating from the overview's wind average
($89.33, 2 projects) and from the April overall average ($87.80) both imply a Gichigami
price of about **$84.0/MWh** ($83.97–84.02 given rounding). This is a calculation, not
a published figure.

### 4.2 How IESO weights its average prices (reproduced by the tests)
- **LT2 energy stream:** weighted by **expected annual production (MWh)**: $88.84 matches;
  MW-weighting gives $88.14.
- **Capacity procurements (LT2c-1, LT1, E-LT1):** weighted by **contract MW**: $563.48;
  $672.32 / $1,681.14; $836.77 / $1,111.06 / $881.09 / $1,093.22 all match. (LT1 nameplate
  weighting and E-LT1 summer weighting do not.)

### 4.3 Storage capacity prices across procurements ($/MW-business day, MW-weighted)
E-LT1 storage (2023): **$881.09** → LT1 storage: **$672.32** → LT2c-1: **$563.48**.
Same unit and the same weighting method, so the figures are comparable; contract terms and
requirements differ between RFPs.

### 4.4 Storage technology is assumed to be batteries
IESO's storage tables do not name the storage technology. Every LT2c-1 and LT1 storage
project and most E-LT1 storage projects have "Battery" or "BESS" in their name; three E-LT1
Category 2 projects (**SFF 06, 903, OZ-1**, 4.74 MW each) do not. All are classified as
`Battery Storage`: **assumption, to verify.**

### 4.5 E-LT1 storage categories
Per the E-LT1 RFP footnote, storage proposals at or above the **$1,000/MW-business day**
threshold were assigned to Category 2, which could submit a revised price. All Category 1
prices are below $1,000 (tested). Two Category 2 projects show listed prices below $1,000
(Almonte BESS $969.00) or close to it (Goreway BESS $1,007.00); the footnote's
revised-price step is consistent with this, but the documents do not show the original
prices.

### 4.6 Other notes
- The LT2c-1 file is named `...20260702...`, but its page footer reads **July 13, 2026**.
- The overview covers the **LT2 Energy stream only**. Capacity totals are validated against
  the totals printed under each table itself.
- E-LT1 lists **Walker BESS 4 Limited Partnership** as proponent of four projects (Walker
  BESS 4, 5, 6 and Almonte BESS), as printed.

## 5. Tests (`tests/test_ieso.py`, 36 checks)
- **LT2 totals = overview:** 14 projects, 1,315.10 MW, 3,020,156.91 MWh; Solar 12 / 915.10 MW /
  1.76 TWh; Wind 2 / 400.00 MW / 1.26 TWh. May-table subset = its totals (1,115.10 MW;
  2,372,267.31 MWh). Capacity = 640.00 MW
- **LT1 totals:** storage 1,883.15 / 1,784.22 MW, non-storage 435.99 / 410.69 MW
  (nameplate / contract)
- **E-LT1 totals:** Category 1, Category 2, storage total, non-storage total; each on
  nameplate, summer and winter MW
- **All 10 published weighted average prices reproduced** (LT2e-1 ×3, LT2c-1 ×1, LT1 ×2,
  E-LT1 ×4), plus the E-LT1 winter-vs-summer check
- **Rules:** no duplicates; required columns complete; production for all energy projects;
  price present exactly where published; technology from the allowed list; MW and prices
  positive; contract ≤ nameplate; units match stream; participation 0–100 %
- **Structure:** storage categories = battery technology; seasonal capacity and storage
  subcategory only for E-LT1; E-LT1 Category 1 prices below the $1,000 threshold;
  project counts per procurement (14 / 3 / 13 / 17)

## 6. Limitations
- Individual prices exist only for projects in the final price tables; the April-only LT2e-1
  project has none.
- Matching April and May LT2e-1 rows relies on identical project names; the script stops if a
  May project has no April match.
- Storage technology is assumed (see 4.4). Region is IESO's **zone** as printed; no geocoding.
- LT1, E-LT1 and LT2 have different contract terms and eligibility rules, so price
  comparisons show the direction of results, not like-for-like contract values.
