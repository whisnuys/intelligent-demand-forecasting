# M5 Raw Data Provenance

Status: raw files acquired locally on 2026-12-19 and verified by Executioner. Independent QA review is pending. Nothing under `data/raw/m5/` is committed, staged, or redistributed.

## 1. Acquisition Source and Owner Direction

On 2026-12-19 the owner asked to download the dataset and stated that joining the Kaggle competition is not required ("tidak perlu ikut kompetisi"). The Kaggle competition page still requires sign-in and acceptance of competition rules before direct download, so no Kaggle account, login, or rules acceptance was used.

Instead, the five M5 accuracy CSV files were downloaded from a public Zenodo mirror:

- **Record title:** M5 Forecasting Accuracy dataset
- **Record URL:** https://zenodo.org/records/12636070
- **DOI:** 10.5281/zenodo.12636070
- **Creator listed in metadata:** Kaggle
- **Publication date in metadata:** 2024-07-03
- **Access:** open
- **License declared in metadata:** CC BY 4.0 (`cc-by-4.0`)
- **Description:** "Taken over from https://kaggle.com/competitions/m5-forecasting-accuracy"
- **Archive download URL:** https://zenodo.org/records/12636070/files/m5-forecasting-accuracy.zip?download=1
- **Download command:** `curl -fL --retry 3 --max-time 600 -o data/raw/m5/m5-forecasting-accuracy.zip 'https://zenodo.org/records/12636070/files/m5-forecasting-accuracy.zip?download=1'`
- **Access date:** 2026-12-19 (local host, macOS 15.7.9 x86_64)
- **Download wall time:** 118.61 seconds
- **Extraction wall time:** 2.04 seconds

Cross-mirror evidence: the extracted files' MD5 checksums are identical to the file metadata of the University of Nicosia Zenodo record "M5 dataset", https://zenodo.org/records/10203108, DOI 10.5281/zenodo.10203108, which also describes itself as taken over from the Kaggle M5 competition. That second record is open access but does not declare a license in its API metadata. The five filenames, row counts, and the 450.47 MB total CSV size also match the official Kaggle M5 data page as recorded in `docs/data/DATASET_RESEARCH.md`.

Licensing caveat: the Zenodo record declares CC BY 4.0 with Kaggle as creator, while the original Kaggle competition page marks the data "Subject to Competition Rules" (non-commercial use, no redistribution to non-participants, per the public rules reviewed on 2026-12-19). This document records both claims rather than giving legal advice. The project keeps the raw data local, uncommitted, non-commercial, and not redistributed. Any public demo or redistribution of derived data still requires review before publication.

## 2. Archive Inventory and Checksums

Archive: `data/raw/m5/m5-forecasting-accuracy.zip`

| Item | Value |
|---|---|
| Size (bytes) | 48,009,163 |
| Size (decimal MB) | 48.01 MB |
| MD5 | `86f57416a314197f40a17cc6fc60cbb4` |
| SHA-256 | `0349ba38a2efd30d0f5acc6394c1110e140e1a990c650d7b5ca44c5b25dd12f5` |
| Zenodo metadata MD5 | `86f57416a314197f40a17cc6fc60cbb4` (matches) |
| `unzip -tq` result | `No errors detected in compressed data of m5-forecasting-accuracy.zip` |
| Embedded members | 5 CSV files at archive root, no nested directories |
| Embedded member timestamps | 2020-06-01 14:59 for all five members |

Extracted CSV files in `data/raw/m5/`:

| File | Size (bytes) | Rows excluding header | Columns | MD5 | SHA-256 |
|---|---:|---:|---:|---|---|
| `calendar.csv` | 103,469 | 1,969 | 14 | `3ffeab2991b0c8e861d008b39ea4c95c` | `d12b5914ef03e66649adf5dd9e996e6602251c22b7a6af8f1f7e3aa12f8860f5` |
| `sales_train_evaluation.csv` | 121,736,518 | 30,490 | 1,947 | `b806dfc9f30a745102b708c09951f6aa` | `4b4a47c44c38380d2a9168216fea8c9ff2f31b1ddb772f8a0995952a038b8aa0` |
| `sales_train_validation.csv` | 120,007,726 | 30,490 | 1,919 | `26a366a25beb57b0a8f4c7b148758f94` | `f368e66ed1dbecb48b2cc8fc589bf68b3deddbbb36bf5c88b4d6d0a09b9b6724` |
| `sample_submission.csv` | 5,228,786 | 60,980 | 29 | `c281a69d7c011274899d92020a66e25b` | `eb7597afbec367475ef25dc6dbbc009b8faa47fa2107252c72a029e3cdf72343` |
| `sell_prices.csv` | 203,395,785 | 6,841,121 | 4 | `08c591caa99e55daf3e0ccac913f7c85` | `9da3ad1f8b8ccacdbdc70612191dd375ec24a4ac6625c24b75b3bc60b0bed2ef` |

- Extracted CSV total: 450,472,284 bytes = 450.47 MB decimal = 429.60 MiB.
- Total local footprint including archive and extracted files: 498,481,447 bytes; `du -sh data/raw/m5` reports 476M.
- All five extracted MD5 values match the University of Nicosia Zenodo record metadata listed above.
- The local files were made read-only (`-r--r--r--`) to enforce the raw-data immutability rule.

## 3. Schema and Observed Facts

All inspection used Python's standard-library `csv` module in streaming mode and shell row counts; no data was modified, no Parquet was produced, and no ML package was installed.

### 3.1 `calendar.csv`

- Header (14 columns): `date`, `wm_yr_wk`, `weekday`, `wday`, `month`, `year`, `d`, `event_name_1`, `event_type_1`, `event_name_2`, `event_type_2`, `snap_CA`, `snap_TX`, `snap_WI`.
- Rows: 1,969 data rows, `d_1` through `d_1969`.
- Dates: 2011-01-29 through 2016-06-19 inclusive; 1,969 unique dates, span 1,969 calendar days, zero gaps.
- Observed day boundaries: `d_1` = 2011-01-29, `d_1913` = 2016-04-24, `d_1914` = 2016-04-25, `d_1941` = 2016-05-22, `d_1942` = 2016-05-23, `d_1969` = 2016-06-19.
- Blank/empty fields only in event columns: `event_name_1` and `event_type_1` 1,807 each; `event_name_2` and `event_type_2` 1,964 each, out of 1,969 rows. No missing values in other columns.
- Event types observed: `Cultural`, `National`, `Religious`, `Sporting` (plus blank). Event names: 30 distinct names in `event_name_1`, 4 in `event_name_2` (plus blank).
- `snap_CA`, `snap_TX`, `snap_WI` take values 0 or 1 only.

### 3.2 `sales_train_evaluation.csv` and `sales_train_validation.csv`

- Both files: 30,490 data rows, 30,490 unique series IDs, 3,049 unique `item_id`, 10 unique `store_id`, 3 `state_id`, 3 `cat_id`, 7 `dept_id`.
- Stores observed: `CA_1`, `CA_2`, `CA_3`, `CA_4`, `TX_1`, `TX_2`, `TX_3`, `WI_1`, `WI_2`, `WI_3`; states `CA`, `TX`, `WI`; categories `FOODS`, `HOBBIES`, `HOUSEHOLD`; departments `FOODS_1`, `FOODS_2`, `FOODS_3`, `HOBBIES_1`, `HOBBIES_2`, `HOUSEHOLD_1`, `HOUSEHOLD_2`.
- `sales_train_evaluation.csv`: header columns 1,947 = 6 identifier columns (`id`, `item_id`, `dept_id`, `cat_id`, `store_id`, `state_id`) + `d_1` through `d_1941` (1,941 daily columns). IDs end with `_evaluation`. Every row has the expected column count.
- `sales_train_validation.csv`: header columns 1,919 = 6 identifier columns + `d_1` through `d_1913` (1,913 daily columns). IDs end with `_validation`. Every row has the expected column count.
- Sales cell values: non-negative integers only. Evaluation matrix has 59,181,090 cells: 0 blank/missing, 0 negative, 0 non-integer, 40,241,819 zero values (68.00% of cells). Validation matrix has 58,327,370 cells: 0 blank/missing, 0 negative, 0 non-integer, 39,777,094 zero values (68.20% of cells).
- Cross-file consistency: for all 30,490 rows, validation metadata and the first 1,913 daily sales values equal the corresponding evaluation row; 0 mismatches. Validation has 1,913 days; evaluation extends the labeled history to 1,941 days.
- Label boundaries from the calendar mapping: labeled history ends at `d_1941` = 2016-05-22. The original competition test period `d_1942`-`d_1969` (2016-05-23 through 2016-06-19) is not labeled in these files. If the final holdout is defined as the last 28 labeled days, those are `d_1914`-`d_1941` (2016-04-25 through 2016-05-22); final subset decisions belong to DATA-002 or later.
- Zero sales are recorded observations; they may combine no demand with stockouts. M5 has no inventory, stockout, or lead-time column, so zeros cannot be interpreted as unconstrained demand.

### 3.3 `sample_submission.csv`

- Header (29 columns): `id`, `F1` through `F28`.
- Rows: 60,980 data rows: 30,490 IDs ending `_validation` and 30,490 ending `_evaluation`; all IDs unique.
- All 1,707,440 forecast-format cells (`60,980 x 28`) are zero; no blank or non-numeric cells. This is a submission template, not observed sales.

### 3.4 `sell_prices.csv`

- Header (4 columns): `store_id`, `item_id`, `wm_yr_wk`, `sell_price`.
- Rows: 6,841,121 data rows; every row has 4 fields.
- All 10 stores and all 3,049 items from the sales files appear. 282 distinct `wm_yr_wk` values from 11101 to 11621.
- No blank, non-numeric, or non-positive selling prices. Minimum observed price 0.01, maximum 107.32.
- Price table has rows only for store-item-week combinations present in the file; weeks where a product was not sold have no price row. No null price appears inside a present row. This absence pattern matters for feature engineering and leakage policy later.

## 4. Reconciliation with Planning Figures

| Planning figure (Phase 0 / official sources) | Measured from downloaded files | Status |
|---|---|---|
| Five CSV files: calendar, sales validation, sales evaluation, sample submission, sell prices | Five CSV files in archive, exact names match | Matches |
| Kaggle displayed size 450.47 MB | Extracted CSV total 450,472,284 bytes = 450.47 MB; archive is 48.01 MB compressed | Matches; page size refers to extracted CSVs |
| 3,049 products, 10 stores, 30,490 bottom-level series | 3,049 items, 10 stores, 30,490 unique series IDs | Matches |
| 3 categories, 7 departments, 3 states | 3 categories, 7 departments, 3 states | Matches |
| 1,969 days, 2011-01-29 to 2016-06-19 | 1,969 calendar rows, same min/max dates, consecutive | Matches |
| Training labels d_1-d_1913, evaluation labels d_1-d_1941 | Validation has d_1-d_1913; evaluation has d_1-d_1941 | Matches |
| `sell_prices.csv` historical prices | 6,841,121 rows, 282 weeks, no missing price inside present rows | Measured extras recorded; prior row count was not assumed |

No planning figure was found to be contradicted for file inventory, total size, series count, date coverage, or hierarchy counts. The download archive itself is 48.01 MB, smaller than the 450.47 MB extracted CSV total displayed on Kaggle.

## 5. Integrity and Verification Commands

```sh
cd "/Users/whisnuys/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting"

# Archive checksum and integrity
md5 -q data/raw/m5/m5-forecasting-accuracy.zip
shasum -a 256 data/raw/m5/m5-forecasting-accuracy.zip
unzip -tq data/raw/m5/m5-forecasting-accuracy.zip

# Per-file checksums
md5 data/raw/m5/*.csv
shasum -a 256 data/raw/m5/calendar.csv data/raw/m5/sales_train_evaluation.csv \
  data/raw/m5/sales_train_validation.csv data/raw/m5/sample_submission.csv data/raw/m5/sell_prices.csv

# Row counts (header included by wc -l)
wc -l data/raw/m5/*.csv

# Git ignore check
git check-ignore -v data/raw/m5/calendar.csv data/raw/m5/m5-forecasting-accuracy.zip
```

- Archive MD5 matched Zenodo API metadata; extracted per-file MD5s matched Zenodo record 10203108 metadata; zip integrity test passed.
- Raw directory is ignored by Git; `git status --short --ignored data/raw/m5` reports `!! data/raw/m5/` only. No raw file appears in `git status --short --untracked-files=all` as untracked.
- No Kaggle credentials were read, no sign-in or rule acceptance occurred, and no secret was stored.

## 6. Limitations

- This is a third-party public Zenodo mirror rather than a direct Kaggle account download. Its metadata declares CC BY 4.0, while the original Kaggle competition rules remain separately recorded; licensing review before any public demo remains open.
- Inspection covers schema, counts, checksums, and basic value/missingness checks only. No preprocessing, subset selection, Parquet production, feature engineering, or modeling was performed here.
- Zero sales count is a raw matrix statistic, not proof of demand or stockout behavior. Price row gaps reflect missing store-item-week rows, not null cells inside rows.
- Independent QA spot-check is still pending.
