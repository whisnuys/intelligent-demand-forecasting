# Laporan Task - PLAN-001 Phase 0 Discovery and Planning

## Task Overview

- Task ID: PLAN-001
- Task title: Phase 0 discovery and planning package
- Assigned agent: Executioner Portfolio (author). Tech Lead Portfolio owns consolidation and presentation in the collaboration model.
- Reviewer: QA / Reviewer Portfolio (QA-001)
- Status: Completed on 2026-12-19 after owner approval and independent QA review.
- Objective: prepare a complete, evidence-based Phase 0 proposal without starting implementation.
- Dependencies: none

## Problem and Context

The owner wants a credible, reproducible AI/ML portfolio project and learning experience in retail demand forecasting. Phase 0 turns that request into concrete decisions: business problem, forecasting definition, dataset recommendation, MVP scope, architecture, technology rationale, validation and metrics, roadmap, backlog, learning plan, QA strategy, and risks. It prevents premature implementation and scope creep.

## Relevant Concepts

Problem framing, sales versus demand, forecast granularity and horizon, temporal validation, data leakage, baseline benchmarking, WAPE and related metrics, dataset licensing, reproducible environments, modular architecture, experiment documentation, model versioning, native versus container deployment evaluation. Intuitive explanations are in `docs/learning/PHASE_0_LEARNING_REPORT.md`.

## Technical Approach

Selected: document-as-code proposal based on the owner's master instructions and primary dataset sources. Alternatives such as starting environment setup or downloading data now were rejected because the owner explicitly requires Phase 0 approval before implementation. Dataset comparison covered M5, Favorita, Rossmann, and Online Retail II; M5 is recommended with a fixed subset. Architecture is a modular monolith with FastAPI and Next.js and no Docker during early phases. Trade-offs: M5 is heavier than Rossmann but is the only candidate supporting product-level and store-level demand with rich covariates; subsetting keeps it feasible.

## Implementation Details

Files created (all documentation or repository metadata; no application code):

- `AGENTS.md`, `README.md`, `.gitignore`
- `docs/PROJECT_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/TASKS.md`, `docs/PROGRESS.md`, `docs/LEARNING_GUIDE.md`
- `docs/data/DATASET_RESEARCH.md`, `docs/data/README.md`, `docs/data/raw/README.md`, `docs/data/processed/README.md`
- `docs/decisions/ADR-001` to `ADR-006`
- `docs/reviews/QA_STRATEGY.md`
- `docs/learning/PHASE_0_LEARNING_REPORT.md`
- `docs/milestones/M0_PHASE_0_PROPOSAL.md`
- `docs/tasks/TEMPLATE.md`, `docs/tasks/PLAN-001-phase-0.md`
- `artifacts/README.md`

Files modified: none existing (the designated folder was empty).
Configuration changes: none.
Dependencies introduced: none.

## Reproduction Instructions

Environment: any text reader. No installation required.

```sh
cd "$HOME/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting"
find docs -type f | sort
wc -l AGENTS.md README.md docs/*.md docs/*/*.md
```

Expected outputs: the documentation tree listed above. No runtime artifacts are expected.

Primary sources used during research were accessed on 2026-12-17 through public web pages. No dataset was downloaded and no metric was computed.

## Actual Results

- Deliverables: Phase 0 documentation package created in the designated workspace.
- Environment observed: macOS x86_64, 16 GB RAM, 8 logical CPU, Python 3.15.3, `uv` not installed, no existing Git repository in the workspace.
- Dataset research: M5 properties verified from its Kaggle page and peer-reviewed IJF papers; Favorita and Rossmann properties partly from secondary sources and labeled as needing verification; Online Retail II verified from UCI page. Source URLs and access date recorded in the dataset research file.
- Experiments: none.
- Metrics: none. No model accuracy, business impact, or production-readiness claim is made.
- Repository initialization: deferred to Phase 1. No Git commit, no remote, no push.

## Testing and Validation

- Content and link validation run by author: file existence, internal Markdown links, JSON syntax where applicable. See final completion note in channel for actual command results.
- Independent QA reproduced the documentation and source checks described in [QA-001](../reviews/QA_PHASE_0_REVIEW.md).
- Tests not executed: all software, data, and model tests, because no implementation exists.

## Problems and Resolutions

- Several dataset counts for Favorita and Rossmann are not on pages that could be retrieved directly during research (rate limits or secondary mirrors). Resolution: primary facts are separated from secondary leads and every unchecked figure is labeled for Phase 1 verification.
- Host Python is 3.15.3 and uv is absent. Initial proposal pinned Python 3.12 conservatively. On 2026-12-19 the owner asked why not a newer version; wheel checks showed the planned core stack supports CPython 3.15.3 on macOS x86_64, so ADR-001 was revised to Python 3.15.3. Actual install remains to be verified in ENV-001.
- No unresolved implementation problems exist because implementation has not begun.

## QA Review

- Reviewer: QA / Reviewer Portfolio
- Verdict: Pass with documented non-blocking findings. QA confirmed all 22 planning items, internal links, the temporal validation design, and the package metadata for CPython 3.15.3.
- Findings: 3 Medium and 4 Low. DATA-001 will verify M5 files, sizes, and competition terms. ENV-001 will exercise the pinned environment. Package compatibility for later phases and the code license remain open.
- Evidence and follow-up: [QA-001 review](../reviews/QA_PHASE_0_REVIEW.md).

## Learning Summary

- Understand why temporal validation is mandatory and how rolling origins work.
- Understand the difference between recorded sales and true demand, and why M5 cannot prove unconstrained demand.
- Be able to calculate MAE, RMSE, bias, and WAPE on a tiny example and explain their limitations.
- Understand why baselines come before gradient boosting and why model selection uses more than one aggregate metric.
- Files to study are listed in `docs/learning/PHASE_0_LEARNING_REPORT.md` section 11.
- Common mistakes: random splits for time series, using future prices or future actuals as features, choosing model on the final holdout, claiming business savings without evidence.
- Practical exercise: manual metric calculation and explaining leakage in a rolling feature.

## Conclusion

Phase 0 is complete. The owner approved M5, the MVP scope, and the revised CPython 3.15.3 environment. Independent review passed. Phase 1 begins with ENV-001; DATA-001 then verifies the M5 terms and files before preprocessing. Model experiments remain scheduled for later phases.
