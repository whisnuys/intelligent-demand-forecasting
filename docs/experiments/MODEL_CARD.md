# Model Card: lgbm_tweedie_calendar_price (gbt-20261219-01)

Status: actual MVP model artifact exported 2026-12-19; [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md).

## Intended Use

- Estimate daily unit sales per product and store for the next 1–28 days in the fixed M5 benchmark subset.
- Serve point forecasts for 140 supported `CA_1` items through the batch snapshot `artifacts/mvp/bundle.json`; planners compare with stored validation baselines and inspect historical sales.
- Not intended for automated ordering, safety stock, dynamic pricing, promotion causal decisions, or claims of lost-demand recovery. M5 has no inventory/stockout/lead-time fields.

## Model and Training

| Item | Details |
|---|---|
| Family | LightGBM 4.7.0 gradient-boosted trees, CPU-only |
| Objective | Tweedie, variance power 1.5, log link |
| Strategy | One direct multi-horizon model with explicit `horizon` 1–28 |
| Features | 37: 21 causal history/rolling, 3 identifier codes, horizon, 7 target calendar/event/SNAP, 5 causal carried-price features |
| Categorical | `item_code`, `dept_code`, `cat_code`, `target_event_type_1_code`, `target_event_type_2_code` |
| Hyperparameters | 300 rounds, learning rate 0.05, 31 leaves, min data leaf 50, feature fraction 0.9, bagging 0.8 each round, lambda L2 1.0, 8 threads, deterministic row-wise, seed 42 |
| Post-processing | Predictions clipped to non-negative; export values rounded to 6 decimal places |
| Validation training | 91 starting origin, step 14 days plus exact latest origin; 4 origins, retrain per origin; targets never after forecast origin |
| Final holdout model | Fit origins up to 1885, 130 training origins, 509,600 rows, last target `d_1913` |
| Export model | Fit through last labelled day `d_1941` after holdout scoring: 132 training origins, 517,440 rows, last target `d_1941`; fit 17.9209 s, inference 0.0207 s for 3,920 rows |
| Version | `gbt-20261219-01`; freeze fingerprint `ef95a0f5eed20922c5c7dbf0248f54d96d375366bba048aca25e8f4171b00d44` |

## Evaluation

The holdout scores come from the fit through `d_1913`. After scoring, the frozen recipe was refit through `d_1941` to produce the 23 May–19 June 2016 forecasts in the API bundle. This later forecast window has no labels in the supplied data.

- Protocol: temporal rolling-origin validation (origins `d_1801/1829/1857/1885`) before freeze; final holdout `d_1914`–`d_1941` (origin `d_1913`) scored once after freeze. All comparisons use 140 identical series selected before first validation origin using `d_1`–`d_1801` only.
- Validation horizon-28: WAPE **0.5440**, MAE 3.4734, RMSE 6.0262, bias +0.2769 units (+4.34% relative), RMSSE 0.7793. Best baseline moving average WAPE 0.5754. Qualification also required ≥2 better origins (achieved 4/4) and absolute relative bias ≤5%.
- Holdout horizon-28: WAPE **0.4848**, MAE 3.2267, RMSE 4.9976, bias +0.1608 units (+2.42% relative), RMSSE 0.7697; moving average WAPE 0.5308, MAE 3.5325, RMSE 5.7709. WAPE relative improvement 8.66%.
- Cumulative holdout WAPE: h7 0.4787, h14 0.4823, h28 0.4848; model beats all baselines at all three horizons.
- Validation and holdout segment exceptions: model is slightly worse than moving average on intermittent series (validation 1.1423 vs 1.1376; holdout 0.9929 vs 0.9432), FOODS_1 (holdout 0.8063 vs 0.7567) and HOBBIES_2 (holdout 1.1741 vs 1.1612). See EXP-006 and EXP-FINAL.

## Data and Scope

- M5 Forecasting Accuracy from public Zenodo mirror acquired under DATA-001; licensing caveat remains open for public demo/derived-data release.
- Store `CA_1` (California), 140 fast-moving per-department items (20 × 7 departments), history 2011-01-29 through 2016-05-22.
- EDA pre-holdout window zero share 63.95% across all 3,049 store series; top-volume intermittent series remain.
- No inventory, stockout, supplier lead time, customer data, future promotions beyond known M5 events, or future observed prices.

## Limitations and Ethical/Operational Notes

- Recorded sales are proxy for demand; zeros may be stockouts. Forecasts are not unconstrained demand.
- One US retailer subset and historical period; not evidence for Indonesian retail or current live data.
- Single holdout window has sampling variance; segment sample sizes small. Aggregate wins do not imply dominance on every series.
- Feature gain importance is descriptive and not causal; price adds only a small validation improvement.
- Model native size 1,115,086 bytes; bundle 920,002 bytes; artifacts are local, Git-ignored, and not deployment authorization. Public exposure needs owner license and security review in Phase 7.
- Required input at serving time is precomputed batch snapshot; the API does not retrain online. Retraining is manual and the same feature builder must be reused.
