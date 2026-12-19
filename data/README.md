# Data

Data is kept out of Git except for the small README files. Raw files are immutable and local; processed outputs are reproducible derived files.

## Current contents

- `raw/m5/`: local M5 accuracy files acquired on 2026-12-19 from the public Zenodo mirror https://zenodo.org/records/12636070 (DOI 10.5281/zenodo.12636070), per owner instruction not to join the Kaggle competition. Contains `m5-forecasting-accuracy.zip` plus extracted `calendar.csv`, `sales_train_evaluation.csv`, `sales_train_validation.csv`, `sample_submission.csv`, and `sell_prices.csv`. These files are ignored by Git and marked read-only.
- `processed/m5/`: five reproducible Parquet tables (`calendar.parquet`, `series.parquet`, `sales_CA_1.parquet`, `prices_CA_1.parquet`, `ml_series.parquet`) plus `manifest.json`, produced by `scripts/run_data_pipeline.py`; ignored by Git. 29/29 validation checks passed and the rerun reproduced identical file hashes.
- Provenance, checksums, schema, validation results: [docs/data/M5_PROVENANCE.md](../docs/data/M5_PROVENANCE.md), [DATA_DICTIONARY.md](../docs/data/DATA_DICTIONARY.md), [VALIDATION_REPORT.md](../docs/data/VALIDATION_REPORT.md), and task reports [DATA-001](../docs/tasks/DATA-001.md)/[DATA-002](../docs/tasks/DATA-002.md).

## Rules

- Do not edit, commit, or redistribute files under `raw/`.
- Generate processed tables only through the documented pipeline from raw files.
- Processed data stays local and ignored; never hand-edit outputs.
- Raw data is not pushed to any remote repository.
- The Zenodo mirror metadata declares CC BY 4.0; original Kaggle competition rules remain separately noted. Review license implications before any public demo or derived-data release.
