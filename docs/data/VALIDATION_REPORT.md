# DATA-002 Validation Report

Status: local validation and preprocessing passed on 2026-12-19; independent QA review pending. Evidence JSON: `reports/metrics/data_validation.json` and `data/processed/m5/manifest.json`.

## 1. Command and Measured Resources

```sh
cd "/Users/whisnuys/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting"
.venv/bin/python -m demand_forecasting.data.preprocess
```

| Measurement | First successful run | Reproducibility rerun |
|---|---:|---:|
| Total wall time | 74.6896 s | 80.9022 s |
| Store metadata/price-coverage selection | 51.3581 s | 40.7829 s |
| ML subset selection | 0.2258 s | 0.0874 s |
| Peak process RSS | 831.98 MiB | 830.91 MiB |
| Checks | 29 pass, 0 warn, 0 fail | 29 pass, 0 warn, 0 fail |
| Processed file byte sizes and SHA-256 | five hashes recorded | all five identical |

Peak memory is process peak RSS reported by `getrusage`, not a sum of per-object estimates. The wide CSV is read in 1,024-row chunks; only selected-store rows are kept. The validation-versus-evaluation comparison is streamed in 512-row chunks.

## 2. Check Summary

| Check area | Actual result |
|---|---|
| Raw file integrity | Five CSV sizes and SHA-256 match DATA-001 provenance |
| Raw schemas | Evaluation 1,947 columns (6 metadata + `d_1`–`d_1941`); validation 1,919 columns (6 + `d_1`–`d_1913`) |
| Full cross-file consistency | 30,490 rows and 58,327,370 cells compared; 0 metadata, 0 base-ID, 0 value, 0 row-count mismatches |
| Calendar | 1,969 rows, days 1–1,969, dates 2011-01-29–2016-06-19, unique days/dates, zero gaps, labels match day index, date parts match date, SNAP only 0/1, no missing core fields |
| Store selection | All 10 stores eligible by metadata rule; selected `CA_1`; no sales outcomes read for selection |
| Series metadata | 3,049 series, 3,049 items, 7 departments, 3 categories, one store/state, unique series IDs |
| Sales completeness | 3,049 × 1,941 = 5,918,109 rows; zero duplicate series-day pairs; zero missing cells; extra values kept and inspected |
| Sales values | Non-negative integers stored uint16; min 0, max 648, sum 7,832,248, zeros 3,773,330 = 63.759% over all delivered days; 0 negative |
| Raw-to-Parquet reconciliation | 5,918,109 cells equal in order; sum 7,832,248, zeros 3,773,330 match |
| Prices | 698,412 rows; 0 duplicate series-week pairs; 0 missing/non-positive prices; min raw $0.01, max raw $30.98; 282 weeks 11101–11621; all 3,049 series have at least one price row |
| Structural price gaps | 698,412 observed of 859,818 possible series-weeks = 161,406 absent combinations; retained as absent rows and documented |
| ML subset | 140 series, exactly 20 per department; 46 high/47 medium/47 low pre-validation volume tiers; 23 intermittent/117 regular; cutoff `d_1801` |

Blank event fields (1,807 first event, 1,964 second event) are expected raw structure and are retained as empty strings. Extreme-value inspection records maximum sales 648 and applies no outlier trimming; dropping extreme sales would bias unit totals.

## 3. Processed Outputs

All are under `data/processed/m5/`, ignored by Git, with Snappy compression.

| File | Rows | Bytes | SHA-256 |
|---|---:|---:|---|
| `calendar.parquet` | 1,969 | 51,116 | `68e8261e3c7904decb55b24681b7e64dd56458cf45e5523e18afda7d92324adb` |
| `series.parquet` | 3,049 | 58,158 | `dd61a2c1bd24ec8bd22afad1e554c30e5e7d9122ec5aabc206728e0866ec5681` |
| `sales_CA_1.parquet` | 5,918,109 | 12,343,101 | `7958b3537aeb0ad1dd45fc3d139354faa5dff76d94c7f5422b408317e4e52477` |
| `prices_CA_1.parquet` | 698,412 | 1,607,747 | `569df9a76d755463ae646151fdb6cf3616c6446a7c6aefc99c41ac1a4e36f382` |
| `ml_series.parquet` | 140 | 13,393 | `2c539146246793ec9dca309273099e61bffa489e32d96f072f6286a95c138133` |

Total Parquet bytes are 14,073,515 (about 13.42 MiB), compared with 450,472,284 bytes of raw CSV across all stores. This is not a like-for-like full-dataset compression ratio because the subset is one store and typed columns; it is the actual local footprint of this MVP subset.

## 4. Subset Rationale and Holdout Protection

- Store scope is fixed by metadata only, not sales volume: complete item catalog, all categories/departments, and full price-item coverage; alphabetical tie-break -> `CA_1`.
- All 3,049 store series are used for the baseline benchmark. The ML comparison uses 140 fast-moving series (20 per department) selected purely from `d_1`–`d_1801` units, before the first validation target `d_1802`. The 140 series are frozen in `ml_series.parquet`.
- `d_1914`–`d_1941` is reserved as final holdout. DATA-002 performs schema/value validation on the full delivered history but does not select subset rules, tune, or score models using holdout outcomes.
- The selection threat: fast-moving per-department items are not representative of long-tail items. Baseline all-store metrics and ML subset metrics are reported separately, and holdout/validation segment errors include low-volume and intermittent series inside the selected 140.

## 5. Limitations and Open Issues

- Zero unit sales may represent no demand or stockout; M5 has no inventory field. No imputation hides zeros.
- Price weeks absent in the source remain absent; features use causal last-observed carry forward and explicitly flag missing prices.
- M5 covers 10 US Walmart stores in 2011–2016, not Indonesian or present-day retail. Generalisation is not claimed.
- QA DATA-001 Medium finding F-1 (mirror license chain) remains open for any public demo or derived-data publication; it does not block local non-commercial research.
- DATA-002 [passed independent QA](../reviews/QA_LOCAL_MVP_REVIEW.md).
