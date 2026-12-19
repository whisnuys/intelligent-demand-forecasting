# ML-003 Error Analysis and Model Selection

Status: validation error analysis and selection completed 2026-12-19 before freeze; [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md). Evidence: `reports/metrics/error_analysis_by_*.csv`, `reports/metrics/feature_importance.csv`, `reports/metrics/model_selection.json`, figures under `reports/figures/ml_*.png` (generated locally, excluded from Git). Run analysis: `.venv/bin/python scripts/analyze_results.py`. Selection run: `.venv/bin/python scripts/select_model.py`.

## 1. Selection Decision (Pre-declared Criteria)

Criteria in `configs/model_selection.json` were written before comparison: primary metric aggregate validation WAPE at horizon 28 on identical 140 series/4 origins/15,680 rows; must beat best baseline WAPE; must beat it at >=2 origins; absolute relative bias <=0.05; choose lowest qualifying WAPE (tie: lower RMSE, lower inference time, model name); fallback best baseline.

Best baseline is `moving_average` with validation WAPE h28 **0.57539**, RMSE **6.66429**, relative bias −3.31%.

| Candidate | WAPE h28 | Difference vs baseline | Beats baseline origins | Relative bias | Qualifies |
|---|---:|---:|---:|---:|---|
| lgbm_lags | 0.6136 | +0.0382 worse | 1/4 | +6.59% | No (WAPE worse, bias >5%) |
| lgbm_lags_calendar | 0.5476 | −0.0278 better | 4/4 | +5.90% | No (bias >5%) |
| lgbm_lags_calendar_price | 0.5467 | −0.0287 better | 4/4 | +5.62% | No (bias >5%) |
| lgbm_tweedie_calendar_price | **0.5440** | **−0.0313 better (5.45% relative)** | **4/4** | **+4.34%** | **Yes** |

Selected: **`lgbm_tweedie_calendar_price`**, version `gbt-20261219-01`, direct horizon model with 37 features, Tweedie objective variance power 1.5. Formal freeze fingerprint recorded in `configs/final.json` / `reports/metrics/final_freeze.json`; holdout was unscored at freeze time. Fallback was not triggered.

## 2. Stability Across Validation Origins

Selected model horizon-28 WAPE by origin: 0.5592 (1801), 0.5537 (1829), 0.5410 (1857), 0.5234 (1885), versus moving average 0.6257, 0.5607, 0.5698, 0.5486. Relative bias varied: +8.16%, −2.14%, +1.20%, +10.32%; the model is not uniformly biased negative/positive across origins and origin 1885 has largest positive relative bias. RMSE stayed 5.8877–6.3050. Full per-origin rows are in `error_analysis_by_origin.csv`.

## 3. Residual and Horizon Analysis

Across all validation rows selected model has WAPE 0.5440, MAE 3.4734, RMSE 6.0262, bias +0.2769 units (+4.34% relative), RMSSE 0.7793 with 0 undefined rows (features produce positive scale for all 140 series).

- Exact-day WAPE is not monotonic: lowest exact day 13 = 0.4771 (relative bias −0.82%), highest exact day 11 = 0.6762 (relative bias +7.60%). Day 1 WAPE 0.5198/+6.50% relative bias; day 7 0.5174/+1.51%; day 28 0.5014/−2.12%. Cumulative WAPE h7/h14/h28 = 0.5128/0.5387/0.5440, so longer cumulative windows carry higher aggregate error even though exact-day behavior fluctuates.
- Segment horizon-28 WAPE (selected model vs moving average):
  - Volume tier: high 0.4896 vs 0.5261, medium 0.5763 vs 0.6028, low 0.9352 vs 0.9398. Improvements are large in high/medium and only tiny in low.
  - Intermittency: regular 0.5306 vs 0.5628; **intermittent 1.1423 vs 1.1376 (selected slightly worse)**. This is an honest mixed result; the model does not solve intermittent demand better than trailing average.
  - Department: selected wins FOODS_2 (0.4999 vs 0.5323), FOODS_3 (0.4101 vs 0.4628), HOUSEHOLD_1 (0.4293 vs 0.4690), HOBBIES_1 (0.8312 vs 0.8345), HOBBIES_2 (1.2263 vs 1.2464), HOUSEHOLD_2 (0.7553 vs 0.7561); **loses FOODS_1 (0.7352 vs 0.7206)**. FOODS_1 relative bias is +17.70%, the largest department bias.
  - Category: FOODS 0.4830 vs 0.5202, HOBBIES 0.8685 vs 0.8734, HOUSEHOLD 0.4764 vs 0.5105.
  - Weekday: selected WAPE lower than moving average on all seven weekday groups (0.4945–0.5887).
- Low-volume/intermittent WAPE >1 means absolute error exceeds total actual units for those groups; this reflects sparse scale and is not hidden by aggregate WAPE.


## 4. Feature Importance (Descriptive, Not Causal)

Gain-based importance from exported native refit model (`artifacts/mvp/model.txt`, 300 trees) is saved in `feature_importance.csv` with split counts. Top gain shares: `rolling_mean_28` 35.82%, `rolling_mean_56` 27.27%, `item_code` 11.38%, `rolling_mean_7` 7.98%, `rolling_mean_14` 5.39%, `days_since_sale` 2.39%, `target_day_of_year` 2.24%, `rolling_std_28` 1.72%, `target_wday` 1.50%, `horizon` 0.74%, `lag_0` 0.62%, `dept_code` 0.54%, `target_month` 0.34%, `price_origin` 0.29%, `target_event_type_1_code` 0.26%. All price features together are a small share; feature gain is not causal evidence, correlated features share credit, and high split count (`item_code` 2,832 splits) differs from gain ranking.

## 5. Cost and Reproducibility

- Mean per-origin fit ~18.3 s, mean inference ~0.034 s per 3,920 forecast rows on 8 CPU threads; model native text 1.1 MB; all operations CPU-only.
- Selection is deterministic from saved validation CSV/JSON and config; model-selection report SHA-256 is included in freeze core. No holdout row was used in error analysis or selection.
- Figures are generated from saved predictions/metrics by `scripts/analyze_results.py`; this analysis script is not covered by the scoring freeze and does not train/tune models.

## 6. Limitations and Next Step

- Selected model wins aggregate WAPE and all four origins but fails on intermittent segment and FOODS_1; bias varies by origin and department. This is not a claim of universal superiority.
- Next: freeze was written after this report's evidence; EVAL-002 scores selected model and baselines once on holdout `d_1914`–`d_1941` without retuning.
