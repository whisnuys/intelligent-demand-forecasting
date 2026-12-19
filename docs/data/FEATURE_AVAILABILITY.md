# Feature Availability and Leakage Policy

Status: ML-001 implementation and automated leakage tests completed 2026-12-19; [Independent QA passed](../reviews/QA_LOCAL_MVP_REVIEW.md). The canonical list is defined in `src/demand_forecasting/features/build.py` and returned by `feature_availability_rows()`.

## 1. Forecast Timing

A forecast origin `T` is the end of day `T`, after sales through `T` are recorded and before day `T+1` starts. The model predicts target days `T+1` through `T+28` directly with one model that includes `horizon` in `{1..28}`. No recursive prediction feeds predicted values back as future actuals.

Every origin-level statistic is computed from sales `<= T`. Target-day calendar/event/SNAP features come from the known M5 calendar table, which is available before the origin. Price features use only observed prices at or before the origin's week. For an origin within a week, the policy assumes that week's listed price is already available on the origin date. The M5 file records the week and provides no publication timestamp. Tests mutate sales after `T` and price rows after the origin week and assert exact equality of all origin feature columns.

## 2. Feature Table

### 2.1 History features (21)

In the names below, `lag_k` means sales on day `T-k` (so `lag_0` is origin day `T`).

| Feature(s) | Definition | Available at generation | Used by |
|---|---|---|---|
| `lag_0`…`lag_6`, `lag_7`, `lag_14`, `lag_21`, `lag_28`, `lag_42`, `lag_56` | Observed sales at T minus stated lag | Sales up to and including T | All ML candidates |
| `rolling_mean_7/14/28/56` | Trailing mean over last 7/14/28/56 days ending T | Sales up to and including T | All ML candidates |
| `rolling_std_28` | Population standard deviation over last 28 days ending T | Sales up to and including T | All ML candidates |
| `zero_rate_28` | Share of zero-sales days over last 28 days ending T | Sales up to and including T | All ML candidates |
| `days_since_sale` | Days since last positive sale up to T, capped at 999 | Sales up to and including T | All ML candidates |
| `momentum_7_28` | `(rolling_mean_7 + 1) / (rolling_mean_28 + 1)` | Sales up to and including T | All ML candidates |

### 2.2 Identifier and horizon features (4)

| Feature(s) | Definition | Available at generation | Used by |
|---|---|---|---|
| `item_code`, `dept_code`, `cat_code` | Non-negative categorical integer codes from the fixed selected-catalogue vocabulary | Catalogue fixed using data through `d_1801`; no outcomes at serving time | All ML candidates |
| `horizon` | Direct step `h` 1–28 | Forecast request | All ML candidates |

### 2.3 Target-day calendar/event/SNAP features (7)

| Feature(s) | Definition | Available at generation | Used by |
|---|---|---|---|
| `target_wday`, `target_month`, `target_day_of_year` | M5 weekday code, month, and day-of-year of target day T+h | Known calendar table, independent of future sales | Calendar candidates |
| `target_event_type_1_code`, `target_event_type_2_code` | Categorical codes for event types on target day; blank = 0 | Known calendar table | Calendar candidates |
| `target_is_event` | 1 when target day has a first named event, else 0 | Known calendar table | Calendar candidates |
| `target_snap` | State SNAP day flag for store state `CA`, from `snap_CA` | Known calendar table | Calendar candidates |

Month, day-of-year, event type, and SNAP are known in advance in this historical M5 calendar. They are not future realized outcomes and are not derived from future sales.

### 2.4 Price features (5)

Price features are computed per series from observed weekly `sell_price` rows. The weekly series is forward-filled causally. At origin T, only values at the origin week or earlier are read.

| Feature(s) | Definition | Available at generation | Used by |
|---|---|---|---|
| `price_origin` | Last observed price at or before origin week; 0 when none exists yet | Price rows up to origin week | Price candidate |
| `price_change_4w` | `price_origin` minus the carried price at the week four weeks earlier; 0 if unavailable | Price rows up to origin week | Price candidate |
| `price_mean_4w` | Mean carried observed price over origin week and previous three weeks; 0 if unavailable | Price rows up to origin week | Price candidate |
| `price_vs_mean_4w` | `price_origin / price_mean_4w`; 0 if unavailable | Price rows up to origin week | Price candidate |
| `price_missing` | 1 when no price was observed by origin week, else 0 | Price rows up to origin week | Price candidate |

Future observed price rows are never used. The model does not forecast future price changes; it carries the known price at origin across the 28 direct horizons. The price feature variant improved validation WAPE only marginally over calendar/event features (0.5467 vs 0.5476 for L2 regression), so price should not be described as a major driver on this subset.

## 3. Excluded Information

- No future actual sales as features; target `y` is stored alongside training rows but is never included in the model feature list.
- No future observed price rows, stockout flags, inventory levels, lead times, customers, external datasets, or deep-learning embeddings.
- No target encoding of item/store mean sales fitted on future data. Item identity is an explicit categorical code.
- No preprocessing scalers fitted on the full panel; LightGBM handles raw numeric scales and categorical codes.

## 4. Tests and Training Truth

- `tests/test_features.py` checks a hand-computed snapshot for lag, rolling mean, rolling dispersion, zero rate, momentum, target calendar/SNAP, carried price, and target alignment.
- Future-mutation tests change every sales value after origin T and every price row after the origin week, rebuild the context, and assert exact feature equality.
- Reproducibility test builds the same origin snapshot twice and asserts exact DataFrame equality.
- Training origins for a validation origin T satisfy `training_origin <= T - 28`; every target in a training row ends at or before T. The most recent permitted origin is explicitly appended even when the 14-day grid does not land on it.
- Validation contexts for model development load sales only through `d_1913`; holdout prediction features are built from a context limited to `d_1913`, and holdout actuals are loaded separately only after forecast rows are produced.
- `tests/test_gbdt.py` asserts stale/ reordered feature lists raise `FeatureMismatchError`; the native artifact loader checks feature order against metadata.
