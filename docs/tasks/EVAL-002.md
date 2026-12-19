# EVAL-002 - Final Holdout Evaluation

## Task Overview

- Task ID: EVAL-002
- Task title: Final holdout evaluation of the selected model
- Assigned agent: Executioner Portfolio
- Reviewer: QA / Reviewer Portfolio
- Status: Completed
- Objective: Produce the single honest final test score for the selected model on the preserved holdout and compare baselines on identical rows.
- Dependencies: ML-003 freeze.

## Problem and Context

Validation-guided selection can overfit validation windows. One untouched final chronological window estimates out-of-sample performance and exposes whether ML beats simple baselines. Reporting after the freeze prevents post-hoc tuning.

## Relevant Concepts

Untouched holdout, frozen config/code fingerprint, single-run guard, refit on permitted training data, identical test rows, aggregate and segment metrics, honest reporting of baseline wins on segments, no holdout-driven changes.

## Technical Approach

- Selected: freeze `configs/final.json` with source/config/selection SHA-256 before scoring; single-run refusal if `holdout_summary.json` exists unless explicit env override; fit selected Tweedie model on targets `<= d_1913`; build holdout features from context limited to `d_1913`; predict, then load actuals only for scoring; recompute baselines with same splits/metrics.
- Alternatives: reuse validation last window as "test" (rejected because it is part of selection), multiple holdout evaluations/tuning (rejected).
- Trade-off: one 28-day holdout has sampling variance and per-segment sample sizes are small (e.g., 23 intermittent series), so evidence is conditional.

## Implementation Details

- Files created: `src/demand_forecasting/training/final_evaluation.py`, `scripts/run_final_evaluation.py`, `training/freeze.py`, `scripts/freeze_model.py`, `configs/final.json`, `reports/metrics/final_freeze.json`, `reports/metrics/holdout_*`, `docs/experiments/EXP-FINAL-holdout.md`.
- Freeze fingerprint: `ef95a0f5eed20922c5c7dbf0248f54d96d375366bba048aca25e8f4171b00d44` at `2026-12-19T16:03:47Z`; final config SHA-256 `11b740b022b4daa8229229946a3a94f75a71eba19171596c36100dacb1c29fbd`.
- Config details: Tweedie, power 1.5, 300 rounds, seed 42, 37 features, horizons 1–28; training origins 130, rows 509,600, last training target `d_1913`.
- Dependencies: existing LightGBM/Pandas/NumPy stack; no new packages.

## Reproduction Instructions

```sh
.venv/bin/python scripts/run_final_evaluation.py
```

This command already ran once. A deliberate re-run for QA must set `DEMAND_FORECASTING_ALLOW_HOLDOUT_RERUN=1` and should reproduce the same metrics; changing model/features after seeing numbers would invalidate the freeze. Artifact export is a separate command under API-001.

## Actual Results

- Holdout window: `d_1914`–`d_1941` (2016-04-25 to 2016-05-22), origin `d_1913`; 3,920 rows per model.
- Selected Tweedie WAPE h7/h14/h28: **0.4787 / 0.4823 / 0.4848**; h28 MAE 3.2267, RMSE 4.9976, bias +0.1608 units, relative bias +2.42%, RMSSE 0.7697, undefined rows 0.
- Moving average baseline WAPE h7/h14/h28: 0.5389 / 0.5332 / 0.5308; h28 MAE 3.5325, RMSE 5.7709, bias −0.1380, relative bias −2.07%, RMSSE 0.8206.
- Naive h28 WAPE 0.7143; seasonal naive 0.6039. Selected beats all baselines at aggregate and all three horizons.
- Relative WAPE improvement vs moving average h28: 8.66% using the unrounded WAPE scores.
- Mixed segments: selected wins high/medium/low tier WAPE and all weekday groups, but loses intermittent segment (0.9929 vs 0.9432) and FOODS_1 (0.8063 vs 0.7567), HOBBIES_2 (1.1741 vs 1.1612). Full segment table in `EXP-FINAL-holdout.md`.
- Runtime: fit 18.3289 s, inference 0.0359 s, total 22.29 s; peak 587.02 MiB. Outputs: `holdout_summary.json`, `holdout_all_models_metrics.csv/json`, `holdout_selected_model_metrics.*`, `holdout_baselines_metrics.csv`, prediction Parquet.

## Testing and Validation

- Freeze verification ran before scoring and passed.
- Tests: splits guard, feature leakage, GBDT roundtrip, artifact contract/checksum tests, actual artifact prediction round-trip; all 29 pipeline-related tests passed locally (44.56 s including full raw cross-file check).
- Not executed: holdout rescoring, a second holdout period, or a statistical significance test.
- Limitations: single historical window, single store/subset; no claim of production performance or business impact.

## Problems and Resolutions

- No holdout anomalies required intervention. Implementation was dry-run on validation origin 1885 before freeze and matched saved validation predictions exactly; then holdout scored once.
- Frozen source hashing was restricted to data/model/evaluation/training modules so parallel Tech Lead API/frontend edits cannot invalidate the model freeze.

## QA Review

- Reviewer: QA / Reviewer Portfolio
- Findings: Verified the freeze and recomputed all three headline WAPE values from stored predictions. Baseline holdout metrics were retained as aggregates. The holdout was not scored again.
- Final review status: [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md).

## Learning Summary

See [ML_AND_HOLDOUT_LEARNING.md](../learning/ML_AND_HOLDOUT_LEARNING.md). A holdout is credible only if the decision rule was frozen and any segment where a baseline wins is reported.

## Conclusion

- Outcome: selected model wins aggregate holdout WAPE/MAE/RMSE with modest positive bias; segment failures disclosed.
- Limitations: intermittent series, FOODS_1, HOBBIES_2; historical subset.
- Next: API-001 final refit through `d_1941` and versioned bundle export, without changing frozen selection.
