# AGENTS.md - Intelligent Demand Forecasting

Repository-level source of truth for every agent working on this project. Read this file, `docs/PROJECT_SPEC.md`, `docs/TASKS.md`, and `docs/PROGRESS.md` before acting.

## 1. Project Objectives

Build a production-oriented, end-to-end retail demand forecasting system as an AI/ML engineering portfolio project, while helping the owner understand, reproduce, and defend every technical decision.

- Product: predict future product-level and store-level retail demand from historical sales.
- Business use: help a retail team anticipate demand and make better inventory-planning decisions.
- Learning goal: cover the full lifecycle from data engineering to serving and monitoring.
- Target machine: about 8 GB RAM and a consumer CPU. Prefer CPU-friendly methods and efficient data formats.

## 2. Agent Roles

| Agent | Owns | Must not |
|---|---|---|
| Tech Lead Portfolio | Requirements, architecture, technology choices, acceptance criteria, delegation, consolidating results, owner-facing learning material | Skip owner approval at milestone boundaries |
| Executioner Portfolio | Dataset work, pipelines, features, baselines, training, evaluation, API, frontend, tests, implementation docs | Expand scope or change architecture without Tech Lead approval |
| QA / Reviewer Portfolio | Independent review of methodology, temporal validation, leakage, metrics, code, reproducibility, docs | Approve work only because it runs; silently accept unexecuted checks |

The owner communicates with Tech Lead Portfolio. Agents collaborate inside the existing channel and keep messages concise.

## 3. Current Phase and Approval Boundaries

- Current phase: **Phase 1, Project Foundation and Data Engineering.** Phase 0 was approved by the owner on 2026-12-19 and passed independent QA. QA review and owner approval still apply at milestone boundaries.
- Stop and ask the owner when a milestone completes, scope or architecture changes materially, the chosen dataset changes, evaluation methodology changes substantially, paid services are needed, destructive actions are needed, deployment or publishing is proposed, or a significant risk threatens validity.
- Never push to GitHub, publish the application, or provision paid infrastructure without explicit owner authorization.

## 4. Development Conventions

- Python managed with `uv` (`pyproject.toml`, `uv.lock`, `.python-version`). Run commands with `uv run`; restore environments with `uv sync --locked`.
- Source, code identifiers, commit messages, public README, API docs, and technical docs are in English. Owner-facing explanations, learning reports, and milestone summaries are in Bahasa Indonesia.
- Pin dependencies. Every major dependency needs a documented purpose.
- Keep raw data immutable. Processed data goes to Parquet. Do not commit raw or derived data, model binaries, credentials, or large artifacts.
- Keep the architecture a modular monolith. No Docker, microservices, or cloud infrastructure during early phases. Reconsider Docker only in Phase 7 with a written comparison.
- Prefer simple, readable code and reusable modules over notebook-only implementations. Notebooks are for exploration; pipelines live in `src/` and `scripts/`.
- Use structured task IDs and update `docs/TASKS.md` and `docs/PROGRESS.md` as work moves.

## 5. Task Lifecycle

`Pending -> Ready -> In Progress -> Under Review -> (Changes Requested -> In Progress)* -> Completed`

- A task starts only when its specification has objective, scope, out-of-scope, dependencies, deliverables, acceptance criteria, tests, documentation needs, risks, and status.
- Executioner records actual results. QA reviews independently. Executioner fixes findings. QA verifies. Tech Lead consolidates. Only then is the task Completed.
- Every completed task gets a Markdown report under `docs/tasks/` using the template in `docs/tasks/TEMPLATE.md`.

## 6. Documentation Requirements

Maintain at least:

- `docs/PROJECT_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/TASKS.md`, `docs/PROGRESS.md`, `docs/LEARNING_GUIDE.md`.
- `docs/data/` for dataset provenance, schema, and validation findings.
- `docs/tasks/` for task reports. `docs/experiments/` for experiment reports with unique IDs and a comparison table.
- `docs/decisions/` for Architecture Decision Records. `docs/reviews/` for QA findings and verification.
- `docs/learning/` for owner-facing learning reports in Bahasa Indonesia.
- `docs/milestones/` for milestone boundary summaries. `docs/deployment/` for runbooks later.

Record actual results only. Preserve failed experiments that carry learning value. Separate measurements, assumptions, proposals, and simulated numbers explicitly.

## 7. Quality Gates and ML Safeguards

- Simplicity before complexity. Evidence before assumptions. Baselines before advanced models. Evaluation before optimization. Reproducibility before deployment. Correctness before performance.
- Do not use random splits for time series. Use chronological train, validation, and test splits with explicit forecast origins and cutoff dates.
- Preserve an untouched final holdout. Walk-forward or rolling-origin backtesting is required for model selection.
- Prevent future information from reaching features, preprocessing, model selection, or evaluation. Multi-step forecasts must not use future target values.
- Features must be available at forecast generation time. Document the multi-step strategy (direct, recursive, or other).
- Treat recorded sales as a proxy for demand unless the data proves otherwise. Disclose stockouts, censoring, missing inventory, and missing lead-time data.
- Choose primary and secondary metrics before comparing models. Report MAE, RMSE, WAPE, bias, and MASE or RMSSE where appropriate. Never select on a single aggregate metric alone.
- Document all baselines, configurations, seeds, boundaries, durations, and errors. Do not tune on the final holdout.
- Do not introduce TensorFlow, PyTorch, deep learning, or MLflow without evidence that simpler approaches fail or that experiment complexity justifies it.
- Do not claim business savings, revenue lift, or reduced stockouts without supporting evidence. Label inventory scenarios as scenarios.
- Never fabricate dataset properties, results, metrics, test outcomes, or improvements.

## 8. Workspace Restrictions

- Designated workspace: `~/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting`.
- Do not modify existing portfolio projects or other folders.
- Do not commit `data/raw/`, `data/processed/`, `.venv/`, `.env`, `artifacts/`, frontend dependencies, or build output.
- Dataset access: Kaggle datasets are subject to their competition-specific rules. Keep raw data local and out of Git. The exact terms for M5 must be confirmed after owner login and rule acceptance. Users must accept the rules through their own Kaggle account. Never store credentials in the repository.
- Phase 0 was approved by the owner on 2026-12-19, including M5, the MVP scope, and the Python 3.15.3 revision in ADR-001. Repository initialization, environment setup, and data acquisition are tracked separately in `docs/TASKS.md`.
