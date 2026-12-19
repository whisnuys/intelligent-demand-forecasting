# Processed Data (Ignored by Git)

Reproducible derived tables are written here as Parquet by DATA-002.

- Generate only through the documented pipeline from `data/raw/`: `.venv/bin/python scripts/run_data_pipeline.py`.
- Never hand-edit outputs.
- Counts, row numbers, file sizes, and memory measurements are reported only after actual runs.

Current outputs under `data/processed/m5/`: `calendar.parquet`, `series.parquet`, `sales_CA_1.parquet` (5,918,109 rows), `prices_CA_1.parquet` (698,412 rows), `ml_series.parquet` (140 rows), and `manifest.json`. A rerun on 2026-12-19 reproduced all five Parquet byte sizes and SHA-256 values exactly. Schema, counts and hashes: `docs/data/DATA_DICTIONARY.md` and `docs/data/VALIDATION_REPORT.md`.
