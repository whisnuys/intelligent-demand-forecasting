# DATA-002 - Validate and Preprocess M5 to Parquet Subset

## Task Overview

- Task ID: DATA-002
- Task title: Validate and preprocess M5 into a fixed Parquet subset
- Assigned agent: Executioner Portfolio
- Reviewer: QA / Reviewer Portfolio
- Status: Completed
- Objective: Turn immutable raw M5 files into validated, documented, memory-efficient typed Parquet for the fixed MVP subset and measure row counts, sizes, timing, peak memory, reproducibility.
- Dependencies: DATA-001 (QA PASS recorded).

## Problem and Context

The raw M5 data is 450.47 MB of CSV across ten stores and 30,490 series. Processing everything would be wasteful and still require fixing a subset before modelling. Validation must catch schema/date/identifier/duplicate/missing/value issues, reconcile raw to processed cells, and select store/products without using validation/holdout outcomes. DATA-001 QA also requested an automated full cross-file check (58 million cells) to close the 1% sample gap.

## Relevant Concepts

Wide CSV versus long tidy table, typed integer/float columns, Snappy Parquet, dictionary/reference dimension tables, immutable raw data, structural missing price weeks versus missing values, zero sales versus missing records, subset bias, checksums, peak RSS, deterministic Parquet bytes/reproducibility.

## Technical Approach

- Selected: `CA_1` chosen by metadata-only rule (all stores have full catalog/categories/departments/price item coverage; alphabetical tie-break). All 3,049 store series retained in Parquet. ML catalogue fixed as top 20 items per department by units only in `d_1`–`d_1801` (140 series). Deliver labelled `d_1`–`d_1941` in compact long sales table joined to `series`/`calendar`.
- Alternatives: all ten stores (unnecessary for MVP and heavier), one or two stores chosen by highest sales (selection leakage/bias risk), CSV processed output (inefficient), monthly partitions (more files for modest 12 MB table; single store file with row groups is simpler).
- Stores selected by metadata only; product selection uses pre-first-validation volume; holdout not used.
- Trade-off: fast-moving-per-dept subset is not representative of long-tail series; all-store baseline scope is kept to expose this.

## Implementation Details

- Files created: `src/demand_forecasting/data/validate.py`, `data/preprocess.py`, `data/access.py`, `scripts/run_data_pipeline.py`, `configs/data.json`, `configs/backtest.json`, tests `test_data_validation.py`, `docs/data/DATA_DICTIONARY.md`, `docs/data/VALIDATION_REPORT.md`, `docs/learning/DATA_PIPELINE_LEARNING.md`, this report. Processed local files under `data/processed/m5/` ignored: `calendar.parquet`, `series.parquet`, `sales_CA_1.parquet`, `prices_CA_1.parquet`, `ml_series.parquet`, `manifest.json`; report `reports/metrics/data_validation.json`.
- Key code: `check_raw_integrity`, `cross_check_sales_files` streaming 512-row chunks, `choose_store`, `read_store_wide` 1,024-row chunks, `melt_store_sales`, `select_ml_series`, `check_long_sales`, `check_prices`, `check_reconciliation`, `_write_parquet`.
- Configuration changes: `configs/data.json` provenance hashes, store rule/fixed `CA_1`, max day 1941, holdout 1914–1941, first validation origin 1801, subset top 20/dept/cutoff 1801, Snappy compression/row group 1,000,000. `configs/backtest.json` origins and baseline/horizon settings.
- Dependencies introduced: runtime `numpy==2.5.5`, `pandas==3.1.2`, `pyarrow==26.0.1`; later ML/EDA in same assignment `lightgbm==4.7.0`, `matplotlib==3.11.2`; dev typing `pandas-stubs==3.1.2.261202`; pulls scipy/narwhals/etc; `uv.lock` resolved 30 packages after adding the stub. Python stays `==3.15.3`.

## Reproduction Instructions

```sh
cd "/Users/whisnuys/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting"
.venv/bin/python scripts/run_data_pipeline.py
.venv/bin/pytest -q tests/test_data_validation.py
```

Requires local ignored raw files in `data/raw/m5/` with DATA-001 checksums. Expected: 29 pass checks, 0 fail; five deterministic Parquet hashes; full cross-file 30,490 rows/58,327,370 cells 0 mismatch. No Kaggle login or network needed.

## Actual Results

- First successful run: 74.6896 s total (store metadata selection 51.3581 s, subset selection 0.2258 s), peak RSS 831.98 MiB, 29 pass/0 warn/0 fail. Reproducibility rerun: 80.9022 s total (40.7829 s / 0.0874 s), peak 830.91 MiB, 29 pass/0 warn/0 fail; all five file byte sizes and SHA-256 identical.
- Full raw cross-file: 30,490 rows, 58,327,370 cells, 0 row/metadata/base-ID/value mismatches. Closes DATA-001 QA F-2 sample gap.
- Sales: 3,049 series × 1,941 days = 5,918,109 cells; sum 7,832,248; zero 3,773,330 = 63.76%; min 0, max 648; 0 duplicate/missing/negative.
- Prices: 698,412 rows; 282 weeks; 0 duplicate/missing/nonpositive; min raw $0.01 max $30.98; 3,049/3,049 series eventually covered; 161,406 absent possible series-weeks retained as documented structural gaps.
- Processed bytes: calendar 51,116; series 58,158; sales 12,343,101; prices 1,607,747; ml_series 13,393; total 14,073,515 bytes.
- ML subset: 140 = 20 × 7 departments; tiers high46/medium47/low47; intermittent23/regular117; cutoff `d_1801`, no val/holdout outcomes used.
- Files/hashes and schema are in `docs/data/DATA_DICTIONARY.md` and `VALIDATION_REPORT.md`.

## Testing and Validation

- Pytest executed: `test_data_validation.py` includes calendar pass/gap/duplicate, long sales duplicate/negative/missing/short, streaming cross-file equal/mismatch on fixture, and full raw cross-file test (when raw present). Full raw test passed as part of 29-test local run.
- Unit tests passed; pipeline rerun reproduced exact Parquet checksums; raw read-only/ignored preserved.
- Not executed: independent QA reproduction, memory profile by line (peak RSS enough), other stores.
- Limitations: subset one store/fast movers; licensing caveat F-1 remains for public use.

## Problems and Resolutions

- Initial pipeline run failed three checks due to my own validator assumptions: calendar `wday` uses M5 Saturday=1 code, and sales labelled days are 1,941 while calendar has 1,969 rows. Fixed validator to map `(pandas day_of_week+2)%7+1` and pass expected days=max_day. Rerun passed 29 checks.
- Raw price coverage per store differed from a rough chunk nunique estimate; proper union sets confirmed all 10 stores cover all 3,049 items eventually; metadata rule selects `CA_1` alphabetically.
- Strict mypy with pandas stubs flagged `.loc` union return types and `to_parquet` kwargs; isolated scalar/date casts and a typed `_write_parquet` helper; own 29 modules mypy clean.
- Pandas warnings `dayofweek`/`dayofyear` deprecated; replaced with `day_of_week`/`day_of_year`.

## QA Review

- Reviewer: QA / Reviewer Portfolio
- Findings: Reconciled the Parquet counts and sales totals and checked that the store and product selection precedes model evaluation.
- Supporting evidence: `reports/metrics/data_validation.json`, `data/processed/m5/manifest.json`, full raw test, checksums.
- Final review status: [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md).

## Learning Summary

See [DATA_PIPELINE_LEARNING.md](../learning/DATA_PIPELINE_LEARNING.md). Main lessons: validate before modelling, keep raw immutable, choose subset without outcomes, reconcile raw to processed cell by cell, and report measured resources.

## Conclusion

- Outcome: validated Parquet subset reproducible from raw; documentation complete; independent review passed.
- Limitations: price structural gaps; fast-moving subset; one store; license review pending for publication.
- Next: EDA-001, baselines, ML on the frozen subset with untouched holdout.
