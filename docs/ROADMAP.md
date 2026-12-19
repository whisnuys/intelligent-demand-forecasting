# Proposed Roadmap

Status: Phases 0–6 completed for the local MVP. See the [independent QA report](reviews/QA_LOCAL_MVP_REVIEW.md) and [project progress](PROGRESS.md).

Every phase ends with a gate: deliverables recorded, QA review completed where applicable, owner approval requested before the next major milestone. Actual dates are intentionally absent; estimates are ranges for planning and will be replaced by measured durations in task reports.

## Phase 0 - Discovery and Project Planning (approved and independently reviewed 2026-12-19)

Deliverables produced in this folder:

- Problem statement, business use case, formal forecasting problem definition.
- Dataset research with verified primary sources, comparison, and recommendation.
- MVP scope and explicit out-of-scope list.
- Proposed architecture and data flow.
- Technology selection rationale and development environment strategy (uv, no Docker).
- Temporal validation and evaluation strategy.
- Proposed baselines and model selection criteria.
- Technical, learning, and business success criteria.
- Phased roadmap and milestone-based backlog.
- Documentation, repository structure, and QA strategy.
- Learning roadmap and Phase 0 learning report in Bahasa Indonesia.
- Risks, assumptions, and open questions.
- Estimated computational and resource requirements.

Exit gate met: owner approved the dataset and scope, and independent QA passed with follow-up findings recorded in `docs/reviews/QA_PHASE_0_REVIEW.md`.

## Phase 1 - Project Foundation and Data Engineering

Tasks: ENV-001, DATA-001, DATA-002.

- Initialize the approved workspace as a local Git repository.
- Install uv and create the Python 3.15.3 environment with pinned minimal dependencies.
- Set project structure, Ruff, Pytest, type checking.
- Owner accepts Kaggle rules; acquire M5 through the owner's account; record provenance and checksums.
- Validate schema, types, missingness, duplicates, date continuity, identifiers, ranges, zeros.
- Preprocess to Parquet with a fixed documented subset; measure disk and peak memory.
- Record actual row counts and file sizes.

Exit gate: fresh environment restores, pipeline reproduces processed files, validation report reviewed by QA, owner approves moving to EDA.

## Phase 2 - Exploratory Data Analysis

Task: EDA-001.

- Demand distributions, trends, weekly and annual seasonality, calendar and event effects.
- Intermittent demand and zero-demand share by product, store, and volume segment.
- Store and product variability; correlations; data quality issues and their modeling implications.
- Meaningful figures and a written interpretation linked to decisions.

Exit gate: QA checks that findings are supported by reproducible artifacts, charts are readable, and implications are not overstated.

## Phase 3 - Forecasting Baselines

Tasks: BASE-001, EVAL-001.

- Implement chronological rolling-origin backtest with protected final holdout.
- Implement naive, seasonal naive (weekly), and moving average baselines.
- Implement metric utilities (MAE, RMSE, WAPE, bias, RMSSE where appropriate) with unit tests.
- Run initial backtests on identical origins and horizons; error analysis by horizon and segment.
- Document benchmark results in experiment reports.

Exit gate: QA reproduces baseline numbers from the recorded commands and confirms no temporal leakage.

## Phase 4 - Feature Engineering and Machine Learning

Tasks: ML-001, ML-002, ML-003, EVAL-002.

- Define feature availability table at forecast time.
- Implement origin-aware lags, rolling statistics, calendar, event, price, and identifier features; handle categories cleanly.
- Choose and document multi-step strategy; verify no future target use.
- Train CPU-friendly LightGBM candidate configurations incrementally, starting simple. Optionally compare scikit-learn HistGradientBoosting only if justified; deep learning excluded.
- Track experiments in structured reports and a comparison table.
- Feature importance and error analysis across relevant segments.
- Select the best justified model on validation backtests, then score the final holdout once.

Exit gate: QA reviews leakage tests, validation protocol, metric calculations, comparison fairness, and honest reporting. Owner reviews model selection.

## Phase 5 - Forecasting Pipeline and Model Serving

Tasks: API-001, API-002.

- Refactor exploratory code into reusable modules and a reproducible training pipeline.
- Create versioned artifact packaging with metadata and checksums.
- Build reproducible inference pipeline using the same feature code.
- Implement FastAPI endpoints, Pydantic validation, error handling for unknown series and unsupported horizons.
- API integration tests and documented contract.

Exit gate: API tests pass, fresh process reproduces fixture predictions, QA checks error paths and artifact integrity.

## Phase 6 - Frontend and Data Visualization

Task: UI-001.

- Minimal Next.js TypeScript dashboard with product and store selection, historical graph, horizon selection, forecast comparison, baseline metrics, model metadata.
- Accessible, readable, no decorative bloat, real data only.
- Frontend tests or end-to-end smoke checks as appropriate.

Exit gate: works against the real local API and reports empty and error states; QA reviews correctness of displayed numbers against API responses.

## Phase 7 - MLOps and Deployment (gated, not started)

Tasks: OPS-001, OPS-002, OPS-003.

- Experiment tracking with MLflow only if justified by experiment volume.
- Model versioning and reproducible loading already seeded in Phase 5; formalize registry index.
- Basic data drift monitoring and realized forecast error tracking.
- Define retraining procedure as documentation, not an automated daemon.
- Automated tests and CI with owner authorization; never push without owner approval.
- Compare native Ubuntu VPS with Nginx and systemd against container deployment; decide via ADR-006.
- Implement only the approved deployment option; document deployment, monitoring, and rollback runbooks.

Exit gate: owner approves deployment target and any public demo, security and data license review passed, QA verification.

## Phase 8 - Portfolio and Technical Case Study (gated)

Task: DOC-002.

- Professional GitHub README with actual results.
- Final architecture diagram and ML lifecycle.
- Experiment comparison, technical decisions and trade-offs, known limitations.
- Live demo or recorded demonstration only if approved.
- Case study suitable for whisnuys.com and interview preparation material.
- Independent reproduction instructions.

## Resource and Time Expectations

No implementation time is claimed as measured. Rough planning ranges for a learner working with agents:

| Phase | Indicative effort | Primary constraint |
|---|---|---|
| 0 | Complete: owner approval and independent QA pass on 2026-12-19 | M5 and MVP scope approved |
| 1 | Short | uv install, Kaggle access, M5 download size |
| 2 | Short to medium | Careful interpretation, readable figures |
| 3 | Medium | Correct temporal validation and metric tests |
| 4 | Longest technical phase | Feature engineering and honest comparison on CPU |
| 5 | Medium | Reproducibility and contract quality |
| 6 | Medium | Keeping dashboard focused |
| 7 | Medium, gated | Deployment evaluation and licensing review |
| 8 | Medium, gated | Writing from actual artifacts only |
