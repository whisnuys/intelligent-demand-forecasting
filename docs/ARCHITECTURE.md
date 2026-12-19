# Proposed System Architecture

Status: approved by owner on 2026-12-19 as the design direction. Independent Phase 0 QA review passed. See `docs/PROGRESS.md` for implementation status.

## 1. Architectural Style

A modular monolith with a clear data and model lifecycle, plus two thin interfaces: a typed FastAPI backend and a minimal Next.js dashboard. No microservices, no message broker, no cloud infrastructure, no database in the MVP, and no Docker during development.

The design goal is one traceable path from raw sales data to a displayed forecast, where every step can be reproduced and tested independently.

## 2. Context and Container View

```mermaid
flowchart LR
    A["Raw M5 CSV files (local, immutable)"] --> B["Ingestion and validation"]
    B --> C["Processed Parquet datasets"]
    C --> D["EDA and reports"]
    C --> E["Feature builder (origin-aware)"]
    E --> F["Backtest and training"]
    F --> G["Experiment reports (JSON, CSV, Markdown)"]
    F --> H["Model artifact + metadata (local, versioned)"]
    H --> I["FastAPI inference service"]
    I --> J["Next.js dashboard"]
    J --> K["Planner or analyst"]
```

| Component | Responsibility | Depends on |
|---|---|---|
| Raw data store | Holds downloaded Kaggle files and checksums. Immutable. | Owner Kaggle access |
| Ingestion and validation | Reads raw CSV, checks schema, types, date continuity, duplicates, identifiers, value ranges, records provenance. Writes raw integrity report. | Raw data, configs |
| Preprocessing | Cleans types, normalizes identifiers, applies documented handling of returns or missing rows, writes partitioned Parquet. No target transformation that leaks future data. | Validation output |
| EDA | Notebooks and reproducible scripts producing figures in `reports/figures/` and findings in docs. | Processed Parquet |
| Feature builder | Builds features for a given forecast origin T using data up to T plus forecast-safe calendars and prices. Shared by training and inference. | Processed Parquet, feature policy |
| Backtest engine | Generates rolling origins, slices train and target windows chronologically, calls models, computes metrics per series and segment. | Feature builder, models |
| Training | Fits baselines and ML models for a configuration, logs parameters, seeds, timings, resource use, and metrics. Writes artifacts only on explicit run. | Backtest results, configs |
| Artifact store | Local `artifacts/` folder with model binary, metadata JSON, checksum, and an index. Ignored by Git. | Training |
| Inference service | FastAPI app loading one approved artifact, validating requests, returning point forecasts with model version. | Artifacts |
| Dashboard | Next.js app presenting history, forecasts, evaluation, and metadata. Talks only to the API contract. | API |
| Experiment reports | Markdown reports and metric tables for every substantive experiment. | Training runs |

## 3. Data Flow and Leakage Boundaries

```mermaid
flowchart TD
    T["Forecast origin T (sales through end of day T known)"] --> F["Feature snapshot"]
    F --> M["Train on origins earlier than T / predict for T+1..T+h"]
    M --> P["Forecasts for T+1..T+h"]
    P --> E["Compare with actuals only after outcomes are known"]
    H["Final holdout after all earlier dates"] -. "Scored once, only by the final selected model" .-> E
```

Rules enforced in code and tests:

- Every feature row carries the forecast origin it was generated for.
- A feature may use observations with timestamp `<= T` and calendar/price information that is known before the origin. Future actual target values are never inputs.
- Rolling windows, lags, and encodings are computed from data up to T only. Preprocessing statistics are fit inside each training window.
- The final holdout window is blocked from feature selection, model selection, and hyperparameter choices. It is scored once at the end.
- Training and inference call the same feature-building functions so the meaning of a feature cannot drift between the two paths.
- Test fixtures construct tiny time series and assert that changing future values does not change features at T.

Retail-specific data quirks to handle explicitly: zero sales may mean no demand or a stockout; returns may appear as negative values (Favorita secondary note); items may appear or disappear; closed stores in Rossmann have zero sales. The MVP must document and test the chosen handling rather than silently drop or fill values.

## 4. Proposed Module Layout

```
src/demand_forecasting/
  config.py            typed configuration loading
  data/
    ingest.py          raw acquisition records and validation
    validate.py        schema and quality checks
    preprocess.py      raw to processed Parquet
    subsets.py         fixed, documented subset selection
  features/
    calendar.py        forecast-safe calendar and event features
    lags.py            origin-aware lag and rolling features
    build.py           feature table assembly
  evaluation/
    metrics.py         MAE, RMSE, WAPE, bias, RMSSE
    splits.py          rolling origins and holdout guard
    backtest.py        backtest runner
  models/
    baselines.py       naive, seasonal naive, moving average
    gbdt.py            LightGBM training and prediction wrapper
  training/
    pipeline.py        reproducible train and evaluation flow
    artifacts.py       save, load, checksum, metadata
  serving/
    app.py             FastAPI application
    schemas.py         Pydantic request and response models
    inference.py       artifact loading and forecast generation
scripts/               thin CLI wrappers for reproducible commands
configs/               dataset, validation, experiment YAML or TOML
tests/                 mirrors package responsibilities
```

Names and layout are a proposal and may be refined during implementation without changing the architectural boundaries.

## 5. Model Artifact and Versioning

Each trained artifact is immutable once written and includes:

- Model binary (for example joblib for LightGBM, or LightGBM native text format if more portable).
- `metadata.json`: model family, version identifier, training configuration hash, code commit when Git is initialized, dataset fingerprint (file checksums and subset definition), training date range, forecast origins used, feature list with dtypes, target definition, horizon strategy, metrics on validation and optionally final holdout with a flag saying which, training duration, seed, library versions.
- Checksum file for the model binary.
- Human-readable model card summarizing intended use, limitations, and evaluation.

Model versions follow a simple date and sequence scheme chosen in implementation, for example `gbt-YYYYMMDD-01`. The exact scheme is decided when artifacts are first created. Loading an artifact validates required metadata and fails loudly if the version is missing or corrupt. Only one approved model version is active in the MVP; comparison across versions is reported, not silently auto-switched.

## 6. Serving Contract (Proposed)

- `GET /health` returns service and artifact load status without leaking internal paths.
- `GET /model` returns active model metadata: version, target, horizons, training window, known limitations.
- `POST /forecast` accepts a store ID, one or more item IDs, and a horizon in `{7, 14, 28}`; returns forecast rows with date, predicted units, model version, and a generated timestamp.
- Invalid horizon or malformed body returns 422 with a clear validation error. Unknown store or item not present in the supported catalogue returns 404 or 422 with a stable error code. The service does not silently invent a forecast for unsupported series.
- All predictions are non-negative units for a point forecast; any clipping policy is documented and tested.
- Local development runs without authentication on loopback only. Any public deployment needs a separate security review and explicit owner approval in Phase 7.
- The API does not expose raw competition data.

## 7. Dashboard Scope (Proposed)

A focused planner view, not a decorative application:

- Select a supported store and product, and a horizon of 7, 14, or 28 days.
- See recent historical sales against forecast values, clearly separated in time so history and prediction are not confused.
- See model metadata and which model version produced the forecast.
- See baseline versus model comparison from stored experiment results, with metric definitions on screen.
- See forecast error broken down by horizon or segment once held-out results exist.
- Show empty and error states for unsupported selections. No fake placeholder charts.

Uncertainty bands and inventory scenarios are not MVP screens. They may be added only after their methodology and evaluation exist.

## 8. Testing, Reproducibility, and Operations

- Unit tests for metrics using hand-computed examples, including zero-actual and zero-scale cases.
- Unit and property tests for splits and feature builders that fail if future data leaks.
- Integration test from small fixture raw data through preprocessing, feature build, baseline backtest, and metric report.
- API tests using FastAPI test client with a tiny fixture artifact.
- A reproducibility check that the same configuration, seed, and input fingerprint produce identical or documented tolerance-equivalent outputs and identical metadata except timestamps and measured durations.
- Experiment reports are local first. MLflow is added only if experiment complexity makes manual comparison unreliable.
- Phase 7 evaluates native deployment (Ubuntu VPS, Nginx, systemd or equivalent) against Docker and records the comparison in ADR-006. Monitoring is basic: input distribution shift and realized forecast error once actuals are available. No monitoring service is built in the MVP.

## 9. Explicit Non-Goals for the Architecture

- No cloud-managed ML platform, no Kubernetes, no streaming.
- No online learning or automatic retraining loop in the MVP.
- No data warehouse or feature store product.
- No database until a concrete need is measured.
- No multi-tenant API or user accounts.
