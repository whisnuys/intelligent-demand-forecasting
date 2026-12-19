# QA and Review Strategy

Status: Phase 0 strategy approved by owner on 2026-12-19. This document describes how QA / Reviewer Portfolio will review the project. It is not a review result. The PLAN-001 review outcome is recorded in [QA-001](QA_PHASE_0_REVIEW.md).

## 1. Independence and Principles

- QA is independent and critical. It does not approve work merely because code runs or a page looks good.
- QA reviews methodology and software quality with equal weight for ML work.
- Findings require evidence: file path, command output, metric recomputation, or concrete source.
- QA must not silently approve unexecuted tests, unverifiable claims, or fabricated results.
- QA can execute tests and experiments independently, using the same locked environment and recorded commands.
- The owner receives QA findings summarized by the Tech Lead in the channel; blocking findings prevent task completion.

## 2. Severity Model

| Severity | Meaning | Required action |
|---|---|---|
| Critical | Wrong or fabricated results, severe leakage, data loss, secret exposure, illegal data handling | Stop affected work immediately, fix, re-review |
| High | Incorrect temporal validation, invalid metric, unfair model comparison, unreproducible core result, missing required QA gate | Block task completion until fixed and verified |
| Medium | Maintainability or documentation gaps that risk wrong interpretation or future defects | Resolve or document with explicit risk and follow-up |
| Low | Minor clarity, style, or non-blocking improvement | Track and address when practical |

Critical and High findings must be resolved before a task can be Completed. Other unresolved findings must be documented with risk and follow-up actions.

## 3. Review Gates by Phase

### Phase 0

- Check every required Phase 0 deliverable exists and addresses the owner's 22 items.
- Verify primary dataset sources and mark secondary-only claims.
- Check scope is realistically narrow; out-of-scope list explicit.
- Check validation and metric strategy is scientifically sound.
- Check no implementation, installation, data download, or fabricated measurements occurred.
- Check documentation consistency across files.

### Phase 1 (Data Engineering)

- Environment restores from lock file on a clean environment.
- Raw data provenance, checksums, and license handling verified; raw data absent from version control.
- Validation checks catch schema, duplicates, dates, identifiers, missing values, extremes, zero share.
- Processed Parquet reproducible; row counts and aggregates preserved where expected.
- Subset selection documented and independent of final holdout outcomes.

### Phase 2 (EDA)

- Figures reproducible from code or notebook with deterministic inputs.
- Claims supported by data and not causal when only observational.
- Findings connect to modeling implications.
- Subset limitations disclosed.

### Phase 3 (Baselines and Metrics)

- Temporal split code has explicit origins and dates; final holdout untouched.
- Metric implementations checked against hand-computed examples and edge cases.
- Baselines evaluated on identical series, dates, and horizons.
- No future information in any baseline input.

### Phase 4 (Features, ML, Evaluation)

- Feature availability table complete for every feature.
- Automated leakage tests; manual audit of lag, rolling, calendar, price, and categorical features.
- Multi-step strategy boundaries checked at horizon 1 and 28.
- Baseline and model conditions equivalent; no tuning on final holdout.
- Experiments reproducible from configs; seeds, environment, timings recorded.
- Model selection follows pre-declared criteria; negative results disclosed.
- Final holdout scored once after freeze; QA verifies no later changes driven by holdout.

### Phase 5 (Pipeline and Serving)

- Fresh environment runs training and inference reproduction steps.
- Artifact metadata, checksums, version loading, and failure modes verified.
- API validation and error paths tested; predictions match offline inference.
- No secret or internal path leakage in responses.

### Phase 6 (Dashboard)

- Numbers displayed match API responses for selected cases.
- History and forecast are clearly distinguished.
- Empty, loading, and error states work; no fake placeholder data.
- Usability and accessibility basics checked.

### Phase 7 (MLOps and Deployment, gated)

- Tracking justified with evidence.
- Monitoring calculations tested; no automatic production-readiness claim.
- Deployment comparison documented; only owner-approved actions taken.
- Security, reverse proxy, process restart, rollback, and monitoring runbooks checked.

### Phase 8 (Portfolio)

- Every README and case study metric traceable to stored experiment reports.
- Commands reproduce from clean setup.
- Limitations and dataset provenance clear.
- No inflated business impact.

## 4. Required Review Output

QA writes reviews under `docs/reviews/`, for example `QA_PHASE_0_REVIEW.md`. Each report contains scope, files reviewed, method, findings table with severity and evidence, unverified items, verdict (pass, pass with documented non-blocking findings, or changes requested), and verification of earlier findings.

## 5. Reproduction Standards

QA independently reruns key commands from the task report and compares to recorded outputs. Where a full rerun is impractical, QA states exactly what was and was not reproduced. Random seeds and environment versions must be present for any stochastic procedure. Tolerance for numeric differences must be stated when reproducible nondeterminism exists.
