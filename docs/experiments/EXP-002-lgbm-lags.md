# EXP-002: LightGBM History + Identifier + Horizon Features (lags-only baseline)

Status: validation-only; [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md). Evidence: `reports/metrics/ml_validation_metrics.csv` rows for `lgbm_lags`, `ml_validation_summary.json` candidate entry. Run: `.venv/bin/python scripts/run_ml_validation.py`.

## Configuration

- Candidate name: `lgbm_lags`; feature tokens `history`, `identifiers`, `horizon` (21 history + 3 identifier + `horizon` = 25 features).
- Direct multi-horizon single model with horizon 1–28. Same seeds/config for every origin: `seed=42`, 300 boosting rounds, learning rate 0.05, 31 leaves, min data in leaf 50, feature fraction 0.9, bagging fraction 0.8 every round, L2 1.0, 8 CPU threads, deterministic row-wise, reproduction `regression` loss.
- Training grid: origin day 91, step 14, plus most recent permitted origin at `validation_origin − 28`; only training targets ≤ forecast origin. Four validation origins 1801/1829/1857/1885; 140 frozen series; 15,680 validation rows. Context loaded only through `d_1913`.
- Timings: four fits total 58.0838 s (mean 14.5209 s); mean inference 0.03312 s per 3,920-row origin; candidate wall time 60.2194 s.

## Actual Results

| Horizon | MAE | RMSE | WAPE | Bias (units) | Relative bias | RMSSE |
|---:|---:|---:|---:|---:|---:|---:|
| 7 | 3.9114 | 7.1802 | 0.5948 | +0.1521 | +2.31% | 0.8202 |
| 14 | 3.9243 | 7.0059 | 0.6091 | +0.3479 | +5.40% | 0.8512 |
| 28 | 3.9175 | 6.9353 | 0.6136 | +0.4205 | +6.59% | 0.8421 |

Per-origin horizon-28 WAPE: 0.6045 (1801), 0.6049 (1829), 0.6189 (1857), 0.6256 (1885). RMSSE undefined rows = 0.

## Interpretation

- History-only features beat naive (0.8304) and seasonal naive (0.6769) at horizon 28, but **lose to the moving-average 28 baseline (0.5754)** and also miss the bias guard (6.59% > 5%).
- Per-origin WAPE beats moving average only at origin 1801; not stable. Failure is informative: trees using only lags/rolling features cannot fully exploit the same trailing-level information as the explicit 28-day mean, and calendar weekday effects are omitted.
- Kept as documented negative experiment; not selected.

## Limitations

One store/140 fast-moving series; fixed hyperparameters, no tuning sweep; no holdout inspection.
