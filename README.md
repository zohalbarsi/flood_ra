# flood_ra

Merge of infoUSA (Data Axle) Consumer household records, 2007-2025, with
Hurricane Florence (2018) flood exposure by census tract, block group and block.

## How code and data are split

- **Code** lives in this git repo. Write and edit it anywhere, then push.
- **Data** stays on the server and is never committed (`.gitignore` blocks
  csv/dta/parquet/etc.). Scripts find it through `config/paths.yaml`, a
  file on each machine that git does not track.
- **Project choices** (which raw files, states, columns, merge keys) live in
  `config/settings.yaml`, which *is* tracked, so every result can be traced
  to the settings that produced it.
- The pipeline **runs on the remote desktop**, next to the data:
  `git pull` brings in the latest code, then `python run_all.py`.

## One-time setup on the remote desktop

Needs Python 3.9+ (`python3 --version`; on a cluster you may need
`module load python` first). Data paths are already filled in for this server
in `config/paths.example.yaml`:

| data | server folder |
|---|---|
| infoUSA raw | `/home/z/zebarsi/Desktop/project/InfoUSA/rawdata` |
| flood exposure | `/home/z/zebarsi/Desktop/RA/flood_exposure` |
| pipeline output | `/home/z/zebarsi/Desktop/RA/flood_ra_derived` |

```bash
cd ~/Desktop/RA
git clone https://github.com/zohalbarsi/flood_ra.git
cd flood_ra
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp config/paths.example.yaml config/paths.yaml   # edit if a path above is wrong
python scripts/00_inspect_raw.py                  # writes output/logs/data_inventory.md
git add output/logs/data_inventory.md && git commit -m "Add data inventory" && git push
```

If the repo is private, git asks for a GitHub login: use a personal access
token as the password, or set up an SSH key. If the server cannot reach
GitHub at all, copy the code over by zip/shared drive and send back the
inventory file the same way.

Each later session: `source .venv/bin/activate && git pull && python run_all.py`.
When a pull changes `requirements.txt`, run `pip install -r requirements.txt` first.

## Pipeline

| step | script | output (under `derived` on the server) | log (safe to commit) |
|---|---|---|---|
| 00 | `00_inspect_raw.py` | none | `data_inventory.md`: files and columns |
| 01 | `01_infousa_to_parquet.py` | `infousa_parquet/infousa_<year>[_alt].parquet` | `infousa_conversion.txt` |
| 02 | `02_flood_clean.py` | `flood_clean/flood_{tract,bg,block}.parquet`, `block_polygons.parquet` | `flood_clean.md` |
| 03 | `03_assign_blocks.py` | `geo/point_blocks.parquet` | `block_assignment.md` |
| 04 | `04_merge.py` | `merged/infousa_flood_<year>.parquet` | `merge_report.md` |
| 05 | `05_describe_sample.py` | none | `sample_report.md` |
| 06 | `06_demographics.py` | `demographics/` (tract shares) | `demographics.md`, `output/figures/`, `output/tables/` |
| 07 | `07_national_follow.py` | `panel/national/infousa_<year>.parquet`, `panel/ids_*.parquet` | `national_follow.txt` |
| 08 | `08_panel.py` | `panel/panel_<year>.parquet`, `panel/households.parquet`, `panel/links.parquet` | `panel_report.md`, `panel_trends.png`, `panel_*.csv` |

- **01** reads each yearly `.csv.gz` in place, keeps family records whose address
  state is a study state (`study_states` in settings.yaml), keeps all
  columns, names included (`drop_columns` can drop some), as text so codes
  keep leading zeros. It
  converts several files at once, checks each with `gzip -t` (a truncated
  file fails instead of becoming a partial year), and counts rejected rows by
  error type. Each converted file records the settings it was made with;
  re-runs skip files whose settings still match and redo the rest.
- **02** builds zero-padded GEOIDs for each flood file and prefixes the flood
  measures by level (`tract_pct_flooded_gfd`, `bg_pct_flooded_gfd`, ...).
  It also turns the block `.geojson` into outlines in WGS84
  longitude/latitude, whatever coordinate system the file uses.
- **03** places each family record in a 2010 census block: infoUSA has no
  block code, so it finds the block outline containing the record's
  coordinates (point in polygon, once per distinct coordinate across all
  years). Its report checks the blocks against the households' tract and
  block-group codes, by geocode level.
- **04** gives each record a county, tract and block group, then left-joins
  the tract, block-group and block flood measures. Added columns:
  - `county_fips`: the county code. If that is unknown, the Census 2000
    county code (files up to 2017), else the county of the record's block if
    it is in the record's state.
  - `tract_geoid`: from the code. It comes from the block only if the code
    is unknown, the geocode is level `P` and the block is not in another
    county (or state). `bg_geoid`: from the code, else from a level-`P`
    block that lies in the record's tract.
  - `*_source`: which of these each value came from.
  - `block_geoid`: the block containing the coordinates. Block measures are
    joined only if that block lies in the record's county.
  - `block_exposure_ok`: the block measures are joined and the geocode is
    level `P`.
  - `*_xy`: the county, tract and block group taken from the coordinates
    alone, for checks. Also numeric `latitude`/`longitude`, `level_p` and
    `block_in_county`.
  - `in_flood_counties`, plus `in_flood_counties_code` and
    `in_flood_counties_xy` (codes only, coordinates only). Outside the flood
    counties the flood measures are missing, not zero.

  The step 04 report compares these rules year by year.
- **05** describes the family records to guide sample restrictions:
  version comparison, families per address, year-to-year continuity,
  record-status flags, geocode precision, record recency and code formats.

- **06** compares infoUSA households (primary families) in NC and SC, year
  by year, with Census ACS state estimates. It covers owners vs renters,
  children, income, home value and the race/ethnicity of the first person
  (owner share plotted with the unknown codes 4-6 counted as renters, as in
  the Duke DPRC report; wealth has no Census benchmark, so it is only in the
  CSV table), and draws tract maps of race and homeownership next to ACS
  2015-2019. It downloads the Census tables once and keeps them in
  `benchmarks/` (public data). Ethnicity codes get their Data Axle group
  from the code table `config/ethnicity_codes.csv` (168 codes, every code in
  the NC/SC files) and a category from the classification in
  `src/flood_ra/ethnicity.py`: White, Ethnic White, Black American, Other
  Black, Hispanic, East Asian, South Asian, Pacific, MENA, American Indian,
  Other. Unknown codes (00, ZZ, blank) are left out of the race shares.

- **07** and **08** build a household panel: every FAMILYID that is a
  primary family in NC or SC in at least one year from `first_year`
  (2011, the first MIGRATE year) to `last_year`, followed in every year it
  appears anywhere in the US.
  - **07** reads each year's national file once (slow, like step 01) and
    keeps the panel's records outside NC/SC: the same FAMILYID, or any adult
    (`IndividualID_1-5`) ever listed in a panel household. It keeps the
    same variables as in NC/SC, not only the address. Finished years are
    skipped when it runs again.
  - **08** makes one row per household (`hhid`) and year: where it lives
    (state, county, tract), whether it moved since the year before or
    left/entered NC/SC, tenure, income, wealth and its within-year rank,
    home value, children, head's age, race/ethnicity, marital status,
    length of residence and listed adults. When a FAMILYID disappears, its
    adults are looked up the next year: if they all turn up under one new
    FAMILYID that holds no one else, it continues the household (same
    `hhid`); a split, a move into another household or no trace ends the
    path (`links.parquet` records which). `households.parquet` adds each
    household's 2017 (pre-Florence) address and its flood exposure from
    step 04. The report follows the households living in NC/SC in 2017,
    back to 2011 and forward to 2024, next to the cross-section. Step 08
    works one year at a time and keeps only two years of work files, so it
    needs little disk beyond the panel itself.
  - Read the panel years together, e.g.
    `duckdb.sql("SELECT * FROM read_parquet('<derived>/panel/panel_*.parquet')")`.

- **MIGRATE** (`scripts/inspect/migrate_explore.py`, not a pipeline step):
  explores the MIGRATE block-group migration flows for NC and SC, 2011-2019
  (Agostini, Young, Fitzpatrick, Garg and Pierson, "Inferring fine-grained
  migration patterns across the United States", NBER Working Paper 34263,
  2025, arXiv:2503.20989; data from migrate.tech.cornell.edu). Set
  `migrate_raw` in `config/paths.yaml` or give the folder as an argument.
  It reports moves in, out and within each state by year, the top states of
  origin and destination, county and block-group totals, and (report only)
  the share of people leaving their county from flooded vs other block
  groups (`migrate_report.md`, `migrate_flows.png` with the general flows,
  `output/tables/migrate_*.csv`).
  MIGRATE fits its state-to-state flows to Census totals, so its new
  information is below the state level. The file for year t is read as
  moves from year t-1 to t; check this against the MIGRATE documentation.

- **MIGRATE maps** (`scripts/inspect/migrate_maps.py`, run after
  `migrate_explore.py`): tract maps of NC and SC (share who move each year;
  moves in from and out to other counties or states per 100 residents,
  2011-2019 pooled) and US maps of where people moving to and from NC and SC
  come from and go to (`migrate_map_tracts.png`, `migrate_map_states.png`).
- **ID check** (`scripts/inspect/id_churn_check.py`, not a pipeline step):
  do households whose FAMILYID disappears turn up the next year under new
  IDs? Looks up their adults in the next year's NC/SC file by first name,
  last name and birth year (unique matches only), with a baseline from
  households that kept their FAMILYID (`id_churn_check.md`).
- **2017 cohort** (`scripts/inspect/cohort_panel.py [base year]`, run after
  step 08): the households that are a primary family in NC or SC in 2017,
  followed to 2024 as a fixed group. Household file (server only):
  `derived/panel/cohort_2017.parquet`, one row per household and year with
  where it is (NC/SC, other state, missing, gone for good), its tenure,
  income, children, head's age and race that year, and the same in 2017.
  Counts and shares: `cohort_2017.md`, `output/tables/cohort_2017_*.csv`,
  `output/figures/cohort_2017.png`.
- **Births vs ACS** (`scripts/inspect/fertility_check.py`, run after step
  08): infoUSA has no births, so new children are the rise in households'
  children counts from one year to the next (households in the panel both
  years). Table by state and year: households, women 15-50 listed in them,
  new children, new children per 1,000 women 15-50, and the ACS rate
  (B13002) (`fertility_check.md`, `output/tables/fertility_by_year.csv`).
- **Flooding and migration** (`scripts/inspect/flood_migration.py`, run after
  step 08): summary statistics for the 34 NC flood counties. Each block
  group is not flooded, light or heavy for each of the four flood measures
  (`src/flood_ra/flood.py`, the rule of `migrate_explore.py`); the
  comparison is the non-flooded block groups of the same counties, and 2019
  is the first year after the flood. Tables:
  - who exits the 2017 cohort: the exit rate of each type of household
    in flooded minus comparison areas;
  - the same over three years before the flood (2014 households, not
    found in 2017) and after it (2017 to 2020), and the change;
  - where the 2017 households are by flood group;
  - year-to-year moves out of the block group, infoUSA next to MIGRATE,
    and heavily flooded vs non-flooded by year, as a difference and as a
    ratio;
  - the same moves by income quartile;
  - in-movers and their income percentile.

  Writes `flood_migration.md`, `output/tables/flood_*.csv`,
  `output/figures/flood_moves.png` and `flood_gaps.png`.
- **Flood maps** (`scripts/inspect/flood_maps.py`, run after step 02): NC
  block groups under each of the four flood measures (not flooded, light,
  heavy) and an overlay of how many maps call each block group heavily
  flooded. Outlines from the flood file (`bg_polygons` in settings.yaml)
  and Census 2010 counties (`flood_maps.md`, `output/figures/flood_maps.png`).
- **Key tables PDF** (`scripts/inspect/flood_tables_pdf.py`): seven tables of
  the flood summaries' main results, built from the committed
  `output/tables/flood_*.csv`, so it runs anywhere (needs reportlab):
  `output/reports/flood_key_tables.pdf`.

Logs are written to `output/logs/`. Step 01 is the slow one (19 years plus 2
alternate versions, about 275 GB compressed): expect several hours. Run it in
the background so a closed window doesn't stop it:

```bash
nohup python run_all.py 01 > ~/flood_ra_run.log 2>&1 &
tail -f ~/flood_ra_run.log          # watch progress; Ctrl-C stops watching only
```

If it stops, run the same command again: finished years are skipped.
`parallel_files` in `config/paths.yaml` sets how many files run at once
(default 4).

Read the merged years together, e.g. in Python
`duckdb.sql("SELECT * FROM read_parquet('<derived>/merged/*.parquet', union_by_name=true)")`
or in R `arrow::open_dataset("<derived>/merged", unify_schemas = TRUE)`.

Raw inputs are read-only: the pipeline never writes into `infousa_raw` or
`flood_exposure`.

## Decisions so far (config/settings.yaml)

- **Years: 2007-2024** (`last_year`); the demographic trends (step 06) and
  the household panel (steps 07-08) start in 2011 (`first_year`, the first
  MIGRATE year). The 2025 file is converted but left
  out of every step from 03 on, because Data Axle rebuilt it: 21% more
  records (about 560,000 new primary families at new addresses), owner codes
  moved into unknown (NC owner share down 12 points while ACS is flat), and
  new wealth and income models (median income down 10% while ACS rises 5%).
- **Unit: family records.** Every row of the converted and merged files is
  one family record (one `FAMILYID` in one year): primary families and
  subfamilies alike. `PRIMARY_FAMILY_IND = 1` keeps one row per household
  (`LOCATIONID`); no household filter is applied yet.
- **Study area: North and South Carolina.** The flood data cover 34 NC
  counties only (about 37-38% of NC family records are in them). SC records are
  kept as a comparison group and so that families moving between NC and SC
  are followed; they have no flood measures (`in_flood_counties` is false).
- **Merge key: `GE_ALS_*_2010` columns**, the Census 2010 geography in the
  data dictionary. Their valid tract and block-group codes all match the
  flood data.
  - Tract `000000` and county `000` mean unknown and are treated as missing.
  - The county is read from its own code, not from the tract, so a record
    with an unknown tract keeps its county.
  - `GE_CENSUS_COUNTY`, `GE_CENSUS_TRACT` and `GE_CENSUS_BG` are Census 2000
    geography (about 46% tract match in 2007-2017). The tract and BG columns
    are empty from 2018 (in 2025 the tract column holds other content). The
    county column copies the 2010 code in 2018, disagrees with it in 2019, is
    empty in 2020-2024 and holds other content in 2025, so it is a fallback
    only up to 2017.
- **Block level: built** from household coordinates (no block code in
  infoUSA). 99.7-99.9% of family records in the flood counties fall in a block.
  For geocode level `P` the block lies in the household's census tract
  99-100% of the time.
- **2023: `alt/` version**: the same families as main, identical on every
  shared column, plus title, age and gender. **2024: main**: both versions
  have the same families, but `alt/` has no ages, a coarser ethnicity coding,
  and different gender, latitude and person IDs.

## Open questions

- **Sample definition.** The file has more records than NC has households
  (4.4M in 2007, 7.8M in 2025). Per the data dictionary, `LOCATIONID` links a
  primary family with its subfamilies, so a `LOCATIONID` is a household and
  `PRIMARY_FAMILY_IND = 1` marks its primary family. Primary families track
  Census / ACS household counts within about +-4% in most years in both
  states (NC 2010: 3.77M vs 3.75M; SC 2020: 2.03M vs 2.05M), with larger
  gaps in 2007 and 2013 (NC +6.5%), 2010 (SC -7.6%) and 2023 (NC -8%, SC
  -11%). They exceed distinct `LOCATIONID`s by 0.6-4.4% a year, so "one per
  address" is approximate. Against Census adults (18+), adults in primary
  families are 11% (NC) and 24% (SC) short in 2010, but within 2% in 2020.
  Adults per primary family rise from 1.71 to 1.90 in NC over that decade.
  So subfamilies fill a shortfall early and add excess records later. The
  Census count includes group quarters, so the household benchmark is a few
  percent lower. The subfamilies grow from 13% to 38% of records
  (NC and SC), far above Census subfamily rates;
  `sample_report.md` checks whether their adults are also listed in the
  primary family. Candidates to drop for location-based exposure:
  `VACANT = 1`, `USPSNOSTATS = 1`, PO boxes (`ADDRESSTYPE = P`), nursing and
  retirement homes (`LOCATION_TYPE` N, R) and coarse geocodes
  (`GE_CENSUS_LEVEL_2010` other than `P`; the dictionary gives no codes for
  this field).
- **Movers and attrition.** Of each year's primary families (NC and SC),
  81-90% appear the next year under the same FAMILYID (5-7% at a new
  address) and 10-19% do not, more than out-of-state moves explain. Only
  3-5% of the missing families' first person reappears under another
  FAMILYID, and the files hold no inactive (I) or moved-out (M) records, so
  most of the loss is records leaving the file: "not found" should not be
  read as "moved away". Adding SC barely changed these shares; at most 2-3%
  of NC primary families a year are recovered by following moves into SC.
- **Baseline year.** Florence hit in September 2018; whether the 2018 file
  shows pre- or post-storm addresses depends on when it was compiled.
- **Geocode precision for the block merge.** A household's block is only as
  good as its coordinates.
  - For levels other than `P` (10-20% of records), the block agrees with the
    tract code only 72-83% of the time in 2007-2019.
  - From 2020 the agreement is 97-99%, probably because codes and
    coordinates come from the same, possibly coarse, geocode.
  - Use block exposure only where `block_exposure_ok`. For other records,
    prefer tract or block-group exposure, or drop them.

## Data breaks to model (year effects, ideally by state)

- **2013 and 2025:** records jump (+13% and +21%), mostly subfamilies
  (+47%, +50%); the 2013 level persists. 2025 also triples the unknown
  owner/renter codes (4-6: 15% to 27%) and fills the 2000-geography columns
  with other content.
- **2023:** records dip (NC -9%, SC -6%) and recover in 2024; 2022->23 has
  the highest attrition. Both 2023 versions agree, so it is in the vendor file.
- **2007-2014: unknown tracts.** About 600,000-690,000 records a year have
  tract `000000` but a known county. The first merge took the county from
  the tract, so these records (about 150,000 a year in the flood counties)
  were left out of the flood counties. Fixed in step 04: the county now
  comes from its own code. Where the geocode is level `P`, the tract is
  filled from the record's block. `merge_report.md` counts both.
- **2018-2020:** the geocode-level coding and the coordinate format switch to
  a new scheme in 2018, back in 2019, and again from 2020, around the storm.
- **Flags:** `HOUSEHOLDSTATUS` is blank in 2007-2010, `VACANT` in 2007-2008,
  `USPSNOSTATS` in 2007-2009; `VACANT = 1` falls from 1.3% to 0.1% in 2015.
- NC and SC records move in opposite directions in 5 of 18 years.
- **Ethnicity codes, 2018:** code `LR` (about 6% of NC and 7% of SC
  households, the main Black code) is replaced by `Q6`-`Q9`. All of them
  count as Black American, so the series is smooth across 2018. With LR as
  Other Black instead, Black American would jump from 3.1% to 9.5% in NC in 2018.
- **Children, 2012 and 2016:** the share of households with children steps up
  from 10% to 20% (2012) and to 30% (2016). It matches ACS (28-31%) only in
  2016-2023 and falls again in 2024-2025.
- **Income and wealth models:** `FIND_DIV_1000` is close to ACS median income
  up to 2013. It drops in 2014 and is 15-20% below ACS from 2016.
  `WEALTH_FINDER_SCORE` changes scale in 2010, 2014 and 2025 (median $2.7M,
  $1.8M, $1.3M, then $5.2M), so it is not comparable in dollars across those
  breaks. Use it as a within-year rank only.
- **Home value:** tracks ACS until about 2016, then falls behind: owner
  median $220k vs ACS $333k in NC 2024.

## Codebook notes (Data Axle data dictionary)

- `HEAD_HH_AGE_CODE`: A <25, B 25-29, ... I 60-64, **J 65+ (inferred)**,
  K 65-69, L 70-74, M 75+ (reported). J is an age band, not a missing code.
- `OWNER_RENTER_STATUS`: 9 reported owner, 7-8 likely owner, **4-6 unknown**,
  1-3 likely renter, 0 reported renter. `MARITAL_STATUS`: 0 reported single,
  1 inferred single, 2-4 modeled single, 5-6 modeled married, 7-8 inferred
  married, 9 reported married.
- `WEALTH_FINDER_SCORE` (0-9999), `FIND_DIV_1000` (income, 5-500),
  `PPI_DIV_1000` and `ESTMTD_HOME_VAL_DIV_1000` (5-9999) are in **$
  thousands**, top-coded. Home value is chosen per `LOCATIONID` and copied to
  every family there.
- `HOUSEHOLDSTATUS`: F fulfillment, S current but not fulfilled, I inactive,
  M moved out. The files hold only F and S, so all records are current.
  `DOWNGRADE_REASON_CODE` non-blank = suppressed (not mailable).
- `LOCATION_TYPE`: S single-family, M multi-family, T trailer, N nursing
  home, R retirement home, U undefined. `ADDRESSTYPE`: S house number and
  street, P PO box, R route and box, D route only, F street only, G general
  delivery.
- `RECENCY_DATE`: last confirmation at this address (YYYYMM).
  `LENGTH_OF_RESIDENCE`: years at the current address, which can flag recent
  movers.

## Licensing

infoUSA / Data Axle data is licensed. Commit only code and aggregate logs
(schemas, counts, match rates), never record-level rows. The converted and
merged files keep names and addresses; they stay on the server.
