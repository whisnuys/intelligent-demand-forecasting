# Task Backlog

Status values: Pending, Ready, In Progress, Under Review, Changes Requested, Blocked, Completed.

Current state: **Local MVP completed through Phase 6.** [Independent QA passed](reviews/QA_LOCAL_MVP_REVIEW.md). Deployment and hosted CI remain gated.

## Backlog Overview

| ID | Title | Assignee | Phase | Depends on | Status |
|---|---|---|---|---|---|
| PLAN-001 | Phase 0 discovery and planning package | Executioner (drafted), Tech Lead consolidation | 0 | none | Completed |
| QA-001 | Independent review of Phase 0 proposal | QA / Reviewer Portfolio | 0 | PLAN-001 | Completed |
| ENV-001 | Repository and Python environment foundation | Executioner | 1 | Phase 0 approval and QA-001 | Completed |
| DATA-001 | Acquire M5 and record provenance | Executioner | 1 | ENV-001, owner authorization | Completed |
| DATA-002 | Validate and preprocess M5 to Parquet subset | Executioner | 1 | DATA-001 | Completed |
| EDA-001 | Exploratory demand analysis and implications | Executioner | 2 | DATA-002 | Completed |
| BASE-001 | Temporal backtest and baseline models | Executioner | 3 | EDA-001 | Completed |
| EVAL-001 | Metric utilities and benchmark report | Executioner | 3 | BASE-001 | Completed |
| ML-001 | Leakage-safe feature engineering | Executioner | 4 | EVAL-001 | Completed |
| ML-002 | Gradient-boosted model experiments | Executioner | 4 | ML-001 | Completed |
| ML-003 | Error analysis and model selection | Executioner | 4 | ML-002 | Completed |
| EVAL-002 | Final holdout evaluation of selected model | Executioner | 4 | ML-003 | Completed |
| API-001 | Reproducible pipeline and versioned artifacts | Executioner | 5 | EVAL-002 | Completed |
| API-002 | FastAPI forecast service and contract tests | Tech Lead | 5 | API-001 | Completed |
| UI-001 | Minimal forecasting dashboard | Tech Lead | 6 | API-002 | Completed |
| OPS-001 | Experiment tracking and monitoring design | Executioner | 7 | UI-001 | Pending (gated) |
| OPS-002 | Deployment comparison and approved deployment | Executioner | 7 | OPS-001, owner approval | Pending (gated) |
| OPS-003 | CI and automated checks | Executioner | 7 | ENV-001, owner GitHub authorization | Pending (gated) |
| DOC-002 | Portfolio README and case study | Tech Lead and Executioner | 8 | all implementation phases | Pending (gated) |

A task specification must not be changed mid-flight without Tech Lead and owner agreement where scope is affected. Detailed specs for the ready sequence follow. Later specs are deliberately lighter because their design depends on earlier evidence.

## PLAN-001 - Phase 0 Discovery and Planning Package

- **Task ID:** PLAN-001
- **Title:** Phase 0 discovery and planning package
- **Assigned agent:** Executioner Portfolio (author); Tech Lead Portfolio owns consolidation and owner presentation in the collaboration model
- **Objective:** Produce the complete Phase 0 decision package without starting implementation.
- **Background and prerequisites:** Owner master instructions and the confirmed workspace `~/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting`; public web access for dataset research.
- **Relevant learning concepts:** Problem framing, demand versus sales, forecast granularity and horizon, temporal validation, baselines, evaluation metrics, dataset licensing, MLOps architecture basics.
- **Scope:** Problem statement; business use case; formal forecasting problem; dataset comparison; MVP scope; out of scope; architecture and data flow; stack justification; uv environment plan; native development strategy; ML methodology; validation and evaluation strategy; baselines; success criteria; roadmap; backlog; documentation structure; learning roadmap; QA strategy; risks, assumptions, open questions; resource estimates.
- **Out of scope:** Any code, dependency installation, dataset download, training, deployment, Git push, or starting Phase 1.
- **Implementation approach:** Write documentation-as-code in the designated folder, grounded in primary dataset sources, with proposals clearly labeled and no fabricated measurements.
- **Dependencies:** None.
- **Expected deliverables:** `AGENTS.md`, `README.md`, `.gitignore`, `docs/PROJECT_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/TASKS.md`, `docs/PROGRESS.md`, `docs/LEARNING_GUIDE.md`, `docs/data/DATASET_RESEARCH.md`, `docs/decisions/ADR-001` to `ADR-006`, `docs/reviews/QA_STRATEGY.md`, `docs/learning/PHASE_0_LEARNING_REPORT.md`, `docs/milestones/M0_PHASE_0_PROPOSAL.md`, `docs/tasks/PLAN-001-phase-0.md`.
- **Acceptance criteria:** All 22 Phase 0 items addressed; dataset facts tied to primary sources, secondary leads labeled; no implementation artifacts; no credentials; all internal links resolve; owner-facing summary in Bahasa Indonesia.
- **Required tests and validation:** Content completeness checklist against the master instructions; link and file existence check; JSON/YAML none in this phase; environment observation recorded truthfully; independent QA review recorded in `docs/reviews/QA_PHASE_0_REVIEW.md`.
- **Documentation requirements:** All deliverables above.
- **Risks:** Mistaking secondary dataset counts for verified facts; missing an owner preference; planning too broad for MVP.
- **Estimated complexity:** Medium.
- **Current status:** Completed. Owner approved on 2026-12-19 and independent QA passed.

## QA-001 - Independent Review of Phase 0 Proposal

- **Task ID:** QA-001
- **Title:** Independent review of Phase 0 proposal
- **Assigned agent:** QA / Reviewer Portfolio
- **Objective:** Critically check methodology, dataset claims, scope realism, evaluation design, documentation consistency, and licensing notes before implementation.
- **Background and prerequisites:** PLAN-001 deliverables in this repository. QA works independently and receives no instructions to rubber-stamp.
- **Relevant learning concepts:** Temporal validation, leakage, metric suitability, baseline fairness, scope control, reproducibility, licensing.
- **Scope:** Review all Phase 0 documents; verify links and primary sources where practical; flag unsupported claims, contradictions, missing acceptance criteria.
- **Out of scope:** Implementing fixes; planning Phase 1 code.
- **Implementation approach:** Independent read-through plus targeted source checks; findings with severity and file references.
- **Dependencies:** PLAN-001.
- **Expected deliverables:** `docs/reviews/QA_PHASE_0_REVIEW.md` with findings by severity and a clear pass or changes-requested verdict.
- **Acceptance criteria:** Every Critical and High finding resolved or clearly blocking; Medium and Low documented with owner risk acceptance where applicable.
- **Required tests and validation:** Source spot-checks, document consistency checks, completeness checklist.
- **Documentation requirements:** Review report under `docs/reviews/`.
- **Risks:** Review delayed; disagreement on dataset choice requiring owner decision.
- **Estimated complexity:** Medium.
- **Current status:** Completed on 2026-12-19. [QA-001](reviews/QA_PHASE_0_REVIEW.md) passed with documented non-blocking findings.

## ENV-001 - Repository and Python Environment Foundation

- **Task ID:** ENV-001
- **Title:** Repository and Python environment foundation
- **Assigned agent:** Executioner Portfolio
- **Objective:** Create a clean, reproducible local project environment with minimal tooling.
- **Background and prerequisites:** Phase 0 approved by owner on 2026-12-19. Before ENV-001, the macOS 15.7.9 x86_64 host had Python 3.15.3 and did not have uv installed. Target is CPython 3.15.3 via uv, with wheel availability checked in ADR-001.
- **Relevant learning concepts:** Virtual environments, dependency pinning and lock files, project packaging, reproducible setup, linting and testing basics.
- **Scope:** Install uv and CPython 3.15.3 through uv on the user machine as approved; initialize Git locally only; `pyproject.toml`, `uv.lock`, `.python-version`; minimal dev dependencies (pytest, ruff, type checker); package skeleton without forecast logic; `.env.example` only if config needs it; initial commit with owner-approved message, no remote and no push.
- **Out of scope:** Installing ML libraries before needed; Docker; frontend scaffolding; any Kaggle access; pushing to GitHub.
- **Implementation approach:** uv managed project, src layout, documented commands in README; verify environment on current host.
- **Dependencies:** Phase 0 owner approval (granted 2026-12-19) and QA-001 (passed).
- **Expected deliverables:** Repository initialized locally, lock file, package skeleton, passing trivial smoke test and lint, task report.
- **Acceptance criteria:** `uv sync --locked` succeeds on a clean environment; `uv run pytest` passes smoke test; `uv run ruff check .` passes; no secrets or data committed.
- **Required tests and validation:** Sync, smoke test, lint; record actual tool versions.
- **Documentation requirements:** README setup section, `docs/tasks/ENV-001.md`.
- **Risks:** The development toolchain works on the current host. The path containing a colon requires the README workaround for `uv run`. A change from Python 3.15.3 requires owner approval per ADR-001.
- **Estimated complexity:** Low.
- **Current status:** Completed. [Independent technical QA](reviews/QA_ENV_001_REVIEW.md) passed on 2026-12-19 with two Low findings. The owner approved the initial commit and separately authorized the GitHub publication. See [the task report](tasks/ENV-001.md).

## DATA-001 - Acquire M5 and Record Provenance

- **Task ID:** DATA-001
- **Title:** Acquire M5 and record provenance
- **Assigned agent:** Executioner Portfolio
- **Objective:** Obtain the approved M5 files through the owner's Kaggle access and record verifiable provenance without committing data.
- **Background and prerequisites:** ENV-001; no Kaggle credential stored in repository. Original prerequisite was owner acceptance of M5 competition rules through their own account. On 2026-12-19 the owner instructed to download without joining the competition ("tidak perlu ikut kompetisi"); DATA-001 acquired the public Zenodo mirror instead, with no Kaggle login or rule acceptance.
- **Relevant learning concepts:** Dataset provenance, checksums, immutable raw data, licensing, Kaggle competition rules, reproducibility.
- **Scope:** Confirm access and rules acceptance; download official M5 accuracy files into `data/raw/m5/`; compute SHA-256 and sizes; inspect headers, row counts, dtypes, date ranges, zero and missing patterns; record actual facts; create `data/README.md` and `docs/data/M5_PROVENANCE.md`.
- **Out of scope:** Preprocessing beyond inspection; redistribution; committing raw data; switching dataset without owner approval.
- **Implementation approach:** Public Zenodo archive download under owner authorization (Kaggle CLI/browser route not used after owner declined competition participation); never print or save secrets; record access date.
- **Dependencies:** ENV-001 and owner download authorization.
- **Expected deliverables:** Raw files local (ignored), provenance document with checksums and verified counts, data README.
- **Acceptance criteria:** Verify and summarize the applicable M5 competition rules before acquisition; after acquisition, record the actual archive size, extracted file inventory and sizes, checksums, counts, and schema; reconcile the original M5 planning figures with measured results; confirm raw files are ignored and untracked.
- **Required tests and validation:** Checksum recomputation; count and schema inspection; independent QA spot-check.
- **Documentation requirements:** `data/README.md`, `docs/data/M5_PROVENANCE.md`, `docs/tasks/DATA-001.md`.
- **Risks:** Kaggle sign-in or rule acceptance blocked; download interruption; unexpected file layout or size vs official page.
- **Estimated complexity:** Low to medium.
- **Current status:** Completed on 2026-12-19. [Independent QA](reviews/QA_DATA_001_REVIEW.md) passed for local non-commercial work. See [the task report](tasks/DATA-001.md).

## DATA-002 - Validate and Preprocess M5 to Parquet Subset

- **Task ID:** DATA-002
- **Title:** Validate and preprocess M5 into a fixed Parquet subset
- **Assigned agent:** Executioner Portfolio
- **Objective:** Turn raw M5 files into validated, documented, memory-efficient processed data for the MVP subset.
- **Background and prerequisites:** DATA-001 raw files; subset strategy in PROJECT_SPEC section 5.
- **Relevant learning concepts:** Schema validation, long versus wide time-series tables, data types, missingness, zero sales versus missing records, immutable raw data, Parquet, memory profiling.
- **Scope:** Implement validation checks (schema, types, duplicates, date continuity, identifier consistency, invalid values, extreme observations, zero share, price coverage); fix subset (store ID or IDs, product selection rule fixed before holdout, date range) with rationale; produce long-format Parquet partitioned sensibly; record row counts, file sizes, peak memory, processing duration; data dictionary.
- **Out of scope:** Imputation choices that hide stockouts; model training or feature engineering; full-dataset processing without measurement.
- **Implementation approach:** Polars or Pandas chunked processing to Parquet; validation report to `reports/metrics/`; all parameters in config; raw files read-only.
- **Dependencies:** DATA-001.
- **Expected deliverables:** Validation rules and script, processed Parquet local (ignored), `docs/data/DATA_DICTIONARY.md`, `docs/data/VALIDATION_REPORT.md`, task report.
- **Acceptance criteria:** Re-running pipeline reproduces same processed files and counts; no future holdout information used for subset selection; every data quality check has pass, warn, or documented investigation; actual counts reported.
- **Required tests and validation:** Pytest for validation functions with fixture edge cases; pipeline rerun; QA independently reproduces counts; memory measured.
- **Documentation requirements:** Data dictionary, validation report, task report.
- **Risks:** Wide CSV memory pressure; ambiguous zeros; product selection bias; underestimating price leakage.
- **Estimated complexity:** Medium to high.
- **Current status:** Completed. [Implementation evidence](tasks/DATA-002.md).

## EDA-001 - Exploratory Demand Analysis

- **Task ID:** EDA-001
- **Title:** Exploratory demand analysis and implications
- **Assigned agent:** Executioner Portfolio
- **Objective:** Understand demand patterns and data quality well enough to justify features and validation choices.
- **Background and prerequisites:** DATA-002 processed subset.
- **Relevant learning concepts:** Descriptive statistics, distribution shape, time series components, trend, weekly and annual seasonality, intermittency, zero-inflated demand, correlation versus causation, visualization.
- **Scope:** Overall and per-store/product demand distributions; time series plots; weekday, month, event effects; intermittency and zero-sales share by volume segment; top and long-tail products; price and promotion patterns where present; missingness and anomalies; limitations of subset.
- **Out of scope:** Model training or claiming causal effects from observational plots; deep learning; decorative visuals.
- **Implementation approach:** Notebooks for exploration, reusable scripts for final figures, figures saved under `reports/figures/`, findings written in English in `docs/experiments/EDA-001.md` and learning report in Bahasa Indonesia.
- **Dependencies:** DATA-002.
- **Expected deliverables:** EDA report with actual figures and interpretation, list of modeling implications, task report.
- **Acceptance criteria:** Every figure reproducible from documented command; each finding has "so what" for modeling; no unsupported causal or business claims; zero/intermittent behavior quantified.
- **Required tests and validation:** Reproduce figures from clean environment; QA checks figures and claims against data.
- **Documentation requirements:** `docs/experiments/EDA-001.md`, learning report, task report.
- **Risks:** Misinterpreting aggregate trends; clutter; overgeneralizing subset.
- **Estimated complexity:** Medium.
- **Current status:** Completed. [Implementation evidence](tasks/EDA-001.md).

## BASE-001 - Temporal Backtest and Baseline Models

- **Task ID:** BASE-001
- **Title:** Temporal backtest engine and baseline forecasts
- **Assigned agent:** Executioner Portfolio
- **Objective:** Establish honest, reproducible benchmarks before any ML.
- **Background and prerequisites:** EDA-001; validation strategy in PROJECT_SPEC section 3.2.
- **Relevant learning concepts:** Rolling-origin and walk-forward validation, forecast origin, cutoff, horizon, naive and seasonal naive, moving average, holdout protection, leakage.
- **Scope:** Implement origin generator with explicit dates; reserve final holdout; implement naive, weekly seasonal naive, moving average with pre-declared window; validate inputs; compute forecasts for 7, 14, 28 days on identical origins; integrate metrics.
- **Out of scope:** Tuning ML; recursive feature models; uncertainty intervals.
- **Implementation approach:** Vectorized series-level baselines with correct origin slicing; config-driven origins; unit tests for hand-checked tiny series.
- **Dependencies:** EDA-001; coordinates with EVAL-001 metric utilities.
- **Expected deliverables:** `evaluation/splits.py`, `evaluation/backtest.py`, `models/baselines.py`, tests, baseline experiment report with actual metrics.
- **Acceptance criteria:** Origins never overlap holdout except final scoring path; every baseline evaluated on same series and dates; results reproducible with seed and config; tests cover zero-history, zero-actual, and short-series edge cases.
- **Required tests and validation:** Unit tests; leakage test; rerun consistency; QA reproduction.
- **Documentation requirements:** `docs/experiments/EXP-001-baselines.md`, task report.
- **Risks:** Off-by-one horizon or date errors; filter mismatch across models; zero denominators.
- **Estimated complexity:** Medium.
- **Current status:** Completed. [Implementation evidence](tasks/BASE-001.md).

## EVAL-001 - Metric Utilities and Benchmark Report

- **Task ID:** EVAL-001
- **Title:** Evaluation metric utilities and consolidated benchmark table
- **Assigned agent:** Executioner Portfolio
- **Objective:** Provide correct, tested metrics and transparent comparison reporting.
- **Background and prerequisites:** BASE-001 overlaps; metrics defined in PROJECT_SPEC section 3.1.
- **Relevant learning concepts:** MAE, RMSE, WAPE, bias, RMSSE, zero denominators, segment weighting, metric gaming.
- **Scope:** Implement metric functions with clear handling of zero-actual denominators and zero scale; hand-computed tests; per-horizon and per-segment breakdown; consolidated comparison table format.
- **Out of scope:** Choosing model based on one aggregate metric; statistical significance claims without appropriate method.
- **Implementation approach:** Pure functions returning numbers and counts of excluded or undefined cases; report tables as CSV and Markdown.
- **Dependencies:** BASE-001.
- **Expected deliverables:** `evaluation/metrics.py`, tests, `docs/experiments/EXP-001-baselines.md` metrics section, comparison template.
- **Acceptance criteria:** Metric tests pass with hand-calculated values including edge cases; reports state undefined counts; actual baseline metrics reported.
- **Required tests and validation:** Unit tests; independent recomputation by QA.
- **Documentation requirements:** Metric definitions in report, task report.
- **Risks:** Wrong RMSSE scaling; silently dropping zeros; inconsistent aggregation.
- **Estimated complexity:** Low to medium.
- **Current status:** Completed. [Implementation evidence](tasks/EVAL-001.md).

## ML-001 - Leakage-Safe Feature Engineering

- **Task ID:** ML-001
- **Title:** Leakage-safe feature engineering
- **Assigned agent:** Executioner Portfolio
- **Objective:** Build features available at the forecast origin for direct multi-horizon models.
- **Background and prerequisites:** BASE-001, EVAL-001.
- **Relevant learning concepts:** Lag and rolling features, seasonality features, calendar and event encodings, categorical handling, target encoding leakage, direct versus recursive multi-step, forecast-time availability.
- **Scope:** Feature availability table; lags and rolling statistics computed up to origin T; day-of-week, month, event indicators known in advance; price features safe at inference time; item/store identifiers or embeddings for trees; direct horizon encoding; feature tests for temporal leakage; sample feature snapshot for one origin.
- **Out of scope:** Future actual values, future observed prices, customers field if absent at test, arbitrary external data, deep learning representation.
- **Implementation approach:** Shared feature-builder module used by training and inference; origin parameter explicit; unit tests that mutate future values and assert unchanged features.
- **Dependencies:** EVAL-001.
- **Expected deliverables:** `features/` modules, availability table, leakage tests, task report with design rationale.
- **Acceptance criteria:** All feature tests pass; every feature listed with availability time; feature table reproducible for fixed origin; no target leakage detected by tests or QA review.
- **Required tests and validation:** Leakage tests, reproducibility of snapshot, QA audit.
- **Documentation requirements:** `docs/data/FEATURE_AVAILABILITY.md`, task report.
- **Risks:** Subtle leakage in rolling windows or price tables; mismatched training and serving definitions; feature explosion.
- **Estimated complexity:** High.
- **Current status:** Completed. [Implementation evidence](tasks/ML-001.md).

## ML-002 - Gradient-Boosted Model Experiments

- **Task ID:** ML-002
- **Title:** Gradient-boosted tree experiments
- **Assigned agent:** Executioner Portfolio
- **Objective:** Train CPU-friendly LightGBM candidates and compare them fairly against baselines.
- **Background and prerequisites:** ML-001 features.
- **Relevant learning concepts:** Gradient boosting, objective choice, overfitting, early stopping, categorical features, hyperparameters, seeds, class imbalance not applicable, regression loss choice with zero-inflated data.
- **Scope:** Start with sensible default configurations on validation backtests; incremental documented experiments (for example lag-only model, then calendar/events, then price/promotions); measure training and inference durations and memory; record all configurations including failed or worse-than-baseline experiments; avoid broad hyperparameter search until evidence justifies.
- **Out of scope:** Deep learning, huge tuning sweeps, holdout tuning, ensembling before simple model is understood.
- **Implementation approach:** Config-driven training; fixed seeds; experiment reports; predicted values clipped to non-negative with policy documented and tested.
- **Dependencies:** ML-001.
- **Expected deliverables:** `models/gbdt.py`, training script, experiment reports EXP-002 onwards, consolidated table update.
- **Acceptance criteria:** Every experiment reproducible; identical evaluation rows and metrics; baseline comparisons explicit; actual timings and memory recorded; no holdout use.
- **Required tests and validation:** Smoke training on tiny fixture; reproducibility run; QA checks config, leakage, and metric fairness.
- **Documentation requirements:** One report per substantive experiment, task report.
- **Risks:** Memory or time overruns; target leakage; misleading gains from metric choice; overfitting validation windows.
- **Estimated complexity:** High.
- **Current status:** Completed. [Implementation evidence](tasks/ML-002.md).

## ML-003 - Error Analysis and Model Selection

- **Task ID:** ML-003
- **Title:** Error analysis and model selection
- **Assigned agent:** Executioner Portfolio
- **Objective:** Choose the most justified model using accuracy, stability, cost, and interpretability, or report that a baseline is better.
- **Background and prerequisites:** ML-002 experiments.
- **Relevant learning concepts:** Residual analysis, segment performance, bias analysis, stability across origins, overfitting, model selection trade-offs, feature importance limitations.
- **Scope:** Analyze residuals by horizon, product volume segment, store, weekday, and demand sparsity; stability across backtest origins; inference cost; feature importance with caveats; formal selection note against pre-declared criteria; decide whether ML beats baselines.
- **Out of scope:** Final holdout scoring (reserved for EVAL-002); inventing business impact.
- **Implementation approach:** Generate reproducible error tables and figures; write selection decision record with evidence.
- **Dependencies:** ML-002.
- **Expected deliverables:** Error analysis report, selection ADR update or note, updated experiment comparison.
- **Acceptance criteria:** Selection decision follows pre-declared criteria; negative or mixed evidence disclosed; limitations documented; QA reviews analysis.
- **Required tests and validation:** Recompute key aggregates; check figures against tables; QA verification.
- **Documentation requirements:** Error analysis experiment report, task report.
- **Risks:** Cherry-picking a favorable segment or window; overclaiming feature causality.
- **Estimated complexity:** Medium.
- **Current status:** Completed. [Implementation evidence](tasks/ML-003.md).

## EVAL-002 - Final Holdout Evaluation

- **Task ID:** EVAL-002
- **Title:** Final holdout evaluation of the selected model
- **Assigned agent:** Executioner Portfolio
- **Objective:** Produce the single honest final test score for the selected model on the preserved holdout.
- **Background and prerequisites:** ML-003 selection frozen.
- **Relevant learning concepts:** Holdout discipline, generalization, confidence and variability, fair baseline comparison on same final period.
- **Scope:** Fit or finalize selected model using permitted training data; score once on holdout with same metric implementation and baselines; report aggregate, per-horizon, and segment results; note if baselines win; document exact configuration.
- **Out of scope:** Changing model or features after seeing holdout; repeated holdout tuning; deployment claims.
- **Implementation approach:** Locked config and code fingerprint recorded before scoring; single run logged.
- **Dependencies:** ML-003.
- **Expected deliverables:** Final evaluation report with actual metrics, updated model card inputs, task report.
- **Acceptance criteria:** No holdout-driven changes after result; results reproducible; limitations and anomalies stated.
- **Required tests and validation:** Reproduce final scoring from recorded command; QA verifies holdout was untouched.
- **Documentation requirements:** `docs/experiments/EXP-FINAL-holdout.md`, task report.
- **Risks:** Temptation to retune after holdout; accidental leakage from features fitted on full history.
- **Estimated complexity:** Medium.
- **Current status:** Completed. [Implementation evidence](tasks/EVAL-002.md).

## API-001 - Reproducible Pipeline and Versioned Artifacts

- **Task ID:** API-001
- **Title:** Reproducible training pipeline and versioned artifacts
- **Assigned agent:** Executioner Portfolio
- **Objective:** Package the selected model with reproducible training, loading, metadata, and checksums.
- **Background and prerequisites:** EVAL-002.
- **Relevant learning concepts:** Software packaging, configuration management, artifact versioning, checksums, reproducibility, train-serve consistency.
- **Scope:** Refactor code into reusable modules; one-command training pipeline with config; artifact format and metadata; version naming; load validation; inference feature builder same as training; tests.
- **Out of scope:** Experiment platform, database, cloud storage, automatic retraining.
- **Implementation approach:** Modular package, explicit config schema, joblib or native LightGBM artifact with metadata sidecar; no hidden global state.
- **Dependencies:** EVAL-002.
- **Expected deliverables:** Training and artifact scripts, artifact metadata schema docs, tests, task report.
- **Acceptance criteria:** Fresh process loads artifact and reproduces fixture predictions; metadata complete; reproducibility test passes.
- **Required tests and validation:** Artifact round-trip, checksum mismatch failure, stale feature list rejection, reproducibility run.
- **Documentation requirements:** `docs/deployment/ARTIFACT_FORMAT.md`, task report.
- **Risks:** Version drift; silent feature ordering mismatch; large artifact in Git (must be ignored).
- **Estimated complexity:** Medium.
- **Current status:** Completed. [Implementation evidence](tasks/API-001.md).

## API-002 - FastAPI Inference Service

- **Task ID:** API-002
- **Title:** FastAPI inference service and contract tests
- **Assigned agent:** Executioner Portfolio
- **Objective:** Serve forecasts through a typed, validated local API.
- **Background and prerequisites:** API-001.
- **Relevant learning concepts:** HTTP APIs, request validation, typed schemas, error contracts, integration tests, loading models at startup, security basics.
- **Scope:** Implement `/health`, `/model`, `/forecast` as in ARCHITECTURE.md; Pydantic schemas; clean error codes; no info leakage; tests for valid and invalid cases; API docs; optional OpenAPI generated documentation.
- **Out of scope:** Authentication and multi-tenancy for local MVP, deployment, public exposure.
- **Implementation approach:** FastAPI app with artifact loader, test client fixtures, small artifact for tests.
- **Dependencies:** API-001.
- **Estimated deliverables:** `serving/` modules, tests, API contract doc, task report.
- **Out-of-scope note:** No hosted or public service yet.
- **Acceptance criteria:** Contract tests pass for valid requests, invalid horizon, malformed types, unknown series, missing artifact startup behavior; response includes model version and dates; predictions match offline inference for same fixture.
- **Required tests and validation:** Pytest API suite; manual smoke call; QA independent request checks.
- **Documentation requirements:** `docs/deployment/API_CONTRACT.md`, task report.
- **Risks:** API/offline skew; unhandled missing keys; exposing file paths or stack traces.
- **Estimated complexity:** Medium.
- **Current status:** Completed. [Implementation evidence](tasks/API-002.md).

## UI-001 - Minimal Forecasting Dashboard

- **Task ID:** UI-001
- **Title:** Minimal forecasting dashboard
- **Assigned agent:** Executioner Portfolio
- **Objective:** Show real forecasts, history, benchmark comparison, and model metadata in a focused interface.
- **Background and prerequisites:** API-002 running locally.
- **Relevant learning concepts:** Frontend state, API integration, data visualization truthfulness, accessibility, empty and error states, separating history from prediction.
- **Scope:** Next.js TypeScript Tailwind app; store and product selection limited to supported series; horizon choice 7, 14, 28; history and forecast chart; model metadata; stored validation metrics comparison; error and empty states; smoke tests.
- **Out of scope:** Decorative landing pages, authentication, payments, uncertainty bands not yet supported, inventory optimization UI.
- **Implementation approach:** Minimal component structure, pnpm, chart library selected and justified in task report.
- **Dependencies:** API-002.
- **Expected deliverables:** Frontend app, run instructions, screenshots or recording only from real local run, task report.
- **Acceptance criteria:** Displayed numbers match API for checked selections; history and forecast visually distinct; unsupported selection shows clear message; no placeholder fake data; responsive readable layout.
- **Required tests and validation:** Build and type checks; API smoke integration; QA compares numbers to API and checks usability.
- **Documentation requirements:** Frontend README section, task report.
- **Risks:** Overdesign; accidental display of fabricated or stale values; CORS issues.
- **Estimated complexity:** Medium.
- **Current status:** Completed. [Implementation evidence](tasks/UI-001.md).

## OPS-001 - Experiment Tracking and Monitoring Design (Phase 7, gated)

- **Task ID:** OPS-001
- **Title:** Experiment tracking review and basic monitoring design
- **Assigned agent:** Executioner Portfolio
- **Objective:** Introduce tracking only if justified and define simple monitoring.
- **Background and prerequisites:** UI-001, actual experiment volume.
- **Relevant learning concepts:** Experiment tracking, reproducibility metadata, drift types, realized error monitoring, alert thresholds.
- **Scope:** Evaluate whether structured reports suffice; if MLflow is justified document and implement locally; define data drift checks on key feature distributions and realized forecast error once actuals arrive; document retraining procedure.
- **Out of scope:** Cloud monitoring platforms, automated retraining pipeline, fake drift alerts.
- **Implementation approach:** ADR first, then minimal local tooling; no infrastructure without evidence.
- **Dependencies:** UI-001.
- **Expected deliverables:** Tracking decision note, monitoring design doc or code, task report.
- **Acceptance criteria:** Justification documented; monitoring works on fixture data; no unsupported production readiness claim.
- **Required tests and validation:** Unit tests for monitoring calculations; QA review.
- **Documentation requirements:** `docs/deployment/MONITORING.md`, task report.
- **Risks:** Tooling overhead; drift metrics misinterpreted.
- **Estimated complexity:** Medium.
- **Current status:** Pending, gated on Phase 6 completion and owner approval.

## OPS-002 - Deployment Comparison and Approved Deployment (Phase 7, gated)

- **Task ID:** OPS-002
- **Title:** Native versus container deployment decision and approved rollout
- **Assigned agent:** Executioner Portfolio
- **Objective:** Compare deployment options with evidence and implement only what the owner approves.
- **Background and prerequisites:** OPS-001; explicit owner authorization for deployment and any public publishing.
- **Relevant learning concepts:** Process management, reverse proxy, reverse proxy TLS, container trade-offs, rollback.
- **Scope:** Compare Ubuntu VPS with Nginx and systemd against Docker on reproducibility, operations, cost, resource use; record ADR-006; if approved implement only chosen option and write runbook.
- **Out of scope:** Unapproved paid infrastructure, public demo without license review, Kubernetes.
- **Implementation approach:** Written evaluation first; owner gate; deployment steps documented and reversible.
- **Dependencies:** OPS-001, owner approval.
- **Expected deliverables:** ADR-006 update, deployment runbook, rollback notes, task report.
- **Acceptance criteria:** Decision justified; if deployed, health verified and no secrets in repo; owner approved public exposure.
- **Required tests and validation:** Health checks after deploy, basic smoke tests, QA review.
- **Documentation requirements:** `docs/deployment/DEPLOYMENT.md`, task report.
- **Risks:** Security exposure, licensing limits for hosting derived data, cost.
- **Estimated complexity:** Medium.
- **Current status:** Pending, gated.

## OPS-003 - CI and Automated Checks (Phase 7, gated)

- **Task ID:** OPS-003
- **Title:** Continuous integration with owner authorization
- **Assigned agent:** Executioner Portfolio
- **Objective:** Automate lint, type check, and tests without unauthorized pushes.
- **Background and prerequisites:** ENV-001, owner GitHub authorization.
- **Relevant learning concepts:** Continuous integration, test selection, secrets handling, reproducibility in CI.
- **Scope:** GitHub Actions workflow for Python checks; cache uv; no dataset download required; optional frontend checks; only push/publish with explicit owner approval.
- **Out of scope:** Unauthorized push; deploying from CI without approval.
- **Implementation approach:** YAML workflow tested locally where possible.
- **Dependencies:** ENV-001, owner authorization.
- **Expected deliverables:** Workflow file, task report.
- **Acceptance criteria:** Workflow runs checks green on actual run and does not use secrets or raw data.
- **Required tests and validation:** CI run verification.
- **Documentation requirements:** README status section, task report.
- **Risks:** CI cost (public repo free tier), flaky tests.
- **Estimated complexity:** Low to medium.
- **Current status:** Pending, gated.

## DOC-002 - Portfolio README and Case Study (Phase 8, gated)

- **Task ID:** DOC-002
- **Title:** Professional README and portfolio case study
- **Assigned agent:** Tech Lead Portfolio with Executioner Portfolio drafting implementation details
- **Objective:** Present the real system and results credibly for a portfolio and interviews.
- **Background and prerequisites:** All implementation phases complete and QA verified.
- **Relevant learning concepts:** Technical writing, evidence-based claims, architecture communication, limitations, reproducibility documentation.
- **Scope:** README, final architecture diagram, ML lifecycle, actual experiment results and comparison, trade-offs, limitations, case study for whisnuys.com, interview preparation, reproduction guide.
- **Out of scope:** Inflated metrics, invented business impact, publishing demo without approval.
- **Implementation approach:** Write only from recorded artifacts and reports.
- **Dependencies:** All implementation phases complete and verified.
- **Expected deliverables:** README, `docs/decisions/` final, case study draft, interview Q&A guide, task report.
- **Acceptance criteria:** Every metric traceable to report; commands reproduce; limitations clear; QA documentation audit passes.
- **Required tests and validation:** Independent reproduction of key commands; QA audit.
- **Documentation requirements:** README, case study, task report.
- **Risks:** Overstating outcomes; stale docs after changes.
- **Estimated complexity:** Medium.
- **Current status:** Pending, gated.
