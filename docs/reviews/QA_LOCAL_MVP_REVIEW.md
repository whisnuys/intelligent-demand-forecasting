# QA Review - QA LOCAL MVP: Independent Review of the Local MVP Closure (DATA-002 through UI-001 and README/Runbook)

- Task ID: QA-LOCAL-MVP (independent review of DATA-002, EDA-001, BASE-001, EVAL-001, ML-001, ML-002, ML-003, EVAL-002, API-001, API-002, UI-001, and the README/runbook)
- Reviewer: QA / Reviewer Portfolio (independent)
- Review date: 2026-12-19 (QA verification time). Pipeline timestamps (freeze 16:03:47Z, export 16:04:47Z) are historical records from the same day by the authors.
- Object of review: the complete local MVP path - raw-to-Parquet pipeline, EDA, baselines, validation backtest, model selection, freeze, single holdout scoring, artifact export, FastAPI service, Next.js dashboard, and the local runbook - against `AGENTS.md`, `docs/reviews/QA_STRATEGY.md` (Phase 1-6 gates), `docs/TASKS.md`, and the ADRs.
- Scope limits respected: QA did not rescore the holdout in the original workspace (the rerun guard stayed armed and unused), did not modify raw data or any implementation, did not commit, push, deploy, or publish, and did not upload data or screenshots. The isolated holdout reproduction described below was not needed: stored per-row predictions allowed full WAPE recomputation without re-scoring. Only this review file was created. Public CI/deployment is out of scope and needs separate publication approval.

## 1. Verdict

**PASS: the local MVP is technically ready as a local, non-commercial, non-published system**, with no Critical or High findings, four Low findings, and a documented set of limitations.

- Every headline number QA could recompute reproduced exactly, to full floating-point precision, from stored per-row predictions.
- The 38-test suite, Ruff, formatting, strict mypy, `uv lock --check`, and the frontend typecheck all pass - both in the project environment and in a fresh environment restored from `uv.lock` in an isolated copy.
- The API contract works end to end on real data (valid requests at 7/14/28 exactly match the bundle; invalid requests return stable 404/422 codes), and the dashboard displays exactly the API values at all three horizons.
- Nothing here approves a commit, push, deployment, or any public artifact. The repository still has one commit (the owner-approved ENV-001 initial commit); all MVP work is uncommitted in the working tree, and commits/pushes remain owner decisions. Data licensing for any public demo remains gated on the DATA-001 QA finding F-1 (owner license review).

## 2. What Was Reviewed

- Code: `src/demand_forecasting/` (data, features, evaluation, models, training, serving - 36 typed modules), `scripts/` (8 pipeline entry points), `tests/` (8 files, 38 tests), `configs/` (5 JSON configs), `frontend/` (Next.js app: `app/page.tsx`, `sales-chart.tsx`, `forecast.ts`, `layout.tsx`, configs).
- Data and metrics: `data/processed/m5/` (5 Parquet files + manifest), `reports/metrics/` (validation, selection, freeze, holdout, error-analysis, and EDA outputs), `reports/figures/` (13 PNGs).
- Artifacts: `artifacts/mvp/bundle.json` + `bundle.sha256`, `model.txt` + `model.sha256`, `metadata.json` + `metadata.sha256`.
- Documentation: task reports (DATA-002, EDA-001, BASE-001, EVAL-001, ML-001/002/003, EVAL-002, API-001/002, UI-001), experiment reports (EDA-001, EXP-001..006, COMPARISON, EXP-FINAL, MODEL_CARD), `docs/data/` (data dictionary, validation report, feature availability), `docs/deployment/` (API contract, artifact format, local runbook), README, TASKS, PROGRESS.

## 3. Method and QA Reproduction (2026-12-19)

1. Read-through of the core code paths that decide correctness: `evaluation/metrics.py`, `evaluation/splits.py`, `features/build.py`, `training/ml_experiment.py`, `training/model_selection.py`, `training/freeze.py`, `training/final_evaluation.py`, `serving/app.py`, `serving/bundle.py`.
2. Static and dynamic verification of configs, freeze, artifacts, and stored metrics (checksums, schema, counts, dates).
3. Independent recomputation of WAPE/MAE/RMSE/bias from the stored per-row holdout predictions (`holdout_selected_model_predictions.parquet`, 3,920 rows) with plain NumPy, compared against the reported metrics.
4. Full test/lint/type/lock reproduction: `.venv/bin/pytest -q`, `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .`, `.venv/bin/mypy`, `uv lock --check`.
5. Isolated environment reproduction: fresh copy of the project (source, tests, configs; `data/`, `reports/`, `artifacts/` symlinked read-only) restored with `uv sync --locked` into a clean venv, then the full 38-test suite, Ruff, mypy, freeze verification, and serving imports re-run there.
6. Live API test: uvicorn on `127.0.0.1:8000` with the real bundle; valid and invalid requests at all horizons; responses compared byte-for-byte against `bundle.json`. Server stopped after the test.
7. Live dashboard test: Next.js production server on `127.0.0.1:3000` (ports 8000/3000 were free), driven in the browser; horizon switches 7/14/28 verified against API values. Server stopped after the test.

## 4. Results per Area

### 4.1 DATA-002 (raw to Parquet) - reproduced

- Manifest records 29 checks passed, 0 failed, 0 warned; raw file SHA-256s in the manifest match the QA-verified DATA-001 raw hashes exactly.
- Subset Parquet reconciliation verified by QA directly from the Parquet: `sales_CA_1.parquet` has 5,918,109 rows (3,049 items x 1,941 days), total 7,832,248 units, 3,773,330 zeros - exactly the claimed raw-vs-Parquet reconciliation figures.
- Store selection rule is metadata-only and pre-registered in `configs/data.json`: among stores with the full 3,049-item catalogue, all 3 categories and 7 departments, and price coverage for every item, choose the lexicographically first store (CA_1). No sales data influences the choice.
- ML catalogue rule: top 20 items per department by units computed on `d_1..d_1801` (before the first validation origin 1801), tie-break item_id ascending; 140 series. Selection uses no validation or holdout information.
- Rerun determinism: the author's rerun produced five identical Parquet SHA-256s; QA did not rerun the pipeline (it would rewrite the ignored processed files), relying on the manifest, the full raw cross-file test inside the 38-test suite, and the direct Parquet reconciliation above.

### 4.2 EDA-001 - spot-verified

- Analysis window correctly excludes the holdout (`d_1..d_1913`, holdout excluded flag true).
- QA recomputed the headline zero share from Parquet: 63.95% zero cells on `d_1..d_1913` (5,832,737 cells) - matches. Intermittency (72.7% of series with >=50% zero days), top-10 items = 52.39% of units, weekday profile, and the 99.084% unchanged weekly price pairs are recorded in `reports/metrics/eda_*` with figures; QA verified the zero share and window directly and treats the remaining EDA statistics as author-measured with stored CSV/JSON evidence.

### 4.3 BASE-001 / EVAL-001 (baselines and metrics) - reproduced and audited

- Baselines are evaluated on identical series, origins, and horizons as the ML candidates; the selection report states `identical_rows_across_candidates: true` with 15,680 rows per candidate (4 origins x 140 series x 28 horizons).
- Moving average window 28 is pre-declared in `configs/backtest.json`; seasonal naive season 7 pre-declared.
- Metric code reviewed: WAPE = sum|f-y| / sum y, undefined (None) when total actual is zero; RMSSE uses a per-series positive naive one-step scale with zero scales excluded and counted (`rmsse_defined_rows`/`rmsse_undefined_rows` present in every breakdown). Hand-computed unit tests and zero-actual edge cases exist and pass.
- Full-store baselines (3,049 series, h28): naive 1.0376, seasonal naive 0.8857, moving average 0.7567 - recorded in `baselines_all_store_metrics`; ML-catalogue baselines: naive 0.8304, seasonal 0.6769, MA 0.5754 - recorded and consistent with the selection report.

### 4.4 ML-001/002/003 (features, experiments, selection) - audited for leakage and fairness

- Feature builder (`features/build.py`) is causal by construction: lags 0..56 and rolling windows (7/14/28/56, plus rolling std, zero rate, days-since-sale, momentum) read sales at day <= T; target-day calendar/event/SNAP features come from the pre-known calendar table; identifier codes come from the fixed catalogue.
- Price features use the carried-forward last observed price at or before the origin week (`price_ffill[:, week_index(origin_day)]`), never future price rows; a `price_missing` flag covers unpriced series. See finding F-4 for a scope note on within-week timing.
- The automated leakage test (`tests/test_features.py::test_future_sales_and_future_prices_do_not_change_origin_features`) mutates future sales (d_61..d_70) and every future price week and asserts the origin-60 feature frame is unchanged - a genuine mutation test, and it passes.
- Selection criteria were pre-declared in `configs/model_selection.json` (WAPE h28 primary; beat best baseline; better at >= 2 of 4 origins; |relative bias| <= 0.05; lowest WAPE among qualifiers; fallback to best baseline). Two L2 candidates beat WAPE at 4/4 origins but failed the bias guard (5.90%, 5.62%); the Tweedie candidate passed all three checks (bias +4.34%) and was selected honestly - the guard rejected stronger-WAPE candidates rather than being ignored.
- Failure/worse results recorded, not hidden: `lgbm_lags` fails all three checks and is reported.

### 4.5 EVAL-002 (freeze and single holdout) - reproduced to full precision

- Freeze discipline is real, not decorative: `configs/final.json` pins the model, feature tokens, merged params, holdout bounds, config hashes, selection-report hash, and 23 source-file SHA-256s; `verify_freeze()` recomputes all of them and refuses a stale fingerprint. QA recomputed the fingerprint: `ef95a0f5...00d44` matches, and `final_config_sha256` matches (`11b740b0...`).
- The scoring path (`training/final_evaluation.py`) loads the feature context with `max_sales_day=1913`, so holdout labels cannot enter features or fitting; training targets are asserted to end <= d_1913; holdout actuals are loaded only after all predictions exist; baselines are scored on the exact same 3,920 rows.
- The rerun guard is armed: `holdout_summary.json` exists and a second run raises unless `DEMAND_FORECASTING_ALLOW_HOLDOUT_RERUN=1` is set. QA left it untouched.
- **WAPE recomputation from stored per-row predictions (QA, NumPy, full precision):**
  - h<=7: 0.47865580708135336 (reported 0.4787) - exact match, 980 rows, actual_sum 6,531.
  - h<=14: 0.4823142194507815 (reported 0.4823) - exact match, 1,960 rows.
  - h<=28: 0.4848422450977664 (reported 0.4848) - exact match, 3,920 rows; MAE 3.2266746148, RMSE 4.9976497355, bias +0.1608227702 - all match the CSV/summary.
  - Baselines on the same window (from the combined holdout metrics, matching the summary): naive 0.7142747623, seasonal naive 0.6038791781, moving average 0.5307996013.
  - Improvement (0.5307996013 - 0.4848422451) / 0.5307996013 = 8.66% - matches the Tech Lead figure (the author's "8.67%" is a rounding variant).
- **Losing segments verified** (h<=28, from the combined holdout metrics): intermittent series model 0.9928736018 vs moving average 0.9432469617; FOODS_1 model 0.8062628605 vs MA 0.7566833751; HOBBIES_2 model 1.1740616640 vs MA 1.1611721612. All three "the model loses here" claims are real and disclosed in EXP-FINAL/EXP-006.
- Validation metrics in the bundle (7 models x 3 horizons = 21) match the selection report; the served dashboard labels them "validation", not holdout - honest labeling.

### 4.6 API-001 (artifact roundtrip and versioning) - reproduced

- `bundle.json` SHA-256 `6f8fbc80...094dad` equals `bundle.sha256`; `model.txt` SHA-256 `4ed4c990...363ec` equals `model.sha256`; `metadata.json` SHA-256 `37a928d1...d748971f` equals `metadata.sha256`.
- Bundle schema verified: `schema_version` 1; model `lgbm_tweedie_calendar_price` / `gbt-20261219-01`; origin 2016-05-22; generated_at 2026-12-19T16:04:47Z; 21 validation-only WAPE metrics; 140 unique CA_1 series; every series has exactly 56 history days (2016-03-28..2016-05-22) and 28 forecast days (2016-05-23..2016-06-19) with no gaps (enforced by the pydantic validator in `serving/bundle.py`, not just by convention).
- The loader verifies the checksum before parsing, so a tampered bundle cannot be served silently.
- Metadata records the export refit honestly: the served model was refit on all labels through d_1941 (132 training origins, 517,440 rows) after the holdout scoring was complete - see finding F-1.
- The artifact roundtrip test in the suite (re-predict 140x28 from the native model and match the bundle) passes in both environments.

### 4.7 API-002 (contract on a live server) - reproduced

With uvicorn serving the real bundle on `127.0.0.1:8000` (loopback only):

| Check | Result |
|---|---|
| `GET /health` | 200 `{"status":"ready"}` |
| `GET /model` | 200; model/version/origin match the bundle; 1 store (CA_1) with 140 items; 21 metrics |
| `POST /forecast` FOODS_1_004, HOUSEHOLD_2_511 at h=7/14/28 | 200; every point (date, units) equals the bundle's series prefix exactly (e.g. FOODS_1_004 first 5.148308, last 5.71255 at h28) |
| Multi-item request | 200 with both series |
| Unknown item (`NOPE_1_001`, `HOBBIES_1_002`) | 404 `{"code":"unknown_items", ...}` |
| Unknown store (TX_1) | 404 `{"code":"unknown_store"}` |
| Invalid horizon (10) | 422 |
| Duplicate item IDs | 422 `{"code":"duplicate_item_ids"}` |
| Empty item list, wrong types, extra field | 422 (strict pydantic, `extra="forbid"`) |

No internal paths or stack traces leak in error bodies.

### 4.8 UI-001 (dashboard in the browser) - reproduced

Production Next.js server on `127.0.0.1:3000`, checked in the browser (1680 px viewport):

| Horizon | Dashboard total | API sum | Match | Comparison panel |
|---|---|---|---|---|
| 7 days | 40.2 | 40.2 | exact | "7-day validation": 51.3 / 52.8 / 53.1 / 55.8 / 59.5 / 63.4 / 76.2 - exactly the API `/model` h7 WAPEs |
| 14 days | 82.1 | 82.1 | exact | h14 panel matches API (53.9 / 54.9 / 55.2 / 57.1 / 60.9 / 67.0 / 81.0) |
| 28 days | 165.4 | 165.4 | exact | h28 panel matches API (54.4 / 54.7 / 54.8 / 57.5 / 61.4 / 67.7 / 83.0) |

- Per-day values shown on screen (e.g. 23 May 2016 = 5.1 from 5.148308) match the API after display rounding.
- History (solid line) and forecast (dashed line, shaded region) are visually distinct; the forecast origin date (22 May 2016), active model name/version, and the stockout caveat ("Recorded sales can be lower than demand when products are out of stock") are all displayed. Unsupported selections are prevented by the catalogue-bound dropdowns.
- `tsc --noEmit` passes; the Next.js production build exists and serves. Tech Lead additionally ran three browser selections with API comparison and a 390 px mobile check without overflow; QA re-verified the three horizons and typecheck on desktop (see Unverified items).

### 4.9 Reproduction from lock - reproduced in an isolated environment

Fresh copy restored with `uv sync --locked` (47 packages resolved, lock consistent): the full 38-test suite passes there too (including the raw cross-file test and artifact roundtrip against the real data), Ruff and mypy are clean, the freeze fingerprint verifies, and fastapi 0.168.3, lightgbm 4.7.0, pandas 3.1.2, pydantic 2.14.4, uvicorn 0.58.0 all import from the restored environment. This confirms the MVP path restores from the lock on a clean environment - the Phase 1 acceptance criterion.

## 5. Findings

| ID | Severity | Finding | Evidence | Required action |
|---|---|---|---|---|
| F-1 | Low | The served artifact is an export refit trained on all labels through d_1941 (including the 28 days that were the scored holdout), while the holdout metrics were produced by the pre-freeze fit through d_1913. This is standard practice for a serving model and is disclosed (`metadata.json` refit provenance; bundle origin 2016-05-22; holdout summary `holdout_labels_used_for_training: false` applies to scoring), but readers of MODEL_CARD/dashboard metrics should not assume the served weights are the scored weights. | `artifacts/mvp/metadata.json`; `holdout_summary.json`; EXP-FINAL. | Keep the refit distinction explicit in MODEL_CARD and the README Impact section when the docs are next touched. Tech Lead/author, documentation-only. |
| F-2 | Low | Holdout baseline predictions are not persisted per-row (only metrics CSVs), so QA reproduced the selected model's numbers exactly from stored predictions but verified baseline numbers through the metrics CSVs/summary rather than independent per-row recomputation. The baseline implementations are simple, deterministic, and unit-tested, so residual risk is small. | `reports/metrics/holdout_*`; no `holdout_baselines_predictions.parquet`. | Optional: persist baseline holdout predictions alongside the model's for future audits; not required to close the task. Author, optional. |
| F-3 | Low | `*.csv` is ignored globally, so the metric CSVs under `reports/metrics/` (the primary evidence trail for the numbers above) stay local while JSON/PNG outputs would be committed. A documentation-only commit would publish JSON but not the CSVs the JSON was generated from. | `.gitignore`; git status; author's report already flags this. | Decide before the documentation commit: unignore `reports/metrics/*.csv` (or accept CSVs staying local). Tech Lead + owner, commit-time decision. |
| F-4 | Low | `price_origin` takes the weekly price row of the calendar week containing the origin day; for mid-week origins that row covers days up to 6 days after T. The docs declare the policy ("observed price table up to origin week only") and the leakage test mutates only weeks after the origin week. M5 weekly prices are set in advance in practice, and price features carry little importance (feature importance shows rolling means and item code dominate), so the exposure is minor - but the within-week timing assumption deserves one sentence in `docs/data/FEATURE_AVAILABILITY.md`. | `features/build.py` `_price_origin_features`; `tests/test_features.py`; `docs/data/FEATURE_AVAILABILITY.md`; `feature_importance.csv`. | Add the clarifying sentence; optionally an origin-Saturday alignment variant in a later phase if price features ever grow in importance. Author, documentation-only. |
| F-5 | Low | The holdout improvement (8.66% WAPE) rests on one 28-day window, 140 series, one store, one retailer. Stability across 4 validation origins was required for selection, but the final number has sampling variance that a single window cannot express. The docs disclose the subset limitation; this is an inherent statistical limitation, not an error. | EXP-FINAL; MODEL_CARD; PROJECT_SPEC subset caveats. | None. Do not present the number beyond what the docs already qualify. |

No Critical or High findings. QA_STRATEGY Phase 2-6 gates are satisfied at the level this local MVP can satisfy them.

## 6. Unverified Items (not tested by QA)

1. Holdout was not re-scored anywhere (by instruction and by design); QA verified the stored predictions instead of rerunning scoring. The freeze fingerprint proves the scoring code and configs are unchanged since the freeze, and the stored predictions are the only record of the run.
2. Tech Lead's mobile 390 px no-overflow check and their three browser selections were not independently repeated by QA (QA repeated the three-horizon value check on desktop and the typecheck).
3. The dashboard dev-mode flow (as opposed to the production build QA tested) was not exercised.
4. The EDA figures were not regenerated by QA (author-measured with stored JSON/CSV evidence; the zero-share headline was recomputed directly).
5. Public CI, deployment, monitoring, and any publication of data, screenshots, or results - explicitly out of scope for this local review and gated on separate owner approval plus the open DATA-001 license finding.
6. Cross-platform behavior (Linux/Windows), concurrent serving load, and long-running process stability were not tested.
7. `libomp` (Homebrew, Intel Tier 3 build) is a system-level dependency for LightGBM on this host; its presence was observed via the author's report, and LightGBM runs (tests pass), but its Tier-3 status is a portability note, not a verified portability test.

## 7. Verification of Earlier Findings

- **DATA-001 QA F-1 (mirror license chain of title):** still open and unchanged; raw and derived data remain local, uncommitted, and unredistributed, consistent with the condition. Any public demo/publication first needs the owner license review.
- **ENV-001 QA F-1 (exact-equality Python pin):** unchanged; still `requires-python = "==3.15.3"`, still Low.
- **ENV-001 QA F-2 (workaround path examples):** unchanged; the colon-path limitation still applies to plain `uv run` (documented in PROGRESS; QA used `.venv/bin/...` tools throughout this review for the same reason).
- **Phase 0 QA F-3/F-4/F-5/F-7:** F-3 partially addressed - matplotlib/seaborn were not adopted (EDA figures are produced without them in the final pipeline), so the cp315-plotting-package risk narrowed; F-4/F-5/F-7 remain open, Low, non-blocking.
- No earlier finding was contradicted by the MVP work.

## 8. Next Steps (for Tech Lead and owner)

1. Record this verdict and the per-task statuses (DATA-002 through UI-001) in `docs/TASKS.md`, the task reports' QA sections, and `docs/PROGRESS.md` (Tech Lead; outside QA's change scope).
2. The MVP work remains uncommitted (54 working-tree changes on top of the ENV-001 commit). A documentation/source commit and any push remain owner decisions; resolve F-3 (metric CSV visibility) as part of that decision.
3. Public CI, deployment, demo, or any publication of data, figures, screenshots, or results stays out of scope until the owner approves publication and completes the DATA-001 license review (mirror chain of title).
4. Optional quality follow-ups, none blocking: persist holdout baseline predictions (F-2), add the price-timing sentence to FEATURE_AVAILABILITY (F-4), keep the refit-vs-scored distinction prominent (F-1).
