# Project Progress

Last updated: 2026-12-19

## Current Status

- [Local MVP completed](milestones/M1_LOCAL_MVP.md) through Phase 6 with an [independent QA pass](reviews/QA_LOCAL_MVP_REVIEW.md).
- Verified the real M5 bundle end to end. The dashboard matched the API after display rounding on two products at 7, 14 and 28 days. All 38 Python tests passed, as did Ruff, mypy, the Next.js production build and TypeScript.
- The published Git baseline is the initial environment commit. Local implementation changes and M5 files have not been published.

## Completed

- PLAN-001: documented the MVP, dataset choice, architecture, temporal validation, evaluation, and learning plan; owner approved on 2026-12-19.
- QA-001: passed with 3 Medium and 4 Low findings. QA confirmed all 22 Phase 0 items, checked the validation and metrics design, and reproduced the Python package metadata checks. See [the independent review](reviews/QA_PHASE_0_REVIEW.md).
- ENV-001: independent QA restored the locked environment from scratch and reproduced both ways of running the checks on this host. Two Low findings were documented. See [the task report](tasks/ENV-001.md) and [the review](reviews/QA_ENV_001_REVIEW.md).

- DATA-001: [independent QA](reviews/QA_DATA_001_REVIEW.md) passed with a documented licensing caveat for publication. The local read-only M5 files match both mirror records. See [the task report](tasks/DATA-001.md) and [M5 provenance](data/M5_PROVENANCE.md).

- DATA-002 through UI-001: [independent QA](reviews/QA_LOCAL_MVP_REVIEW.md) verified the data pipeline, model evaluation, bundle, API and dashboard from the locked project environment.

## Outstanding Findings

- Host path limitation: the workspace path contains `AI:ML` with a colon. In uv 0.14.0, `uv run ...` fails inside this path with `error: path segment contains separator ':'` because `.venv/bin` cannot be added to Unix `PATH`. Verified alternatives: call `.venv/bin/pytest`, `.venv/bin/ruff`, and `.venv/bin/mypy` directly after `uv sync --locked`, or set `UV_PROJECT_ENVIRONMENT` to a path without `:` before running uv commands. Plain `uv sync --locked` works. Moving or renaming the parent folder would need owner approval.
- M5 acquisition and licensing: owner declined competition participation on 2026-12-19; files came from a public Zenodo mirror whose metadata declares CC BY 4.0 with Kaggle as creator. Original Kaggle competition rules remain separately recorded (non-commercial use, no redistribution to non-participants). No Kaggle login, account access, or rules acceptance occurred. Raw data stays local, read-only, uncommitted, and unredistributed. License review remains necessary before any public demo or derived-data release.
- Data observations needing modeling care: 68.00% of evaluation sales cells and 68.20% of validation sales cells are zero; zeros may include stockouts and there is no inventory/stockout field. Sell prices have no null values inside present rows but rows exist only for store-item-week combinations present in the file.
- Verified the locked data, ML, and serving dependencies on CPython 3.15.3 and the dashboard on Node 24.19.0. LightGBM on the tested Intel Mac requires the Homebrew libomp runtime. An isolated EDA run used Matplotlib 3.11.2 and reproduced all eight original figure checksums.
- Holdout baseline predictions were retained as aggregate metrics. The local evidence files and figures are excluded from Git. The release scope and license review remain open.

## Important Decisions (Approved by Owner 2026-12-19)

- ADR-001: uv with CPython 3.15.3 pinned and lock file; initial 3.12 was conservative and superseded. Fallback only if ENV-001 fails and the owner approves a version change.
- [ADR-002](decisions/ADR-002-dataset-selection.md): the owner reaffirmed a fixed local M5 subset after comparing newer datasets. FreshRetailNet-50K is a candidate for a follow-up stockout evaluation. The owner declined competition participation; DATA-001 used the public Zenodo mirror without Kaggle login and recorded provenance and license caveats.
- ADR-003: rolling-origin backtesting with untouched final 28-day holdout.
- ADR-004: baselines first, then LightGBM; no deep learning in MVP.
- ADR-005: raw CSV immutable, processed Parquet, local versioned artifacts, no database in MVP.
- ADR-006: accepted as provisional direction; no deployment now, compare native Ubuntu VPS with Nginx and systemd against Docker in Phase 7.
- Initial publication: MIT was selected for project code and documentation at the owner's request. M5 dataset terms are recorded separately from the project code license.

## Latest Experiment Results

On the reserved 28-day holdout, LightGBM Tweedie achieved 48.48% WAPE versus 53.08% for the moving-average baseline (8.66% relative reduction using unrounded scores). The baseline performed better for intermittent products. See the [final evaluation](experiments/EXP-FINAL-holdout.md) and [model card](experiments/MODEL_CARD.md).

## Updated Documentation

The [README](../README.md), [runbook](deployment/LOCAL_RUNBOOK.md), [API contract](deployment/API_CONTRACT.md), [artifact format](deployment/ARTIFACT_FORMAT.md), and task reports describe the local MVP and its verification.

## Environment and Compatibility Observations

Initial ENV-001 and DATA-001 measurements on 2026-12-19, before the full model and frontend dependencies were added:

- Platform: macOS 15.7.9 build 24G830 on x86_64 (Intel Core i7-7700HQ).
- Memory: 16 GiB (17,179,869,184 bytes); 8 logical CPUs.
- Host Python: 3.15.3 (Homebrew, `/usr/local/bin/python3`). The project does not use it directly.
- Project interpreter: uv-managed CPython 3.15.3 at `~/.local/share/uv/python/cpython-3.15.3-macos-x86_64-none/bin/python3.15`; `.venv/pyvenv.cfg` reports `version_info = 3.15.3`. Interpreter build reported by `.venv/bin/python`: `3.15.3 (main, Dec 15 2026, 20:34:55) [Clang 23.1.3]`.
- uv: 0.14.0 (5fa93ac02 2026-12-17 x86_64-apple-darwin), installed at `~/.local/bin/uv` with `UV_NO_MODIFY_PATH=1`; no shell profiles edited.
- `uv python install 3.15.3`: downloaded 23.9 MiB and reported installation in 22.99 s; installed tree 74 MB on disk.
- `uv lock`: resolved 14 packages in 4.85 s; `uv.lock` is 40,876 bytes.
- Clean cold sync (`uv sync --locked --no-cache`, `.venv` absent): 35.39 s wall time, 13 packages prepared in 33.73 s and installed in 82 ms. `.venv` was 49 MB immediately after sync and 57 MB after running the tools.
- Clean warm-cache rebuild (`rm -rf .venv && uv sync --locked`): 0.15 s wall time, 13 packages installed in 49 ms.
- Installed versions: pytest 9.2.0, Ruff 0.17.8, mypy 2.5.0 (compiled: no), build backend uv_build 0.14.0. No ML or optional plotting/frontend packages installed.
- Checks: pytest 2 passed in 0.08 s; `ruff check .` all checks passed; `ruff format --check .` 28 files already formatted (before DATA-001 docs added); `mypy` success, no issues in 2 source files (9.79 s wall time, cold cache).
- Git: initial commit `9e034ce` on `main` is on `origin`; DATA-001 and recent documentation updates are uncommitted. Raw M5 files are ignored by Git; `git status --short --ignored data/raw/m5` reports `!! data/raw/m5/` only.
- Host limitation: `uv run` fails inside the `AI:ML` path with `error: path segment contains separator ':'`. Direct `.venv/bin/...` commands work; `UV_PROJECT_ENVIRONMENT` pointed at a temporary path without `:` made `uv run --locked pytest`, Ruff, and mypy pass.
- Local disk footprint: `.venv` 57 MB, managed CPython 74 MB, uv cache 53 MB, uv binary about 38 MB. Raw M5 folder 476 MB on disk (archive 48,009,163 bytes + extracted CSVs 450,472,284 bytes = 498,481,447 bytes total).
- M5 acquisition: Zenodo record 12636070 archive downloaded in 118.61 s wall time, MD5 `86f57416a314197f40a17cc6fc60cbb4`, SHA-256 `0349ba38a2efd30d0f5acc6394c1110e140e1a990c650d7b5ca44c5b25dd12f5`; `unzip -tq` passed; extraction 2.04 s. Five CSVs: 1,969 calendar rows; 30,490 rows each sales file (1,947 and 1,919 columns; 59,181,090 and 58,327,370 sales cells; zero share 68.00% and 68.20%; no missing/negative/non-integer cells); 60,980 sample submission rows (all forecast cells zero); 6,841,121 price rows (min 0.01, max 107.32, no blank/non-positive price). Full checksums and schema in `docs/data/M5_PROVENANCE.md`.

## Gated work

The local MVP and its portfolio README are complete. The roadmap separates production monitoring, hosted CI, deployment and public release. GitHub publication and deployment require separate owner authorization. A public demo or derived M5 release also requires review of the license provenance.

## Latest Channel Update

Independent QA passed the local implementation and recomputed the holdout scores from stored predictions. The runbook reproduces the dashboard and batch export on the verified host.
