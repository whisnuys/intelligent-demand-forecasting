# EVAL-001 - Metric Utilities and Benchmark Report

## Task Overview

- Task ID: EVAL-001
- Task title: Evaluation metric utilities and consolidated benchmark table
- Assigned agent: Executioner Portfolio
- Reviewer: QA / Reviewer Portfolio
- Status: Completed
- Objective: Provide correct, tested metrics and transparent comparison reporting.
- Dependencies: BASE-001.

## Problem and Context

WAPE, RMSSE, and bias have zero-denominator and zero-scale edge cases. Reporting only one aggregate number can mislead on sparse demand. A shared metric implementation and report table keep every model comparison consistent.

## Relevant Concepts

MAE, RMSE, WAPE, mean bias, relative bias, RMSSE with naive one-step scaling, undefined counts for zero actual sum and zero scale, cumulative horizons, segment weighting.

## Technical Approach

- Selected: pure NumPy `compute_metrics` returning values plus counts and undefined row counts; cumulative horizon 7/14/28 tables; segment breakdowns via shared reporting module.
- Alternatives: sklearn metric shortcuts (less transparent for zero denominator/RMSSE semantics), row-level percentage errors (unstable near zero).
- Decisions: WAPE undefined with null when actual sum is zero; RMSSE excludes zero-scale rows and reports how many; bias is mean(forecast − actual), also relative bias.

## Implementation Details

- Files created: `src/demand_forecasting/evaluation/metrics.py`, `evaluation/reporting.py`, `tests/test_metrics.py`, reports `docs/experiments/EXP-001-baselines.md`, `docs/experiments/COMPARISON.md`.
- Key functions: `compute_metrics(actual, forecast, scale=None)`, `wape`, `metric_table`, `build_all_breakdowns`, `overall_horizon_wapes`.
- Dependencies: NumPy, Pandas already pinned.

## Reproduction Instructions

```sh
.venv/bin/pytest -q tests/test_metrics.py tests/test_splits_baselines.py
```

## Actual Results

- Hand-computed test: actual `[1,2,3,4]`, forecast `[1,1,4,2]`, scale `[1,1,4,4]` yields MAE 1.0, RMSE √1.5, WAPE 0.4, bias −0.5, relative bias −0.2, RMSSE 0.75; 4 defined scale rows.
- Zero-actual test: WAPE and relative bias are `None`, while MAE/RMSE/bias remain defined.
- RMSSE zero-scale test: 1 undefined row out of 3, defined rows 2; all-zero scale returns `None` with 2 undefined.
- Baseline tables report 0 undefined WAPE rows and record 84 undefined RMSSE rows at whole-store horizon 28 (constant/zero-scale series).
- Consolidated comparison actuals: `reports/metrics/comparison_validation.csv`; baseline tables under `reports/metrics/baselines_*`.

## Testing and Validation

- Tests executed: hand-calculation, zero actual denominator, zero scale, empty input, mismatched lengths, negative/non-finite values. All passed in local suite.
- Not executed: independent QA recomputation; statistical significance testing (not claimed).
- Remaining limitation: aggregate WAPE is dominated by high-volume actuals by construction; segment tables and bias guard are required.

## Problems and Resolutions

- Initial hand-written expected bias in the test was −0.25; recomputation gave −0.5 because errors sum to −2 over 4 rows. Corrected the test expectation, not the implementation. WAPE helper expectation likewise corrected to 0.5.
- Pandas strict typing noise for DataFrame `.loc` scalar extraction was handled with typed casts and helper records.

## QA Review

- Reviewer: QA / Reviewer Portfolio
- Findings: Verified common evaluation rows, WAPE and RMSSE calculations, and the denominator-zero tests.
- Final review status: [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md).

## Learning Summary

See [BASELINES_AND_METRICS_LEARNING.md](../learning/BASELINES_AND_METRICS_LEARNING.md). Main lesson: define metric edge cases before comparing models, and report counts of undefined cases.

## Conclusion

- Outcome: metric utilities and consolidated benchmark tables implemented and tested; actual baseline metrics reported.
- Limitation: zero sales may be censored demand; metrics measure recorded unit sales only.
- Next: ML-001 feature engineering and ML-002 candidates on the same rows.
