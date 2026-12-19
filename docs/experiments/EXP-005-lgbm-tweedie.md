# EXP-005: LightGBM Tweedie Objective on Calendar + Price Features

Status: validation-only incremental experiment; [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md). Evidence: row `lgbm_tweedie_calendar_price` in `reports/metrics/ml_validation_metrics.csv`, `ml_validation_summary.json`. Run: `.venv/bin/python scripts/run_ml_validation.py`.

## Motivation and Configuration

The three L2 candidates showed positive validation bias (EXP-002 +6.59%, EXP-003 +5.90%, EXP-004 +5.62%), consistent with a zero-inflated non-negative target where squared error overweights larger sales. After those validation results, one additional documented candidate changed only the loss to LightGBM Tweedie (`objective=tweedie`, `tweedie_variance_power=1.5`, log link), keeping the same 37 calendar/price features, seed 42, 300 rounds, 31 leaves, same origins and rows. No variance-power sweep was performed and the holdout was not touched.

Timings: four fits total 73.2726 s (mean 18.3181 s); mean inference 0.03439 s per 3,920-row origin; candidate wall time 75.4776 s. Full validation run of all four candidates total 269.9735 s, peak RSS 594.66 MiB.

## Actual Results

| Horizon | MAE | RMSE | WAPE | Bias | Relative bias | RMSSE |
|---:|---:|---:|---:|---:|---:|---:|
| 7 | 3.3725 | 5.9362 | 0.5128 | +0.1816 | +2.76% | 0.7434 |
| 14 | 3.4712 | 6.0335 | 0.5387 | +0.3290 | +5.11% | 0.7862 |
| 28 | 3.4734 | 6.0262 | 0.5440 | +0.2769 | +4.34% | 0.7793 |

Per-origin horizon-28: WAPE 0.5592 / 0.5537 / 0.5410 / 0.5234; relative bias +8.16% / −2.14% / +1.20% / +10.32%; RMSE 5.8877 / 6.3050 / 5.9515 / 5.9515. RMSSE undefined rows = 0.

## Selection Evidence

- Aggregate horizon-28 WAPE **0.5440** beats best baseline moving average **0.5754** by 0.03135 absolute (5.45% relative).
- Beats moving average at all four validation origins (0.5592<0.6257, 0.5537<0.5607, 0.5410<0.5698, 0.5234<0.5486): 4/4 >= required 2.
- Absolute relative bias 4.34% <= 5% guard.
- Among qualifying candidates it has the lowest WAPE. EXP-003 and EXP-004 had lower WAPE than moving average but failed the bias guard; Tweedie is the only qualifying ML candidate and is selected as `lgbm_tweedie_calendar_price` version `gbt-20261219-01`.

## Interpretation and Limitations

Tweedie reduces aggregate WAPE versus L2 price (0.5440 vs 0.5467) and cuts relative bias from +5.62% to +4.34%; RMSE is slightly worse than L2 price (6.0262 vs 5.9496), which is disclosed. Origin-level bias remains variable (+10.32% at 1885), and intermittent-series errors are not necessarily better than moving average (see EXP-006). Tweedie variance power 1.5 was a single sensible prior choice, not tuned. Holdout remained unscored until after the model/config freeze.
