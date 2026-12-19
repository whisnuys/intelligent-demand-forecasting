# EXP-004: Adding Causal Origin-Week Price Features

Status: validation-only; [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md). Evidence: row `lgbm_lags_calendar_price` in `reports/metrics/ml_validation_metrics.csv`, `ml_validation_summary.json`. Run: `.venv/bin/python scripts/run_ml_validation.py`.

## Configuration

- Candidate `lgbm_lags_calendar_price`; tokens `history`, `identifiers`, `horizon`, `calendar`, `price` (37 features). Price features are `price_origin`, `price_change_4w`, `price_mean_4w`, `price_vs_mean_4w`, `price_missing`, using observed weekly price carried from at or before the origin week only.
- Same L2 regression objective, seed, rounds, rows, origins as EXP-003. No future observed price rows are used; future-price mutation is covered by the leakage test.
- Timings: four fits total 63.3723 s (mean 15.8431 s); mean inference 0.02852 s per 3,920-row origin; candidate wall time 65.7286 s.

## Actual Results

| Horizon | MAE | RMSE | WAPE | Bias | Relative bias | RMSSE |
|---:|---:|---:|---:|---:|---:|---:|
| 7 | 3.4941 | 6.0565 | 0.5313 | +0.3555 | +5.41% | 0.7490 |
| 14 | 3.5535 | 6.1081 | 0.5515 | +0.4437 | +6.89% | 0.7928 |
| 28 | 3.4901 | 5.9496 | 0.5467 | +0.3591 | +5.62% | 0.7816 |

Per-origin horizon-28 WAPE: 0.5458, 0.5567, 0.5505, 0.5336; relative bias +6.43%, +0.55%, +4.47%, +11.07%. RMSSE undefined rows = 0.

## Interpretation

- Compared with EXP-003 calendar-only: horizon-28 WAPE changes from 0.5476 to **0.5467** (absolute −0.0009, relative −0.17%); horizon-7 WAPE is slightly worse (0.5284 -> 0.5313) and horizon-14 is slightly worse (0.5494 -> 0.5515). MAE improves 3.4960 -> 3.4901 and RMSE improves 5.9658 -> 5.9496.
- Beats moving average at all four origins in horizon-28 WAPE, but **bias remains +5.62%, failing the 5% guard**, so it does not qualify.
- Price adds only a very small aggregate validation WAPE reduction and does not fix bias; EDA's observation that 99.08% of comparable price pairs are unchanged is consistent with this limited effect. It is not described as a major driver.
- The feature set is retained for EXP-005 only as an already-tested feature group; the incremental evidence is reported honestly.
