# Data Folder

Rules for everything under `data/`:

- `raw/` holds original downloaded files. They are immutable and ignored by Git. Never edit, delete, or commit them.
- `processed/` holds reproducible derived tables in Parquet. Ignored by Git. Regenerate from raw using the documented pipeline instead of editing by hand.
- Dataset provenance, checksums, schema, and validation findings live in `docs/data/`. Actual verified facts replace planning estimates after acquisition.

As of 2026-12-19, raw M5 files are local under `data/raw/m5/` from public Zenodo record 12636070 (DOI 10.5281/zenodo.12636070, metadata license CC BY 4.0) after the owner instructed not to join the competition. No Kaggle account or rule acceptance was used. DATA-002 has produced five validated Parquet outputs under `data/processed/m5/`; 29 checks passed and a rerun reproduced all file hashes. See [M5 provenance](M5_PROVENANCE.md), [data dictionary](DATA_DICTIONARY.md), [validation report](VALIDATION_REPORT.md), and [feature availability](FEATURE_AVAILABILITY.md).

Raw data must not be redistributed or pushed to any remote repository. Review the recorded license caveats before any public demo or derived-data release.
