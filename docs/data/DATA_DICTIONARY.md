# Data Dictionary

Status: DATA-002 deliverables produced on 2026-12-19. Independent QA is pending. Raw data remains local, read-only, and Git-ignored.

## 1. Source and Scope

- Source: M5 Forecasting Accuracy files acquired under DATA-001 from public Zenodo record 12636070. Provenance, licensing caveat, and raw checksums are in [M5_PROVENANCE.md](M5_PROVENANCE.md).
- Selected store: `CA_1` (California), chosen by the metadata-only rule in `configs/data.json`. All ten stores have the full 3,049-item catalog, 7 departments, 3 categories, and price-table coverage for all 3,049 items; the rule therefore selects the lexicographically first eligible store. No sales outcome is used in store selection.
- Store history delivered to Parquet: `d_1`–`d_1941`, dates 2011-01-29 through 2016-05-22 (1,941 labelled days). The raw calendar also contains unlabeled future calendar days `d_1942`–`d_1969`, retained for forecast-date features.
- Final holdout: `d_1914`–`d_1941` (2016-04-25 through 2016-05-22), origin `d_1913`. Validation origins: `d_1801`, `d_1829`, `d_1857`, `d_1885`.
- ML catalogue: 140 series fixed by taking the top 20 items per department by units summed over `d_1`–`d_1801`, the first validation origin. Tie-break is `item_id` ascending. This uses no validation or holdout outcome.

## 2. Processed File Inventory

Paths are relative to `data/processed/m5/` (ignored by Git). Compression is Snappy; row group size is 1,000,000 rows.

| File | Rows | Bytes | SHA-256 |
|---|---:|---:|---|
| `calendar.parquet` | 1,969 | 51,116 | `68e8261e3c7904decb55b24681b7e64dd56458cf45e5523e18afda7d92324adb` |
| `series.parquet` | 3,049 | 58,158 | `dd61a2c1bd24ec8bd22afad1e554c30e5e7d9122ec5aabc206728e0866ec5681` |
| `sales_CA_1.parquet` | 5,918,109 | 12,343,101 | `7958b3537aeb0ad1dd45fc3d139354faa5dff76d94c7f5422b408317e4e52477` |
| `prices_CA_1.parquet` | 698,412 | 1,607,747 | `569df9a76d755463ae646151fdb6cf3616c6446a7c6aefc99c41ac1a4e36f382` |
| `ml_series.parquet` | 140 | 13,393 | `2c539146246793ec9dca309273099e61bffa489e32d96f072f6286a95c138133` |

The second pipeline run reproduced all five byte sizes and SHA-256 values exactly. `manifest.json` stores file hashes, subset configuration, check counts, peak memory, and elapsed time.

## 3. Table Schemas

### 3.1 `calendar.parquet`

| Column | Type | Meaning |
|---|---|---|
| `day_index` | int32 | M5 day number 1–1,969, primary key; contiguous with zero date gaps |
| `d` | string | Original M5 label `d_1`–`d_1969` |
| `date` | timestamp[ns] | Calendar date, 2011-01-29–2016-06-19 |
| `wm_yr_wk` | int32 | Walmart week identifier 11101–11621; joins to `prices` |
| `weekday` | string | Day name |
| `wday` | int32 | M5 weekday code, Saturday=1 through Friday=7 (not ISO Monday=0) |
| `month`, `year` | int32 | Calendar parts derived from and checked against date |
| `event_name_1`, `event_type_1`, `event_name_2`, `event_type_2` | string | Known calendar events; blank stored as empty string, not null |
| `snap_CA`, `snap_TX`, `snap_WI` | int32 | State SNAP day flag 0/1 |

Blank event fields are expected: 1,807 rows have no first event and 1,964 have no second event.

### 3.2 `series.parquet`

| Column | Type | Meaning |
|---|---|---|
| `series_id` | uint16 | Compact ID 0–3,048 in `CA_1`, sorted by `item_id` ascending |
| `series_key` | string | M5 base identifier with `_evaluation` suffix removed, for example `FOODS_1_001_CA_1` |
| `item_id` | string | Product identifier, unique within this store catalogue |
| `dept_id` | string | Department: `FOODS_1/2/3`, `HOBBIES_1/2`, `HOUSEHOLD_1/2` |
| `cat_id` | string | Category: `FOODS`, `HOBBIES`, `HOUSEHOLD` |
| `store_id` | string | Constant `CA_1` |
| `state_id` | string | Constant `CA` |

### 3.3 `sales_CA_1.parquet`

One row per selected-store series and labelled day (3,049 × 1,941 = 5,918,109 rows).

| Column | Type | Meaning / range |
|---|---|---|
| `series_id` | uint16 | Joins to `series.series_id` |
| `day_index` | uint16 | Joins to `calendar.day_index`, 1–1,941 |
| `sales` | uint16 | Recorded units sold, 0–648; 0 is a recorded observation and may combine no demand with stockout |

Rows are sorted by `day_index` then `series_id`. There are no nulls, negatives, duplicates, or non-integer values. Sum of units is 7,832,248; zero cells are 3,773,330 (63.76% across all 1,941 days including the holdout period). The pre-holdout EDA window has a slightly different zero share and is reported separately.

### 3.4 `prices_CA_1.parquet`

| Column | Type | Meaning / range |
|---|---|---|
| `series_id` | uint16 | Joins to selected-store series |
| `wm_yr_wk` | uint16 | Week identifier 11101–11621 (282 weeks) |
| `sell_price` | float32 | Observed weekly selling price; raw minimum $0.01, maximum $30.98, stored binary float32 |

Rows exist only for observed store-item-week combinations (698,412 of 859,818 possible series-weeks). Missing weeks are absent rows and are not imputed in storage. Prices are covariates only; no currency-level financial claim is made. Feature construction carries the last price observed at or before the origin week and never reads a later price week.

### 3.5 `ml_series.parquet`

| Column | Type | Meaning |
|---|---|---|
| `series_id`, `item_id`, `dept_id`, `cat_id`, `store_id`, `state_id` | as `series` | Frozen ML catalogue |
| `total_units_pre` | int64 | Units in `d_1`–`d_1801` |
| `zero_days_pre` | int64 | Zero-sales days in `d_1`–`d_1801` |
| `zero_share_pre` | float64 | `zero_days_pre / 1801` |
| `rank_in_department` | int64 | Rank 1–20 within department, descending total units then `item_id` ascending |
| `volume_rank_pre` | int32 | Rank 1–140 among selected series, descending total units then `item_id` |
| `volume_tier` | string | `high` (46), `medium` (47), `low` (47), based on the same pre-validation rank |
| `intermittency_segment` | string | `intermittent_ge_50pct_zero` (23) or `regular_lt_50pct_zero` (117), using pre-validation zero share |

The file contains exactly 20 items for each of 7 departments.

## 4. Derived Evaluation Fields

- **RMS(S)E scale:** for each series at origin T, the mean squared in-sample naive one-step error over days 2..T relative to day 1..T-1. Rows with zero or non-finite scale are excluded from RMSSE and counted as `rmsse_undefined_rows`.
- **Metrics:** MAE = mean absolute error; RMSE = root mean squared error; WAPE = sum absolute error / sum actual (null if actual sum is zero); bias = mean(forecast − actual); relative bias = sum(forecast − actual) / sum actual (null if actual sum is zero); RMSSE = root mean of squared error / per-series scale over defined rows.
- **Forecast horizons:** 7, 14, and 28 days are cumulative windows: horizon 7 scores steps 1–7, horizon 14 scores steps 1–14, and horizon 28 scores all steps 1–28. Exact-day diagnostics are also saved separately.
- **Volume tiers / intermittency:** fixed before the first validation origin; all-store baseline segments use all 3,049 series and ML comparison segments use the 140 selected series. They are different populations and are labelled by scope.

## 5. Raw-to-Processed Lineage

The raw five files are never edited. `data/raw/m5/*.csv` remain mode `-r--r--r--` and ignored. The validation run recomputes raw SHA-256, compares all 30,490 validation rows with the evaluation file, selects the store and subset, writes sorted typed Parquet, and reconciles every selected raw cell. Details and actual counts are in [VALIDATION_REPORT.md](VALIDATION_REPORT.md).

## 6. Privacy and Licensing

No personal or customer-level fields exist in M5. Raw and processed data stay local and uncommitted. Zenodo metadata declares CC BY 4.0 while original Kaggle competition rules remain a separate recorded caveat (non-commercial use, no redistribution to non-participants). Any public demo or derived-data publication needs the owner license review recorded as QA DATA-001 finding F-1; see [M5_PROVENANCE.md](M5_PROVENANCE.md).
