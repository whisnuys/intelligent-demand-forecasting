# EXP-003: Adding Target-Day Calendar, Event, and SNAP Features

Status: validation-only; [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md). Evidence: row `lgbm_lags_calendar` in `reports/metrics/ml_validation_metrics.csv`, `ml_validation_summary.json`. Run: `.venv/bin/python scripts/run_ml_validation.py`.

## Configuration

- Candidate: `lgbm_lags_calendar`; feature tokens `history`, `identifiers`, `horizon`, `calendar` (32 features). Adds target weekday, month, day-of-year, event type 1/2 codes, is-event flag, and state SNAP.
- Everything else identical to EXP-002: origins, 140 series, 15,680 rows, `regression` L2 objective, 300 rounds, seed 42, deterministic CPU settings. Calendar values come only from the known calendar table; origin features remain causal.
- Timings: four fits total 62.6456 s (mean 15.6614 s); mean inference 0.0289 s per 3,920-row origin; candidate wall time 64.5469 s.

## Actual Results

| Horizon | MAE | RMSE | WAPE | Bias | Relative bias | RMSSE |
|---:|---:|---:|---:|---:|---:|---:|
| 7 | 3.4751 | 5.9664 | 0.5284 | +0.3702 | +5.63% | 0.7487 |
| 14 | 3.5398 | 6.0463 | 0.5494 | +0.4602 | +7.14% | 0.7919 |
| 28 | 3.4960 | 5.9658 | 0.5476 | +0.3770 | +5.90% | 0.7820 |

Per-origin horizon-28 WAPE: 0.5504, 0.5575, 0.5463, 0.5363; relative bias by origin +7.89%, +1.43%, +3.21%, +11.17%. RMSSE undefined rows = 0.

## Interpretation

- Adding calendar/event/SNAP reduces horizon-28 WAPE from 0.6136 to **0.5476**, a 10.75% relative WAPE reduction versus EXP-002, and beats moving average (0.5754) at all four origins (4.83% relative aggregate improvement).
- Bias remains +5.90%, above the pre-declared absolute 5% guard. Under the selection rule it does **not** qualify despite lower WAPE. Bias is concentrated in origins 1801 and 1885; weekday effects are an important signal, but the L2 model systematically over-forecasts this selected catalogue.
- Negative/mixed evidence is disclosed; the next incremental experiment tests whether price adds value, and EXP-005 tests a zero-inflated count-like objective after observing the bias pattern.
