# ADR-005 - Data Storage and Artifact Format

- Decision ID: ADR-005
- Status: Accepted by owner on 2026-12-19; independent Phase 0 QA review passed
- Date: 2026-12-17

## Context

The project handles raw Kaggle CSV files, processed time-series tables, experiment outputs, and model artifacts on one local machine. The machine has modest RAM; raw data cannot be committed or redistributed; processed data must be reproducible from raw inputs.

## Problem

What storage formats and local persistence should be used without adding infrastructure the MVP does not need?

## Considered Alternatives

1. **Raw CSV, processed Parquet, local joblib or native model artifacts, JSON metadata, no database.** Selected.
2. **SQLite for processed data.** Possible, but unnecessary for analytic scans and harder to partition and inspect than Parquet. Could be considered later if relational queries become central.
3. **PostgreSQL.** Adds a service to install and maintain without a demonstrated need.
4. **Feature store or data lakehouse tooling.** Overengineered for this scale.

## Selected Option

- Keep raw CSV in `data/raw/` immutable and ignored by Git, with checksums recorded in docs.
- Write processed tidy data to Parquet under `data/processed/`, partitioned by store and possibly month. Parquet gives typed columns, compression, and column pruning.
- Store figures in `reports/figures/`, metrics as JSON and CSV in `reports/metrics/`, experiment reports in Markdown under `docs/experiments/`.
- Store model binary and `metadata.json` plus checksum under `artifacts/<model-name>/<version>/`, ignored by Git. Model card lives in docs or as Markdown beside metadata.
- No database or feature store in the MVP.

## Justification

- Parquet reduces memory and disk compared with CSV and is reproducible from raw.
- Jobs and metrics remain inspectable text files in a portfolio repository.
- Avoids service setup and backup burden on an 8 GB consumer machine.
- Artifacts stay out of Git; metadata and reports carry the evidence.

## Consequences

- Need documented scripts to regenerate processed data and artifacts; never hand-edit them.
- Parquet type choices (integer sizes, floats) are a correctness concern for counts and money-like values; verification tests compare aggregates before and after.
- Artifact reproducibility relies on recorded checksums, configs, library versions, and seeds.
- Owner must keep local raw files or reacquire them with documented steps.

## Limitations

- No concurrent multi-user access or transactional guarantees; not needed for single-user local research.
- Local artifacts are not a production registry; Phase 7 may formalize versioning but still within simple local or approved deployment scope.

## Conditions for Revisiting

- A concrete query or application requirement cannot be met efficiently with Parquet.
- Deployment requires shared durable storage; decide separately in Phase 7 with owner approval.
