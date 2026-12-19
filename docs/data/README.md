# Data Folder

Rules for everything under `data/`:

- `raw/` holds original downloaded files. They are immutable and ignored by Git. Never edit, delete, or commit them.
- `processed/` holds reproducible derived tables, mainly Parquet. Ignored by Git. Regenerate from raw using the documented pipeline instead of editing by hand.
- Dataset provenance, checksums, schema, and validation findings live in `docs/data/`. Actual verified facts replace planning estimates after acquisition.

At Phase 0 no data has been acquired and no files exist under `data/`. See `docs/data/DATASET_RESEARCH.md` and ADR-002 for the proposed dataset and its license constraints.

Planned acquisition target: M5 Forecasting files in `data/raw/m5/`, acquired through the owner's Kaggle account after accepting competition rules. Raw competition data must not be redistributed or pushed to any remote repository.
