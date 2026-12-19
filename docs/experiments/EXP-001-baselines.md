# EXP-001: Temporal Backtest and Baselines

Status: validation-only experiment completed 2026-12-19; [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md). Reproducible command: `.venv/bin/python scripts/run_baselines.py`. Evidence: `reports/metrics/baselines_all_store_metrics.*`, `baselines_ml_subset_metrics.*`, `baselines_summary.json`, and prediction Parquet files under `reports/metrics/`.

## 1. Protocol

- Validation origins (day index): **1801, 1829, 1857, 1885**. Each predicts the next 28 days. The four target windows are non-overlapping and end at `d_1913`.
- Final holdout `d_1914`–`d_1941` is not loaded or scored by this script; sales are loaded only through `d_1913`.
- Identical rows: every baseline is scored on the same origins, series IDs, target days, and horizons. Metrics use `src/demand_forecasting/evaluation/metrics.py`.
- **Scope 1 — whole store:** all 3,049 `CA_1` series; 1,024,464 prediction rows across 3 models (3 × 4 × 3,049 × 28). Volume tiers/internittency fixed from `d_1`–`d_1801`.
- **Scope 2 — ML catalogue:** the same 140 series fixed in `ml_series.parquet`; 15,680 rows per model (4 × 140 × 28). This is the fair baseline comparator for LightGBM.
- Seeds: baselines are deterministic, no random seed needed. Parameters: seasonal naive season length 7; moving average trailing window 28 days (pre-declared before comparison); naive carries last observed value.
- Timings: all-store 5.8490 s, ML subset 0.4793 s, script total 9.1624 s. Peak memory is recorded in `baselines_summary.json`.

## 2. Whole-Store Results

WAPE by cumulative horizon (lower is better):

| Model | Horizon 7 | Horizon 14 | Horizon 28 |
|---|---:|---:|---:|
| Naive | 0.9783 | 1.0085 | 1.0376 |
| Seasonal naive (7 days) | 0.8444 | 0.8681 | 0.8857 |
| **Moving average (28 days)** | **0.7301** | **0.7398** | **0.7567** |

Horizon 28 secondary metrics:

| Model | MAE | RMSE | WAPE | Bias (units) | Relative bias | RMSSE | Undefined RMSSE rows |
|---|---:|---:|---:|---:|---:|---:|---:|
| Naive | 1.5015 | 3.3376 | 1.0376 | +0.3473 | +0.2400 | 1.4056 | 84 |
| Seasonal naive | 1.2817 | 2.8089 | 0.8857 | −0.0555 | −0.0383 | 1.2957 | 84 |
| Moving average | 1.0950 | 2.2932 | 0.7567 | −0.0491 | −0.0339 | 0.9929 | 84 |

Moving-average WAPE by origin is 0.7834 (1801), 0.7468 (1829), 0.7526 (1857), 0.7455 (1885), so it is consistently the best baseline. The 84 undefined RMSSE rows per baseline correspond to 3 constant/zero-scale series across 28 days, out of 85,372 horizon-28 rows; they are counted, not silently dropped.

Selected whole-store segments at horizon 28 (moving average): category FOODS 0.6993, HOUSEHOLD 0.8099, HOBBIES 0.9749; volume high 0.6441, medium 0.9749, low 1.2711; intermittent series 0.9394 versus regular 0.6353. HOBBIES_2 is the hardest department at 1.4812; FOODS_3 is lowest at 0.6445.

## 3. Identical ML Catalogue Results

| Model | Horizon 7 | Horizon 14 | Horizon 28 |
|---|---:|---:|---:|
| Naive | 0.7616 | 0.8103 | 0.8304 |
| Seasonal naive (7 days) | 0.6337 | 0.6703 | 0.6769 |
| **Moving average (28 days)** | **0.5581** | **0.5711** | **0.5754** |

At horizon 28, moving average has MAE 3.6735, RMSE 6.6643, bias −0.2116 units, relative bias −3.31%, RMSSE 0.8173 with 0 undefined rows. It beats seasonal naive and naive at every origin; per-origin WAPE is 0.6257 (1801), 0.5607 (1829), 0.5698 (1857), 0.5486 (1885). All ML candidates must be compared against this WAPE 0.5754, not against whole-store WAPE 0.7567.

## 4. Interpretation and Limitations

- Moving average 28 is the strongest baseline on both scopes; naive is consistently worst. Weekly seasonal naive improves on naive but still loses to trailing mean because levels drift across weeks.
- Errors are much larger for low-volume/intermittent series; aggregate WAPE is dominated by high-volume series, so segment reporting is required.
- No baseline uses future actuals or holdout data; seasonal naive uses only the last observed weekly cycle, moving average uses only trailing history, and naive uses the origin value.
- These are historical subset results, not M5 leaderboard results. No business savings or causal claim is made.
