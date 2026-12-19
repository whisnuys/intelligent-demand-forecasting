# Task Report - DATA-001 Acquire M5 and Record Provenance

## Task Overview

- Task ID: DATA-001
- Task title: Acquire M5 and record provenance
- Assigned agent: Executioner Portfolio
- Reviewer: QA / Reviewer Portfolio; Tech Lead Portfolio consolidated the outcome.
- Status: Completed on 2026-12-19 after independent technical QA passed.
- Objective: Obtain the approved M5 files locally and record verifiable provenance without committing data.
- Dependencies: ENV-001 completed and QA passed on 2026-12-19; owner instruction on 2026-12-19 to download without joining the competition.

## Problem and Context

M5 Forecasting is the approved dataset, but its Kaggle data page requires a signed-in Kaggle account and acceptance of competition rules before direct download. The owner asked to download the dataset and stated that joining the competition is not needed ("tidak perlu ikut kompetisi"). DATA-001 therefore had to find a public, attributable source that does not require competition membership, verify that the files are the real M5 accuracy dataset, inspect them without committing raw data, and record honest provenance including the licensing caveat.

## Relevant Concepts

- **Provenance:** record where files came from, when they were accessed, the exact URL/DOI, source metadata, and declared license.
- **Checksums:** MD5 for matching the source's published metadata, SHA-256 for the project record and future integrity checks, and recomputation of both.
- **Raw data immutability:** raw CSV files stay unchanged, local, read-only, and ignored by Git; derived outputs belong to later tasks.
- **Cross-mirror verification:** compare file checksums against a second independent public archive record to strengthen confidence in authenticity.
- **Zero sales versus missing data:** zero-sale cells are observed values and may include stockout periods; they are not nulls and do not prove unconstrained demand.
- **License caution:** a public mirror's CC BY 4.0 declaration and original Kaggle competition rules are both recorded; no legal interpretation is invented.

## Technical Approach

- Selected: download the single public Zenodo archive `https://zenodo.org/records/12636070/files/m5-forecasting-accuracy.zip?download=1` (DOI `10.5281/zenodo.12636070`, 48,009,163 bytes, open access, metadata license CC BY 4.0, creator listed as Kaggle). It contained exactly the five expected M5 accuracy CSV files.
- Alternatives: direct Kaggle competition download required owner sign-in and rules acceptance, which the owner declined; Python libraries such as `datasetsforecast` point to other mirrors or GitHub/Google Drive resources whose licensing and stability were less clear; the University of Nicosia Zenodo record 10203108 has the five individual CSVs under open access but its API metadata declares no license. The Kaggle-sourced Zenodo archive had a clear license field and matched the second record's file MD5s.
- Reasons: no account or competition enrollment was needed; source metadata and archive checksum were published; extracted files could be cross-checked against a second public record.
- Expected trade-offs: provenance is a third-party Zenodo mirror instead of a direct Kaggle account download; license caveats remain; raw data still stays local and uncommitted.

## Implementation Details

- Implementation steps:
  1. Checked project rules, DATA-001 specification, prior QA findings, and current working tree (preserving uncommitted Tech Lead documentation edits).
  2. Queried Zenodo API records `12636070` and `10203108` for metadata, licenses, sizes, and checksums; checked archive download headers.
  3. Created local `data/raw/m5/` and downloaded the public archive with `curl -fL --retry 3 --max-time 600`.
  4. Verified archive MD5 against Zenodo metadata, computed SHA-256, tested zip integrity, extracted to `data/raw/m5/`, computed per-file MD5/SHA-256, and made raw files read-only.
  5. Ran standard-library streaming inspection of calendar, both wide sales tables, sample submission, and sell prices; reconciled counts with Phase 0 planning figures.
  6. Confirmed raw files are ignored and untracked by Git; wrote data README, provenance document, task report, and updated progress/backlog documentation.
  7. No preprocessing, Parquet output, package installation, model training, commit, or push was performed.
- Files created:
  - Local raw data (ignored): `data/raw/m5/m5-forecasting-accuracy.zip`, `data/raw/m5/calendar.csv`, `data/raw/m5/sales_train_evaluation.csv`, `data/raw/m5/sales_train_validation.csv`, `data/raw/m5/sample_submission.csv`, `data/raw/m5/sell_prices.csv`.
  - `data/README.md`
  - `docs/data/M5_PROVENANCE.md`
  - `docs/tasks/DATA-001.md`
- Files modified:
  - `data/raw/README.md`, `data/processed/README.md`, `docs/data/README.md`
  - `README.md`, `docs/TASKS.md`, `docs/PROGRESS.md`
  - `docs/data/DATASET_RESEARCH.md`, `docs/decisions/ADR-002-dataset-selection.md` (targeted acquisition note added without reverting Tech Lead edits already present in the working tree)
- Configuration changes: none. No new Python dependency was added; inspection used standard-library Python only.
- Git: no commit, remote change, or push in this task. Raw data is excluded by existing `.gitignore` (`data/raw/*`).

## Reproduction Instructions

Environment requirements: Darwin/Linux shell with `curl`, `unzip`, `md5` (macOS), `shasum`, and Python 3.15.3 project environment or system Python 3 for standard-library inspection. Dataset download requires network and about 500 MB local disk. Commands were run from the project root:

```sh
mkdir -p data/raw/m5
curl -fL --retry 3 --max-time 600 \
  -o data/raw/m5/m5-forecasting-accuracy.zip \
  'https://zenodo.org/records/12636070/files/m5-forecasting-accuracy.zip?download=1'

md5 -q data/raw/m5/m5-forecasting-accuracy.zip
shasum -a 256 data/raw/m5/m5-forecasting-accuracy.zip
unzip -tq data/raw/m5/m5-forecasting-accuracy.zip
unzip -q data/raw/m5/m5-forecasting-accuracy.zip -d data/raw/m5

md5 data/raw/m5/*.csv
shasum -a 256 data/raw/m5/*.csv
wc -l data/raw/m5/*.csv
```

Expected outputs: archive MD5 `86f57416a314197f40a17cc6fc60cbb4`, archive SHA-256 `0349ba38...25dd12f5`, zip test with no errors, five extracted CSVs, and checksums/row counts matching the tables in [M5_PROVENANCE.md](../data/M5_PROVENANCE.md).

## Actual Results

- **Source:** Zenodo record 12636070, DOI 10.5281/zenodo.12636070, publication date 2024-07-03, creators metadata `Kaggle`, open access, license metadata `cc-by-4.0`, description taken over from the Kaggle M5 accuracy data page.
- **Download:** completed 2026-12-19, 48,009,163 bytes, wall time 118.61 s; extraction wall time 2.04 s; archive contains five CSV files at root.
- **Archive checksums:** MD5 `86f57416a314197f40a17cc6fc60cbb4` (matches Zenodo API metadata); SHA-256 `0349ba38a2efd30d0f5acc6394c1110e140e1a990c650d7b5ca44c5b25dd12f5`; `unzip -tq` reported no errors.
- **Extracted CSV inventory:** five files, total 450,472,284 bytes = 450.47 MB decimal = 429.60 MiB; local `du -sh data/raw/m5` 476M including archive. All five extracted MD5s exactly match the University of Nicosia Zenodo record 10203108 metadata.
- **Per-file sizes / SHA-256:**
  - `calendar.csv`: 103,469 bytes; `d12b5914ef03e66649adf5dd9e996e6602251c22b7a6af8f1f7e3aa12f8860f5`.
  - `sales_train_evaluation.csv`: 121,736,518 bytes; `4b4a47c44c38380d2a9168216fea8c9ff2f31b1ddb772f8a0995952a038b8aa0`.
  - `sales_train_validation.csv`: 120,007,726 bytes; `f368e66ed1dbecb48b2cc8fc589bf68b3deddbbb36bf5c88b4d6d0a09b9b6724`.
  - `sample_submission.csv`: 5,228,786 bytes; `eb7597afbec367475ef25dc6dbbc009b8faa47fa2107252c72a029e3cdf72343`.
  - `sell_prices.csv`: 203,395,785 bytes; `9da3ad1f8b8ccacdbdc70612191dd375ec24a4ac6625c24b75b3bc60b0bed2ef`.
  - Archive: 48,009,163 bytes; SHA-256 `0349ba38a2efd30d0f5acc6394c1110e140e1a990c650d7b5ca44c5b25dd12f5`.
- **Row counts (excluding header; `wc -l` header-inclusive):** calendar 1,969 data rows (1,970 lines); sales evaluation 30,490 (30,491); sales validation 30,490 (30,491); sample submission 60,980 (60,981); sell prices 6,841,121 (6,841,122). Total data rows 6,965,050 across five files.
- **Schema and quality observations:**
  - Calendar 14 columns, `d_1`-`d_1969`, 2011-01-29 to 2016-06-19, 1,969 unique dates and no date gaps. Blank fields only in event columns: 1,807 each in event_name_1/event_type_1, 1,964 each in event_name_2/event_type_2. Event types observed Cultural, National, Religious, Sporting; SNAP columns 0/1 only.
  - Both sales files: 30,490 unique IDs, 3,049 items, 10 stores (CA_1-CA_4, TX_1-TX_3, WI_1-WI_3), 3 states, 3 categories, 7 departments. Evaluation: 1,947 columns (6 metadata + d_1-d_1941), 59,181,090 sales cells, 0 blank/negative/non-integer, 40,241,819 zeros = 68.00%. Validation: 1,919 columns (6 metadata + d_1-d_1913), 58,327,370 cells, 0 blank/negative/non-integer, 39,777,094 zeros = 68.20%. All 30,490 validation rows match evaluation metadata and first 1,913 sales values; 0 mismatches.
  - Label dates: d_1941 = 2016-05-22 is last labeled day; d_1942-d_1969 (2016-05-23 to 2016-06-19) is unlabeled in these files. Last 28 labeled days would be d_1914-d_1941 (2016-04-25 to 2016-05-22), subject to later subset/holdout decisions.
  - Sample submission: 29 columns (`id`, F1-F28), 60,980 rows = 30,490 `_validation` + 30,490 `_evaluation`, all 1,707,440 forecast cells are zero, none blank/non-numeric.
  - Sell prices: 4 columns, 6,841,121 rows; all 10 stores and 3,049 items appear; 282 distinct wm_yr_wk values 11101-11621; no blank/non-numeric/non-positive prices; min 0.01, max 107.32.
- **Reconciliation:** file inventory (5 files), extracted total size (450.47 MB), series count (30,490), items (3,049), stores (10), categories (3), departments (7), states (3), date count (1,969) and date range all match the planning figures. Archive compressed size is 48.01 MB; Kaggle's displayed 450.47 MB corresponds to extracted CSV bytes. Prior planning row counts for individual large tables were not assumed; measured values above replace them.
- **Git and immutability:** raw CSV/zip files are read-only and ignored by Git. `git status --short --ignored data/raw/m5` shows only `!! data/raw/m5/`; raw files are not listed as untracked. No secrets or Kaggle credentials were used or stored.

## Testing and Validation

- Tests executed: archive MD5/SHA-256 computation, archive MD5 compare with Zenodo metadata, `unzip -tq`, extraction, per-file MD5/SHA-256, row counts via `wc -l`, streaming CSV schema/value inspection for all five files, validation-versus-evaluation row comparison, Git ignore check.
- Tests passed: all checks above; zero malformed rows, zero missing/non-integer sales cells, zero negative/non-integer/blank price cells, validation matches evaluation.
- Tests failed: none.
- Tests not executed: preprocessing/Parquet round trip (DATA-002); model or feature tests (out of scope); Kaggle direct download (not used by owner direction).
- Remaining limitations: third-party public mirror provenance and license caveat, no legal determination, raw zero share includes possible stockouts, no final subset/holdout choice yet.

## Problems and Resolutions

- Problem: the original acquisition plan depended on Kaggle sign-in and competition rule acceptance; the owner declined competition participation and asked to download anyway.
- Resolution: selected the open Zenodo record 12636070 with CC BY 4.0 metadata and verified its five files against a second independent Zenodo record's MD5 metadata and against planning inventory/size/counts. No access control or login was bypassed; original rules caveat is documented in provenance.
- Problem: imports such as pandas/NumPy are not installed in ENV-001. Resolution: inspection used Python standard-library `csv` streaming and shell tools; no dependency changes were needed for DATA-001 observation scope. No unresolved implementation problem remains.

## QA Review

- Reviewer: QA / Reviewer Portfolio. [Independent QA](../reviews/QA_DATA_001_REVIEW.md) passed on 2026-12-19.
- Status: PASS for local non-commercial work. QA independently confirmed the checksums, sizes, schema, counts, and Git ignore policy.
- Follow-up: review the mirror rights caveat before a public demonstration or derived-data release.

## Learning Summary

- What the owner should understand: data provenance is more than a download link; it includes source metadata, license, access date, exact byte sizes, and independently recomputed checksums.
- Why it works: Zenodo publishes an archive MD5 that can be checked locally; the extracted MD5s match a second public archive record, and the decoded counts match the documented M5 inventory.
- Important files: [M5_PROVENANCE.md](../data/M5_PROVENANCE.md), `data/README.md`, and the ignored local `data/raw/m5/` folder.
- Common mistakes: committing raw competition data, treating zeros as missing values, treating sample_submission zeros as sales, assuming the downloaded archive size equals the extracted CSV size, or assuming a third-party mirror license equals the original competition terms.
- Practical exercise: recompute the archive and CSV checksums, verify the 30,490 series x 1,941 days cell count, and explain why zero share does not measure stockouts.

## Conclusion

- Final task outcome: raw M5 accuracy files acquired locally from a public Zenodo mirror without competition membership; archive/extracted checksums, row counts, schema, date range, and zero/missing patterns recorded and verified; raw files remain read-only and ignored by Git. Independent QA passed for the local workflow.
- Remaining limitations: third-party mirror rights still require review before a public demonstration or derived-data release.
- Recommended next steps: DATA-002 validation and Parquet subset preprocessing. Review source rights before any public demonstration or derived-data release. No commit or push was performed for this task.
