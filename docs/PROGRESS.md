# Project Progress

Last updated: 2026-12-19

## Current Status

- Current milestone: Phase 1, Project Foundation and Data Engineering. Phase 0 was approved by the owner on 2026-12-19 and passed independent QA.
- Latest completed task: ENV-001 Repository and Python Environment Foundation. [Independent technical QA](reviews/QA_ENV_001_REVIEW.md) passed on 2026-12-19.
- Implementation status: initial repository baseline on `main`. uv 0.14.0 installed and uv-managed CPython 3.15.3 provisioned. Project definition, lock file, package skeleton, smoke tests, Ruff, and mypy are in place and verified. No dataset downloaded, no model trained, no ML package installed, no deploy.
- Next task: DATA-001. The owner must sign in to Kaggle and accept the M5 competition rules before acquisition.

## Completed

- PLAN-001: documented the MVP, dataset choice, architecture, temporal validation, evaluation, and learning plan; owner approved on 2026-12-19.
- QA-001: passed with 3 Medium and 4 Low findings. QA confirmed all 22 Phase 0 items, checked the validation and metrics design, and reproduced the Python package metadata checks. See [the independent review](reviews/QA_PHASE_0_REVIEW.md).

- ENV-001: independent QA restored the locked environment from scratch and reproduced both ways of running the checks on this host. Two Low findings were documented. See [the task report](tasks/ENV-001.md) and [the review](reviews/QA_ENV_001_REVIEW.md).

## Outstanding Findings

- Host path limitation: the workspace path contains `AI:ML` with a colon. In uv 0.14.0, `uv run ...` fails inside this path with `error: path segment contains separator ':'` because `.venv/bin` cannot be added to Unix `PATH`. Verified alternatives: call `.venv/bin/pytest`, `.venv/bin/ruff`, and `.venv/bin/mypy` directly after `uv sync --locked`, or set `UV_PROJECT_ENVIRONMENT` to a path without `:` before running uv commands. Plain `uv sync --locked` works. Moving or renaming the parent folder would need owner approval.
- Verify the M5 rules, file inventory, archive and extracted file sizes, checksums, and recorded counts in DATA-001. The prior Kaggle figures were estimates used for planning.
- ML, optional, and frontend package compatibility on CPython 3.15.3 remains statically checked only; verify each package when its phase first installs it.
- Verify secondary figures for Favorita or Rossmann before using either dataset. The approved MVP uses M5.

## Important Decisions (Approved by Owner 2026-12-19)

- ADR-001: uv with CPython 3.15.3 pinned and lock file; initial 3.12 was conservative and superseded. Fallback only if ENV-001 fails and the owner approves a version change.
- ADR-002: M5 Forecasting via fixed local subset; Rossmann fallback only with owner approval.
- ADR-003: rolling-origin backtesting with untouched final 28-day holdout.
- ADR-004: baselines first, then LightGBM; no deep learning in MVP.
- ADR-005: raw CSV immutable, processed Parquet, local versioned artifacts, no database in MVP.
- ADR-006: accepted as provisional direction; no deployment now, compare native Ubuntu VPS with Nginx and systemd against Docker in Phase 7.
- Initial publication: MIT was selected for project code and documentation at the owner's request. M5 remains subject to the competition rules.

## Latest Experiment Results

None. No experiments have been run. No metrics are claimed.

## Updated Documentation

ENV-001 added the task report and updated README setup and ADR-001 runtime verification. This progress log, the backlog, the README status, and the task report reflect the independent review.

## Environment and Compatibility Observations

Observed and verified on 2026-12-19:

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
- Checks: pytest 2 passed in 0.08 s; `ruff check .` all checks passed; `ruff format --check .` 28 files already formatted; `mypy` success, no issues in 2 source files (9.79 s wall time, cold cache).
- Git at the implementation checkpoint: initialized locally on `main` (`git init -b main`), no commits, no remotes. `.venv/`, caches, bytecode, `data/`, `artifacts/`, `.env`, and data/model file patterns verified ignored; `.python-version`, `pyproject.toml`, and `uv.lock` are not ignored.
- Host limitation: `uv run` fails inside the `AI:ML` path with `error: path segment contains separator ':'`. Direct `.venv/bin/...` commands work; `UV_PROJECT_ENVIRONMENT` pointed at a temporary path without `:` made `uv run --locked pytest`, Ruff, and mypy pass.
- Local disk footprint: `.venv` 57 MB, managed CPython 74 MB, uv cache 53 MB, uv binary about 38 MB.

## Upcoming Tasks

1. DATA-001 acquire M5 with owner Kaggle access and record actual rules, checksums, and counts.
2. DATA-002 validate and preprocess to Parquet subset.

## Latest Channel Update

ENV-001 passed independent technical QA. Both documented workarounds for `uv run` on the `AI:ML` path passed. The owner authorized the initial repository publication and asked for a README case study. M5 acquisition has yet to start.
