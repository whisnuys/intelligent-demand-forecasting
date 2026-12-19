# BASE-001 - Temporal Backtest and Baseline Models

## Task Overview

- Task ID: BASE-001
- Task title: Temporal backtest engine and baseline forecasts
- Assigned agent: Executioner Portfolio
- Reviewer: QA / Reviewer Portfolio
- Status: Completed
- Objective: Establish honest, reproducible temporal benchmarks before ML.
- Dependencies: EDA-001, EVAL-001 metric utilities (implemented jointly).

## Problem and Context

Without a clean temporal backtest and transparent baselines, ML gains can be fabricated by leakage or unfair row selection. The baseline benchmark defines the bar, the exact origins/dates, and the rows every later candidate must reuse.

## Relevant Concepts

Rolling-origin validation, cutoff/origin semantics, direct horizons, naive and weekly seasonal naive, trailing moving average, identical evaluation rows, zero-sales history, non-overlapping validation windows, untouched holdout.

## Technical Approach

- Selected: vectorised NumPy baseline functions, explicit origin validation in `evaluation/splits.py`, one long prediction frame per scope with actual/forecast/horizon/target day/RMSSE scale, then shared metric tables.
- Alternatives: recursive one-step looping (unnecessary for simple baselines), using M5's original validation file only (would not free recent labels for rolling origins), shuffled splits (rejected).
- Reasons: direct vectorisation is auditable and fast on CPU; same code path for all baselines.
- Trade-off: validation uses fixed origins spaced 28 days, not every possible day; this was fixed before seeing results.

## Implementation Details

- Files created: `src/demand_forecasting/models/baselines.py`, `src/demand_forecasting/evaluation/splits.py`, `evaluation/backtest.py`, `training/baseline_experiment.py`, `scripts/run_baselines.py`, tests `test_splits_baselines.py`.
- Configuration: `configs/backtest.json` (origins, horizon, baselines, segments).
- Dependencies: NumPy, Pandas, PyArrow already pinned for data phase.
- Holdout guard tests reject origins/targets reaching `d_1914`; `baseline_experiment` loads only `max_day=1913`.

## Reproduction Instructions

```sh
.venv/bin/python scripts/run_baselines.py
.venv/bin/pytest -q tests/test_splits_baselines.py
```

Expected primary baseline numbers are in `docs/experiments/EXP-001-baselines.md`: whole-store WAPE h28 moving average 0.7567; ML subset 0.5754.

## Actual Results

- Whole store: 1,024,464 prediction rows; all-store timings 5.8490 s; naive/seasonal/moving average WAPE h28 1.0376/0.8857/0.7567.
- ML 140-series catalogue: 15,680 rows per model; naive/seasonal/moving average WAPE h28 0.8304/0.6769/0.5754.
- Moving average wins at all four origins on whole store; detailed per-origin and segment tables are in `baselines_all_store_metrics.csv` and `baselines_ml_subset_metrics.csv`.
- Holdout was not loaded or scored in this task.

## Testing and Validation

- Tests executed: hand-calculated baseline arrays, seasonal index check, zero-value history, zero-length history error, short-series error, holdout overlap rejection, training-origin boundary test.
- Passed: pytest suite includes `test_splits_baselines.py`; see final test run in task summary.
- Not executed: independent QA reproduction, every-origin dense backtest (outside pre-declared design).
- Limitation: baselines do not forecast uncertainty; M5 subset only.

## Problems and Resolutions

- Initial training grid left a 2-day gap before some cutoffs because origins were spaced 14 days from day 91. Fixed `training_origins` to append `fit_origin - horizon` when absent; tests updated. This occurred before freeze and validation models were rerun.
- `pd.DataFrame.columns` type mismatch in strict mypy was resolved by numeric conversion.

## QA Review

- Reviewer: QA / Reviewer Portfolio
- Findings: Verified the three baseline definitions, the predeclared 28-day moving average, and the matched validation rows.
- Final review status: [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md).

## Learning Summary

See [BASELINES_AND_METRICS_LEARNING.md](../learning/BASELINES_AND_METRICS_LEARNING.md). Main lesson: a simple trailing mean is a serious benchmark, and comparing models requires identical rows and origins.

## Conclusion

- Outcome: backtest engine and all three baselines completed with actual metrics and tests.
- Limitations: descriptive subset benchmark; no causal/business impact claim.
- Next: EVAL-001 consolidated metric tests/table and ML-001 features using the same origins/rows.
