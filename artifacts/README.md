# Model Artifacts (Ignored by Git)

Trained model binaries, metadata, and serving bundles are written here in versioned folders. They are generated, never hand-edited, and never committed.

Current local MVP artifact `artifacts/mvp/` (created 2026-12-19):
- `bundle.json`: schema_version 1; 140 `CA_1` items; 56 history days through origin 2016-05-22 and 28 forecast days 2016-05-23 to 2016-06-19; 21 validation-only WAPE entries.
- `bundle.sha256`: hex SHA-256 of bundle JSON bytes.
- `model.txt`: native LightGBM text model (300 trees); `model.sha256`.
- `metadata.json`: model version, features/order, params, training/export provenance, validation/holdout summaries, limitations; `metadata.sha256`.

Evidence and reproduction: `docs/tasks/API-001.md`, `docs/experiments/MODEL_CARD.md`, `reports/metrics/export_summary.json`. Artifacts are not deployment authorization; public exposure needs Phase 7 owner/license/security review.
