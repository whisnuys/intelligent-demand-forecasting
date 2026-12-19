# Model Comparison and Selection Summary

Status: validation comparison and selection completed before freeze; holdout scored once after freeze. [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md). Machine-readable sources: `reports/metrics/comparison_validation.csv`, `reports/metrics/model_selection.json`, `reports/metrics/holdout_all_models_metrics.csv`, `reports/metrics/export_summary.json`.

## 1. Scope and Fairness

All model comparisons below use store `CA_1`, the frozen 140-series ML catalogue, validation origins `d_1801`, `d_1829`, `d_1857`, `d_1885`, direct horizons 1–28, and **15,680 very same rows per model**. Whole-store baseline results (3,049 series, 1,024,464 rows) are separate and are not used as ML comparators. The final holdout uses origin `d_1913` and window `d_1914`–`d_1941`, 3,920 rows per model.

## 2. Validation Comparison (Identical 140 Series × 4 Origins)

Horizon-28 metrics:

| Model | Family | WAPE h28 | MAE | RMSE | Bias (units) | Relative bias | RMSSE |
|---|---|---:|---:|---:|---:|---:|---:|
| naive | baseline | 0.8304 | 5.3016 | 9.4007 | +1.6353 | +25.61% | 1.1538 |
| seasonal_naive | baseline | 0.6769 | 4.3217 | 7.9380 | −0.1015 | −1.59% | 1.0404 |
| moving_average | baseline | 0.5754 | 3.6735 | 6.6643 | −0.2116 | −3.31% | 0.8173 |
| lgbm_lags | LightGBM L2 | 0.6136 | 3.9175 | 6.9353 | +0.4205 | +6.59% | 0.8421 |
| lgbm_lags_calendar | LightGBM L2 | 0.5476 | 3.4960 | 5.9658 | +0.3770 | +5.90% | 0.7820 |
| lgbm_lags_calendar_price | LightGBM L2 | 0.5467 | 3.4901 | 5.9496 | +0.3591 | +5.62% | 0.7816 |
| **lgbm_tweedie_calendar_price** | **LightGBM Tweedie** | **0.5440** | **3.4734** | **6.0262** | **+0.2769** | **+4.34%** | **0.7793** |

WAPE by cumulative horizon:

| Model | h7 | h14 | h28 |
|---|---:|---:|---:|
| naive | 0.7616 | 0.8103 | 0.8304 |
| seasonal_naive | 0.6337 | 0.6703 | 0.6769 |
| moving_average | 0.5581 | 0.5711 | 0.5754 |
| lgbm_lags | 0.5948 | 0.6091 | 0.6136 |
| lgbm_lags_calendar | 0.5284 | 0.5494 | 0.5476 |
| lgbm_lags_calendar_price | 0.5313 | 0.5515 | 0.5467 |
| lgbm_tweedie_calendar_price | 0.5128 | 0.5387 | 0.5440 |

Per-origin horizon-28 WAPE:

| Model | Origin 1801 | 1829 | 1857 | 1885 |
|---|---:|---:|---:|---:|
| naive | 0.8371 | 0.7859 | 0.9176 | 0.7821 |
| seasonal_naive | 0.7097 | 0.6609 | 0.6638 | 0.6753 |
| moving_average | 0.6257 | 0.5607 | 0.5698 | 0.5486 |
| lgbm_lags | 0.6045 | 0.6049 | 0.6189 | 0.6256 |
| lgbm_lags_calendar | 0.5504 | 0.5575 | 0.5463 | 0.5363 |
| lgbm_lags_calendar_price | 0.5458 | 0.5567 | 0.5505 | 0.5336 |
| lgbm_tweedie_calendar_price | 0.5592 | 0.5537 | 0.5410 | 0.5234 |

All RMSSE undefined-row counts are 0 for baseline/ML models on the 140-series catalogue; whole-store baseline RMSSE undefined rows are 84 at horizon 28 (see EXP-001).

## 3. Selection Against Pre-declared Criteria

- Best baseline: moving_average, WAPE 0.5754.
- `lgbm_lags`: does not beat baseline WAPE and bias exceeds guard -> not qualifying.
- `lgbm_lags_calendar` and `lgbm_lags_calendar_price`: lower WAPE and 4/4 origins better, but bias +5.90%/+5.62% exceed 5% guard -> not qualifying.
- `lgbm_tweedie_calendar_price`: lower WAPE, 4/4 origins better, absolute bias 4.34% <=5% -> **only qualifying candidate**; lowest qualifying WAPE -> selected `gbt-20261219-01`.
- Freeze fingerprint `ef95a0f5eed20922c5c7dbf0248f54d96d375366bba048aca25e8f4171b00d44`; frozen at `2026-12-19T16:03:47Z`, before holdout scoring.

## 4. Final Holdout (Scored Once After Freeze)

Origin `d_1913` = 2016-04-24 (forecast generation after that day); holdout targets `d_1914`–`d_1941` = 2016-04-25 through 2016-05-22; 3,920 rows per model; selected model fit on 130 training origins, 509,600 rows, only targets `<= d_1913`.

| Model | WAPE h7 | WAPE h14 | WAPE h28 | MAE h28 | RMSE h28 | Bias h28 | Relative bias h28 | RMSSE h28 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| naive | 0.7327 | 0.7109 | 0.7143 | 4.7536 | 7.7249 | +1.8020 | +27.08% | 1.0783 |
| seasonal_naive | 0.5900 | 0.5958 | 0.6039 | 4.0189 | 6.5194 | −0.2959 | −4.45% | 0.9902 |
| moving_average | 0.5389 | 0.5332 | 0.5308 | 3.5325 | 5.7709 | −0.1380 | −2.07% | 0.8206 |
| **lgbm_tweedie_calendar_price** | **0.4787** | **0.4823** | **0.4848** | **3.2267** | **4.9976** | **+0.1608** | **+2.42%** | **0.7697** |

Selected model beats moving average by 0.0460 WAPE absolute at horizon 28 (8.66% relative) and wins all three cumulative horizons and all four baselines. Segment exceptions are reported in EXP-FINAL-holdout: intermittent segment (0.9929 vs 0.9432) and departments FOODS_1/HOBBIES_2 favor moving average. No model/feature/threshold changes were made after observing holdout.

## 5. Bundle Metrics

`artifacts/mvp/bundle.json` contains 21 validation-only metric entries (7 models × horizons 7/14/28) from the identical 140-series validation comparison above. Its SHA-256 sidecar verifies exact JSON bytes. Holdout metrics remain in reports/metadata only and are not embedded as bundle `metrics`.
