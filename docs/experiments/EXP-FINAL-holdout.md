# EXP-FINAL: Single Holdout Evaluation of the Frozen Selected Model

Status: holdout scored once on 2026-12-19 after freeze; [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md). Reproduce command: `.venv/bin/python scripts/run_final_evaluation.py` (the script deliberately refuses an implicit second run; explicit reproduction requires `DEMAND_FORECASTING_ALLOW_HOLDOUT_RERUN=1`). Evidence: `reports/metrics/holdout_*`, `reports/metrics/final_freeze.json`, `configs/final.json`.

## 1. Freeze and Protocol

- Selected model from validation: `lgbm_tweedie_calendar_price`, version `gbt-20261219-01`.
- Frozen config and code fingerprint: `ef95a0f5eed20922c5c7dbf0248f54d96d375366bba048aca25e8f4171b00d44`; frozen at `2026-12-19T16:03:47Z`; `configs/final.json` SHA-256 `11b740b022b4daa8229229946a3a94f75a71eba19171596c36100dacb1c29fbd`; 23 source files hashed. Freeze was written before any holdout scoring.
- Origin: `d_1913` (after last pre-holdout label; date 2016-04-24). Holdout target days `d_1914`–`d_1941`, dates **2016-04-25 through 2016-05-22**.
- Fit: 130 training origins from day 91 (step 14 plus exact latest allowed origin 1885), 509,600 rows; last training target day 1913. The feature context loaded sales only through `d_1913`. Holdout actuals were loaded separately only after forecast rows were produced; no holdout label was used for fitting, feature statistics, selection, or threshold choice.
- Identical rows: 140 series × 28 horizons = **3,920** forecast rows for each of selected model and three baselines. Baselines use the same origins/actuals and metric implementation.
- Measured runtime: fit 18.3289 s, inference 0.0359 s for 3,920 rows, total 22.29 s; peak RSS 587.02 MiB. One CPU host, 8 threads, seed 42, LightGBM 4.7.0, CPython 3.15.3.

## 2. Aggregate Holdout Metrics

| Model | Horizon | MAE | RMSE | WAPE | Bias (units) | Relative bias | RMSSE |
|---|---:|---:|---:|---:|---:|---:|---:|
| naive | 7 | 4.8827 | 7.7752 | 0.7327 | +1.7929 | +26.90% | 1.1305 |
| naive | 14 | 4.8133 | 7.7910 | 0.7109 | +1.6867 | +24.91% | 1.1118 |
| naive | 28 | 4.7536 | 7.7249 | 0.7143 | +1.8020 | +27.08% | 1.0783 |
| seasonal_naive | 7 | 3.9316 | 6.2345 | 0.5900 | −0.3051 | −4.58% | 1.0119 |
| seasonal_naive | 14 | 4.0337 | 6.4135 | 0.5958 | −0.4112 | −6.07% | 1.0251 |
| seasonal_naive | 28 | 4.0189 | 6.5194 | 0.6039 | −0.2959 | −4.45% | 0.9902 |
| moving_average | 7 | 3.5912 | 5.8089 | 0.5389 | −0.1472 | −2.21% | 0.8675 |
| moving_average | 14 | 3.6102 | 5.9151 | 0.5332 | −0.2533 | −3.74% | 0.8688 |
| moving_average | 28 | 3.5325 | 5.7709 | 0.5308 | −0.1380 | −2.07% | 0.8206 |
| **lgbm_tweedie_calendar_price** | **7** | **3.1899** | **4.8204** | **0.4787** | **+0.0655** | **+0.98%** | **0.8006** |
| **lgbm_tweedie_calendar_price** | **14** | **3.2655** | **5.0097** | **0.4823** | **+0.1496** | **+2.21%** | **0.8218** |
| **lgbm_tweedie_calendar_price** | **28** | **3.2267** | **4.9976** | **0.4848** | **+0.1608** | **+2.42%** | **0.7697** |

RMSSE undefined rows = 0 for all models on this catalogue. Total actual units = 26,088; selected forecast total = 26,718.43; absolute error sum = 12,648.56.

## 3. Segment Holdout Errors at Horizon 28 (WAPE)

| Segment | Selected model | Moving average | Naive | Seasonal naive |
|---|---:|---:|---:|---:|
| High volume (46) | **0.3684** | 0.4169 | 0.5523 | 0.4597 |
| Medium volume (47) | **0.6550** | 0.7049 | 0.9574 | 0.8084 |
| Low volume (47) | **0.8304** | 0.8368 | 1.1679 | 1.0581 |
| Regular (<50% zero, 117) | **0.4724** | 0.5207 | 0.6898 | 0.5899 |
| Intermittent (>=50% zero, 23) | 0.9929 | **0.9432** | 1.7159 | 1.1766 |
| FOODS | **0.3806** | 0.4269 | 0.5562 | 0.4663 |
| HOBBIES | **0.8141** | 0.8265 | 1.2522 | 1.0575 |
| HOUSEHOLD | **0.5700** | 0.6467 | 0.8061 | 0.6977 |
| FOODS_1 | 0.8063 | **0.7567** | 0.8925 | 0.9042 |
| FOODS_2 | **0.4634** | 0.5106 | 0.6745 | 0.6023 |
| FOODS_3 | **0.2401** | 0.3109 | 0.4257 | 0.3030 |
| HOBBIES_1 | **0.7783** | 0.7933 | 1.1672 | 1.0102 |
| HOBBIES_2 | 1.1741 | **1.1612** | 2.1077 | 1.5333 |
| HOUSEHOLD_1 | **0.5383** | 0.6271 | 0.7869 | 0.6546 |
| HOUSEHOLD_2 | **0.7168** | 0.7370 | 0.8947 | 0.8972 |

Selected model wins WAPE in every weekday group (Friday 0.4787, Monday 0.4638, Saturday 0.4333, Sunday 0.4383, Thursday 0.5479, Tuesday 0.5216, Wednesday 0.5703), but **moving average wins the intermittent segment and FOODS_1/HOBBIES_2**. This mixed segment evidence is disclosed; the headline aggregate win is real under the frozen metric but does not mean the model dominates every demand pattern.

## 4. Verdict and Limitations

- Headline holdout result: selected model WAPE h28 **0.4848** vs best baseline moving average **0.5308**, absolute improvement 0.0460 (8.66% relative), also lower MAE 3.2267 vs 3.5325 and RMSE 4.9976 vs 5.7709; relative bias +2.42% is modest in magnitude but positive.
- Holdout confirms validation evidence at aggregate level; it was not used to choose model, features, variance power, or thresholds, and no post-holdout changes were made to scoring code.
- Limitations: one store, 140 fast-moving series, historical 2011–2016 US data; zeros may be stockouts; no inventory/lead-time/unconstrained demand; segment failures; single holdout window has sampling variance; no business impact claim.

Artifact export after this single scoring is documented in the API-001 task report and EXP-FINAL companion `docs/experiments/MODEL_CARD.md`.
