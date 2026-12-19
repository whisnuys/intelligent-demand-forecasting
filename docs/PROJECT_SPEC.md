# Project Specification - Intelligent Demand Forecasting

Status: Phase 0 approved by owner on 2026-12-19 and passed independent QA. Implementation status is tracked in `docs/PROGRESS.md`.
Owner: portfolio owner (project sponsor and learner).
Prepared by: Executioner Portfolio, using the owner's master instructions. Reviewed under QA-001.

## 1. Problem Statement

A retail business sells many products across stores and days. Future demand for each product in each store is uncertain and is shaped by weekday, season, holidays, promotions, and product-specific behavior. Without a forecast, teams plan stock on intuition or on one aggregate average that hides product and store differences.

This project builds a forecasting system that answers one question: **how many units of a given product will this store sell on each of the next 7, 14, and 28 days?** It also shows where the forecasts are likely to be wrong and how much better they are than simple baselines.

Recorded sales are treated as a proxy for demand. Sales may under-record true demand when a product is out of stock, and the recommended dataset has no inventory, stockout, or supplier lead-time fields. The project therefore does not claim to measure lost demand or unconstrained demand.

## 2. Intended Business Use Case

- **Primary user:** a store planner or inventory analyst at a small or mid-sized retailer.
- **Decision supported:** how much stock to hold or replenish for individual products in individual stores over the next one to four weeks.
- **Intended users of the system:** planners and analysts (dashboard), internal data or operations systems (API), and the owner as learner and maintainer.
- **What the system gives:** historical sales patterns, point forecasts per product and store for several horizons, a comparison against baselines, error breakdowns by product and store, and model metadata.
- **What the system does not claim:** measured savings, revenue lift, reduced waste, or verified stockout reduction. No inventory or lead-time data is available in the recommended dataset. Any inventory scenario shown in the dashboard or case study must be labeled as a scenario with stated assumptions.

The datasets considered are not Indonesian. The business framing is a generic retail planning story, not a claim about a specific Indonesian company. Adaptation to local retail data is documented as an open question, not as an implemented feature.

## 3. Formal Forecasting Problem Definition

| Element | Definition |
|---|---|
| Target variable | Daily unit sales of an item in a store (M5 `sales`, unit sales, integer count) |
| Unit of measurement | Units sold per store, item, and day |
| Granularity | Product x store x day. Aggregations for reporting: per product across stores, per store across products, hierarchy totals |
| Frequency | Daily |
| Horizons | 7, 14, and 28 days ahead (28 matches the original M5 test horizon) |
| Forecast origin | A cutoff date T after whose observed history the forecast is made |
| Generation time | Once daily after the sales of day T are recorded, before day T+1 starts |
| Information available at prediction time | Sales history up to and including T, calendar and event tables known in advance, price information available at T, item and store metadata |
| Not available at prediction time | Future sales, future prices as observed later, future realized calendar adjustments not known at T, stockout flags, inventory levels, lead times |
| Forecast output | Point forecast for each series and horizon, plus model name and version |
| Scope of MVP series | Fixed M5 subset defined in Phase 1 before model evaluation (see section 5) |

### 3.1 Evaluation Strategy and Metrics

Primary metric: **WAPE** (Weighted Absolute Percentage Error), because it expresses total absolute error relative to total sales volume and is stable to calculate across many zero-sales series. It is the primary model-selection metric.

Secondary metrics: **MAE**, **RMSE**, **bias** (mean signed error relative to actuals), and **RMSSE** where a scaled measure is appropriate. Forecast performance is reported by horizon, by product or department segment, and by store segment, not only as one aggregate number.

Metric definitions and limitations:

- **MAE** = mean of absolute errors, in units. Easy to read, but dominated by high-volume series and does not compare across scales.
- **RMSE** = square root of mean squared error, in units. Penalizes large misses more than MAE.
- **WAPE** = sum of absolute errors divided by sum of actual sales. Undefined when total actual sales are zero; report that case explicitly.
- **Bias** = sum of (forecast minus actual), or its mean. Shows systematic over- or under-forecasting.
- **RMSSE** = root mean squared scaled error using the in-sample naive one-step error as scale. Needs care when the scale denominator is zero; zero-demand series need explicit handling.

Metrics are fixed before comparing candidate models. No single aggregate metric decides model selection. Selection also considers stability across backtest windows, error by segment, interpretability, inference cost, and reproducibility.

### 3.2 Temporal Validation

- Split chronologically. Never shuffle or randomly split time series.
- The original M5 test period (last 28 days of available training labels) is preserved as an untouched final holdout and used once for the final model only.
- Model development and selection use rolling-origin backtests inside the earlier history: multiple forecast origins, each forecasting the next 28 days, scored against actuals only after the origin.
- All preprocessing statistics, encodings, feature scalers, and feature definitions are fit on data available before each origin.
- A multi-step model uses one documented strategy: direct models per horizon, a single model with a horizon feature, or recursive prediction using only predictions, never future actuals. The MVP proposal is direct multi-horizon tree models or one direct model with horizon as a feature, to be confirmed in the experiment design.
- The calendar, price, and event inputs for a future day must be available before the origin. If a feature would only be known after the forecast is made, it is excluded or replaced by a forecast-safe version.

### 3.3 Baselines

Before any machine learning model, evaluate on identical series, origins, and horizons:

1. **Naive:** last observed daily sales carried forward.
2. **Seasonal naive:** the value from 7 days earlier (weekly seasonality).
3. **Moving average:** trailing mean over a fixed window, with the window chosen before comparison and documented.

A more complex model is selected only if it beats these baselines on pre-declared criteria with a meaningful, stable margin and acceptable operational cost.

## 4. MVP Scope

The MVP is deliberately narrow so every capability is implemented with understanding and verified. It delivers one end-to-end path:

1. Reproducible environment and repository foundation.
2. One approved dataset, M5, obtained locally from a public mirror following the owner's decision to skip competition participation. Keep it out of Git with [provenance, checksums, schema, and licensing caveats](data/M5_PROVENANCE.md) recorded.
3. Reproducible ingestion and preprocessing to Parquet, with data quality checks.
4. Exploratory analysis of demand patterns, weekday and seasonal behavior, intermittency, and zero sales, with charts and documented implications.
5. Temporal validation utilities and three baselines with backtest results.
6. Leakage-safe feature engineering and one gradient-boosted tree model family (LightGBM preferred, CPU friendly) compared with baselines on identical conditions, including feature importance and error analysis across segments.
7. Final selected model evaluated once on the preserved holdout, with an honest report whether or not it beats the baselines.
8. Reproducible training and inference pipeline, versioned artifacts with metadata and checksums.
9. FastAPI service with typed request validation, clear error handling for unknown products, stores, or horizons, and API tests.
10. Minimal Next.js dashboard with product and store selection, historical sales and forecast view, horizon choice, baseline comparison, and model metadata.
11. Local structured experiment reports, a consolidated comparison table, and owned documentation in English plus learning reports in Bahasa Indonesia.

### 4.1 Explicitly Out of Scope for the MVP

- Deep learning (LSTM, Transformer, neural networks) and any TensorFlow or PyTorch dependency.
- Automatic inventory optimization, reorder-point recommendations presented as verified, or savings claims.
- Multi-tenant accounts, authentication, billing, or production user management.
- Real-time streaming ingestion, microservices, Kubernetes, or cloud infrastructure.
- Automatic retraining daemons, production alerting, and complex monitoring platforms.
- No Indonesian dataset is claimed; the shortlisted public datasets are from the United States, Ecuador, Germany, and the United Kingdom.
- Mobile app, notification system, approval workflows, or chained store operations modules.
- Probabilistic forecasting as an MVP requirement. Forecast uncertainty is a later Phase 4/5 extension only after the core pipeline is validated, with coverage evaluation before any claim of calibration.
- Docker during early phases. Containerization is evaluated only in Phase 7 against native deployment.

## 5. MVP Dataset Subset Proposal

M5 is recommended (see `docs/data/DATASET_RESEARCH.md` and ADR-002). The full dataset is large for the target machine. Phase 1 will define one fixed, documented subset before any model performance is inspected:

- Store scope: one or two stores chosen by metadata only, fixed by ID.
- Product scope: all products in those stores for baseline benchmarking; for ML training, a fixed set of fast-moving or selected department items chosen by volume computed before the final holdout and never by holdout performance.
- Time scope: preserve at least three full years of history before the final holdout, including two full seasonal cycles if available.
- Subset selection is documented with its rationale and its threat to generalizability. Results from the subset are not presented as full-dataset M5 leaderboard results.

Exact IDs and row counts will be reported from actual data in Phase 1. No counts are invented in this proposal.

## 6. Technology Stack Proposal

| Area | Proposed | Why |
|---|---|---|
| Environment | uv, Python 3.15.3, `pyproject.toml`, `uv.lock` | Reproducible, fast, current stable Python with verified wheel availability for the core stack (see ADR-001) |
| Data processing | Polars or Pandas, NumPy, PyArrow, Parquet | CPU-friendly tabular handling; Parquet reduces memory footprint |
| EDA | Matplotlib, Seaborn, JupyterLab for exploration | Lightweight, free, reproducible figures |
| Statistical baselines | NumPy and simple Python functions | Transparent and easy to audit |
| Machine learning | LightGBM, scikit-learn utilities | Strong tabular performance on modest CPU; no deep learning needed |
| Experiment tracking | Structured experiment reports in `docs/experiments/` and `reports/metrics/` as JSON/CSV; MLflow only if complexity justifies it | Avoid infrastructure before necessity |
| Backend | FastAPI, Pydantic, Uvicorn | Typed contracts, simple serving |
| Frontend | Next.js, TypeScript, Tailwind CSS, pnpm, a lightweight chart library evaluated in Phase 6 | Minimal professional dashboard |
| Storage | CSV only as acquired raw data, Parquet processed, local joblib model artifacts plus JSON metadata, no database in MVP | Simplicity; SQLite/PostgreSQL only when justified |
| Testing and quality | Pytest, Ruff, type checking, GitHub Actions later with owner authorization | Reproducibility and review evidence |
| Deployment | Evaluate native Ubuntu VPS with Nginx and systemd versus Docker in Phase 7 | Docker only if justified |

Each major dependency is added only when its phase needs it and is recorded in the task report.

## 7. Success Criteria

These are proposed targets, not results. Actual outcomes will be recorded later.

### Technical success criteria

- `uv sync --locked` restores the environment on the target machine; documented setup works from a clean checkout.
- Data pipeline reproduces processed Parquet files from raw files with recorded checksums and passes schema and quality checks.
- Backtest utilities reject future leakage: tests prove that features for origin T use no data after T.
- All baselines and candidate models are scored on identical series, origins, and horizons with the same metric implementation.
- Primary, secondary, and segment metrics are reported for every substantive experiment; actual training and inference durations are recorded where measured.
- Selected model's holdout results are reported honestly, including whether any baseline was better.
- API contract tests pass for valid requests, invalid IDs, invalid horizons, and unavailable artifacts.
- A fresh process can load the versioned artifact and reproduce the same predictions for a fixed request.

### Model quality targets (proposed, to confirm before evaluation)

- The selected ML model achieves lower validation WAPE than the best seasonal naive baseline on the aggregate open-series backtest, and the improvement is consistent across at least two backtest origins. A clear negative or mixed result is reported as such rather than hidden.
- Forecast bias is reported and discussed; a model that is accurate on WAPE but strongly biased is not automatically preferred.
- Error analysis covers high-volume, low-volume, intermittent, and zero-sales series, with explicit handling of undefined denominators.

### Learning success criteria

- Owner can explain the problem definition, temporal validation, leakage risks, baseline choice, metric meanings, model selection trade-offs, and limitations in their own words.
- Learning reports in Bahasa Indonesia exist for each substantive task, with comprehension questions, one practical exercise, and reproduction steps.

### Business success criteria

- The dashboard demonstrates one honest planning workflow using real model outputs on the chosen dataset.
- No business impact is claimed without evidence. Inventory scenarios, if added later, are labeled as scenarios with assumptions.

## 8. Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Large M5 data exceeds memory on 8 GB machine | Medium | High | Fixed single-store subset, typed dtypes, Parquet, chunked processing, measure peak memory; Rossmann is a lighter fallback |
| Data access blocked because Kaggle rules were not accepted | Medium | High | Owner accepts rules once in Phase 1; never bypass access controls; raw data stays local |
| Data license misuse (committing or republishing raw data) | Low with controls | High | Verify the M5 competition terms before acquisition; keep raw data local and out of Git; check terms before publishing derived results |
| Leakage through rolling features or future calendar/price data | Medium | High | Feature availability table per feature, origin-based generation, automated leakage tests, independent QA |
| Misleading accuracy from aggregate metrics on sparse series | Medium | High | Pre-declared metrics, segment error analysis, report per-horizon and per-volume groups, handle zero denominators |
| No product-level data in fallback dataset | Low | Medium | MVP uses M5; Rossmann fallback is explicitly store-level only and requires owner approval for scope change |
| Overengineering (MLflow, Docker, deep learning) | Medium | Medium | ADRs, explicit out-of-scope list, simplicity gate |
| Demo data period differs from present day | Certain | Low | State clearly that this is a historical offline benchmark, not live production traffic; no production-readiness claim |
| Sales are censored by stockouts | High (unknown in data) | Medium | Document limitation; no unconstrained-demand claims; treat zero sales cautiously |
| Scope creep into inventory optimization | Medium | Medium | Inventory insight stays a labeled scenario; not an MVP deliverable |
| Owner cannot reproduce due to missing steps | Medium | High | Each task report includes exact commands and expected outputs; QA independently reproduces key steps |

## 9. Assumptions and Open Questions

Assumptions:

- The owner can access Kaggle with a free account and accept competition rules.
- The target machine is about 8 GB RAM or the current 16 GB machine; both should work with the subset strategy.
- CPU-only training is acceptable for the MVP.
- The portfolio is public, but raw competition data cannot be republished.

Open questions for the owner (Phase 0 approved on 2026-12-19; these are operational clarifications for Phase 1 and later):

1. Kaggle account availability and willingness to accept M5 competition rules in Phase 1.
2. Preference between M5 subset (recommended) and Rossmann fallback does not affect Phase 0 deliverables; only the recommendation needs approval.
3. Intended public deployment later: whether a live public demo is desired, subject to review of the exact M5 competition terms and whether they permit serving derived predictions publicly. No deployment in MVP until explicitly approved.

## 10. Documentation and Repository Structure

Target layout (directories are created when a phase has content for them; no empty placeholders):

```
intelligent-demand-forecasting/
  AGENTS.md
  README.md
  pyproject.toml          (Phase 1)
  uv.lock                 (Phase 1)
  .gitignore
  .env.example            (when configuration exists)
  configs/                (experiment and pipeline configs)
  data/
    README.md
    raw/                  (ignored, acquired locally)
    processed/            (ignored, reproducible Parquet)
  notebooks/              (exploration only)
  src/demand_forecasting/ (package)
  scripts/                (CLI entry points)
  tests/
  reports/
    figures/
    metrics/
  artifacts/              (ignored, versioned model files)
  docs/
    PROJECT_SPEC.md
    ARCHITECTURE.md
    ROADMAP.md
    TASKS.md
    PROGRESS.md
    LEARNING_GUIDE.md
    data/
    tasks/
    decisions/
    experiments/
    reviews/
    learning/
    milestones/
    deployment/
```

Documentation roles:

- `PROJECT_SPEC.md` (this file): what and why.
- `ARCHITECTURE.md`: how the system is structured.
- `ROADMAP.md`: phase sequence and exit criteria.
- `TASKS.md`: task backlog with acceptance criteria and status.
- `PROGRESS.md`: current state and latest actual results.
- `LEARNING_GUIDE.md`: learning sequence, checkpoints, and exercises.
- Task reports, experiment reports, ADRs, QA reviews, learning reports, and milestone summaries live in their own folders.

## 11. Task Report Template

Every completed task report under `docs/tasks/` follows the structure below. `docs/tasks/TEMPLATE.md` holds the copyable form.

1. Task Overview: ID, title, assigned agent, reviewer, status, objective, dependencies.
2. Problem and Context: what is solved, why it matters.
3. Relevant Concepts: ML, statistical, and software ideas needed to understand the task.
4. Technical Approach: chosen approach, alternatives, reasons, trade-offs.
5. Implementation Details: steps, files created and modified, key code, configuration, dependencies.
6. Reproduction Instructions: commands, environment, required data or artifacts, expected outputs.
7. Actual Results: execution results, metrics, visualizations, logs, interpretation. Never estimated numbers as actuals.
8. Testing and Validation: tests run, passed, failed, not executed, methodology, limitations.
9. Problems and Resolutions: issue, root cause, attempts, resolution, unresolved items.
10. QA Review: findings, severity, evidence, required corrections, verification, final status.
11. Learning Summary: what to understand, why it works, files to study, common mistakes, reproduction exercise.
12. Conclusion: outcome, limitations, next steps.

## 12. QA Strategy Summary

QA / Reviewer Portfolio independently reviews methodology, leakage, temporal validation, metrics, reproducibility, code quality, security, and documentation accuracy. Findings are classified Critical, High, Medium, or Low. Critical and High issues block completion. QA must execute or independently reproduce relevant checks and must not approve unexecuted tests or unsupported claims. Full details are in `docs/reviews/QA_STRATEGY.md`. Phase 0 passed independent review with documented non-blocking findings in `docs/reviews/QA_PHASE_0_REVIEW.md`.
