# QA Review - QA ENV-001: Independent Review of the Repository and Python Environment Foundation

- Task ID: QA-ENV-001 (independent review of ENV-001)
- Reviewer: QA / Reviewer Portfolio (independent)
- Review date: 2026-12-19 (QA verification time). Dates 2026-12-17/2026-12-19 inside the task documents are historical records by the author.
- Object of review: ENV-001 local repository and Python environment work in `~/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting`, against `AGENTS.md`, `docs/TASKS.md` (ENV-001 spec), `docs/reviews/QA_STRATEGY.md` (Phase 1 gate, section 3; output requirements, section 4), and the ENV-001 task report.
- Scope limits respected: QA made no commit, did not change the Git index, remotes, or Python versions, did not touch Kaggle or download datasets, installed no ML packages, did not modify shell profiles, and did not move the workspace. The project `.venv` was left byte-identical (verified by checksum before and after QA activity). Changes are limited to this review file.

## 1. Verdict

**PASS: ENV-001 is technically ready**, with two Low findings and documented limitations. This is a verdict on technical readiness only.

- No Critical or High findings. All core acceptance criteria from `docs/TASKS.md` were independently reproduced: clean restore from lock, passing smoke tests, lint, format check, strict type check, and correct Git ignore/status behavior.
- **The initial commit remains separate and pending.** The owner has approved Phase 0 and Python 3.15.3, but has not yet approved the proposed commit message `chore: initialize Python 3.15.3 project environment`. The repository currently has zero commits; nothing in this review approves or requests that commit. Tech Lead and owner handle it.

## 2. Files and State Reviewed

- Project files: `pyproject.toml`, `uv.lock`, `.python-version`, `.gitignore`, `src/demand_forecasting/__init__.py`, `src/demand_forecasting/py.typed`, `tests/test_smoke.py`, `README.md`, `AGENTS.md`, `docs/TASKS.md`, `docs/PROGRESS.md`, `docs/decisions/ADR-001-python-environment.md`, `docs/tasks/ENV-001.md`.
- Repository state: branch `main`, zero commits (`git log` reports "does not have any commits yet"), no remotes, 33 untracked files (`git ls-files --others --exclude-standard | wc -l` = 33), matching the task report.
- `.venv` snapshot before QA activity: SHA-256 of `.venv/pyvenv.cfg` = `d6ca7a14...681c032`, `.venv/bin/python` = `887dd243...0f00c1dc89`, size 58,708 KB. After all QA commands: identical checksums and size. QA did not run any sync against the project's default environment.

## 3. Method and QA Reproduction (commands and actual results, 2026-12-19)

### 3.1 Clean restore from the lock on an isolated environment

QA copied `pyproject.toml`, `uv.lock`, `.python-version`, `src/`, `tests/`, and `README.md` to a scratch directory with no `:` in its path (`$TMPDIR/qa-env001-isolated`) and ran, with no pre-existing venv:

| Command | Actual result |
|---|---|
| `uv sync --locked --no-cache` (isolated copy) | Resolved 14 packages; installed the full dev set (`pytest==9.2.0`, `ruff==0.17.8`, `typing-extensions==4.16.0`, mypy stack, and the editable project) in 15.10 s wall time. No failures. |
| `<isolated>/.venv/bin/pytest -q` | `2 passed` |
| `<isolated>/.venv/bin/ruff check .` | `All checks passed!` |
| `<isolated>/.venv/bin/ruff format --check .` | `3 files already formatted` (fewer files in the copy; expected) |
| `<isolated>/.venv/bin/mypy` | `Success: no issues found in 2 source files` |
| `<isolated>/.venv/bin/python` metadata check | `(3, 15, 3)`; package version `0.1.0` |

Note on timing: the task report records a 35.39 s cold sync (first-ever package download into an empty uv cache). QA's reproduction took 15.10 s because uv's managed Python was already provisioned on this host and the package download path was warm. The difference is cache state, not a discrepancy; both runs restored the same 13 installed packages from the same lock with no errors.

### 3.2 Checks inside the project's existing environment (read-only tool runs)

| Command | Actual result |
|---|---|
| `uv --version` (project dir) | `uv 0.14.0 (5fa93ac02 2026-12-17 x86_64-apple-darwin)` - matches the task report exactly |
| `uv lock --check` | `Resolved 14 packages in 8ms` - lock is consistent with `pyproject.toml` |
| `.venv/bin/pytest -q` | `2 passed in 0.03s` |
| `.venv/bin/ruff check .` | `All checks passed!` |
| `.venv/bin/ruff format --check .` | `28 files already formatted` - matches the report's 28 exactly |
| `.venv/bin/mypy` | `Success: no issues found in 2 source files` |
| `.venv/bin/pytest --version` / `ruff --version` / `mypy --version` / `python --version` | pytest 9.2.0, ruff 0.17.8, mypy 2.5.0 (compiled: no), Python 3.15.3 - all match the report |
| `ls .venv/lib/python3.15/site-packages` | Only dev tooling and the project package. No ML, data, web, or database packages. `colorama` correctly absent on macOS (Windows-conditional in the lock) |
| `.venv/bin/python` resolved path | `~/.local/share/uv/python/cpython-3.15.3-macos-x86_64-none/bin/python3.15` - uv-managed CPython 3.15.3 as documented; `pyvenv.cfg` shows `uv = 0.14.0`, `version_info = 3.15.3` |

### 3.3 Colon-path blocker and the two documented workarounds

- **Blocker reproduced:** in the project directory, plain `uv run --locked pytest -q` exits 2 with `error: path segment contains separator `:` `. This confirms the documented `AI:ML` path limitation: uv 0.14.0 prepends `.venv/bin` (containing `:`) to the child `PATH`, which Unix cannot represent. `uv sync --locked` is unaffected because it spawns no child command.
- **Workaround 1 (direct `.venv/bin` tools) verified:** all four checks above ran successfully via `.venv/bin/pytest`, `.venv/bin/ruff`, `.venv/bin/mypy` in the project directory.
- **Workaround 2 (`UV_PROJECT_ENVIRONMENT`) verified and it meets the `uv run` criterion:** QA set `UV_PROJECT_ENVIRONMENT` to a fresh no-colon path (`/private/var/folders/.../opencode/qa-env001-uvrun`) and ran, inside the project directory: `uv sync --locked` (succeeded, full install), `uv run --locked pytest -q` (`2 passed`), `uv run --locked ruff check .` (`All checks passed!`), `uv run --locked ruff format --check .` (`28 files already formatted`), `uv run --locked mypy` (`Success: no issues found in 2 source files`). This proves the README's second route genuinely satisfies the "use `uv run`" requirement despite the colon in the workspace path. The project `.venv` was not touched by this route (checksums unchanged).
- QA assessment: the limitation is a genuine, external host-path constraint, honestly documented in the README, task report, and ADR-001, with two working mitigations. It does not invalidate the environment work, and renaming/moving the parent folder is correctly marked as an owner decision outside the project. No Python version change is needed, and none was made.

### 3.4 Git ignore and status

- `git status --short --ignored` shows exactly `.venv/`, `.mypy_cache/`, `.pytest_cache/`, `.ruff_cache/`, and the two `__pycache__/` directories as ignored; nothing unexpected is tracked or staged.
- `git check-ignore -v` confirms `.venv/bin/python`, cache files, `data/raw/sample.csv` (`*.csv`), `data/processed/sample.parquet` (`*.parquet`), `artifacts/model.joblib` (`*.joblib`), and `.env` are ignored, while `.env.example`, `uv.lock`, `.python-version`, `pyproject.toml`, and `README.md` are not ignored. Matches the task report.
- Zero commits, no remotes, branch `main`: verified.
- No secrets found in the new files; no `.env` exists; the install command used `UV_NO_MODIFY_PATH=1` (no shell profile changes).

### 3.5 Lock integrity

- `uv.lock` (40,876 bytes) contains 121 `hash =` entries, 13 packages resolved from `{ registry = "https://pypi.org/simple" }`, and 1 editable source (the project itself). `requires-python = "==3.15.3"` in both `pyproject.toml` and the lock. `uv lock --check` passes.
- The 14 locked names match the report's list exactly; no runtime or ML dependency is present.

## 4. Findings

| ID | Severity | Finding | Evidence | Required action |
|---|---|---|---|---|
| F-1 | Low | `requires-python = "==3.15.3"` is an exact-equality pin, so any future patch bump (for example 3.15.4) requires a coordinated change to `pyproject.toml`, `uv.lock`, `.python-version`, and ADR-001. The task report and ADR already document the trade-off, but the owner-facing cost should stay visible when a bump is ever proposed. | `pyproject.toml` line 6; `uv.lock` `requires-python`; ENV-001 report "Expected trade-offs". | None now. When a bump is proposed, update all four artifacts together with owner approval (Tech Lead/Executioner). |
| F-2 | Low | The two documents give two different example paths for the `UV_PROJECT_ENVIRONMENT` workaround: the task report used a temporary OS scratch path (`/private/var/folders/.../opencode/idf-venv`), the README uses the durable default (`$HOME/.cache/uv-envs/intelligent-demand-forecasting`). QA verified the mechanism with a third no-colon path, not the literal README command. A scratch path can be cleaned by the OS, so a user following the task report's example verbatim could lose the environment later. | `docs/tasks/ENV-001.md` lines 93-103 vs `README.md` lines 89-97; QA reproduction in section 3.3. | Keep the README as the canonical instruction (durable `$HOME/.cache` default); optionally add one sentence in the task report pointing to the README path as the persistent choice. Low urgency. |

No Medium, High, or Critical findings were identified.

## 5. Positive Verifications (summary)

1. Clean restore from the lock works in a fresh, isolated directory; all 13 packages install; smoke tests, lint, format, and strict mypy pass (section 3.1, 3.2).
2. Tool and interpreter versions match the task report and ADR-001 metadata exactly (uv 0.14.0 build `5fa93ac02 2026-12-17`, CPython 3.15.3 uv-managed, pytest 9.2.0, Ruff 0.17.8, mypy 2.5.0, uv_build 0.14.0).
3. The `.venv` uses the uv-managed 3.15.3 interpreter, not the host Homebrew Python; `pyvenv.cfg` confirms the pin.
4. No ML/data/web/database packages are installed; `colorama` is correctly absent on macOS.
5. Git hygiene is correct: zero commits, no remotes, 33 untracked files, all generated artifacts and data patterns ignored, lock and project definition visible to Git.
6. The colon-path blocker is real, reproduced, and both documented mitigations work; the `UV_PROJECT_ENVIRONMENT` route satisfies plain `uv run` end to end.
7. Documentation consistency: README, `docs/tasks/ENV-001.md`, `docs/TASKS.md`, `docs/PROGRESS.md`, and ADR-001 all agree on status ("Under Review", QA pending), measured numbers, and the path limitation. No document claims QA approval.
8. Environment-vs-metadata table in the task report is accurate for every row QA could check; ML/optional packages are correctly marked "not runtime-verified".
9. Project `.venv` remained byte-identical across the whole review (SHA-256 before/after).

## 6. Unverified Items (not tested by QA)

1. Plain `uv sync --locked` against the project's default `.venv` was deliberately not re-executed by QA (to leave the project environment untouched); it is supported by the identical isolated restore, the env-var sync in the project directory, `uv lock --check`, and the intact documented `.venv`, but QA did not watch the exact default-path command run.
2. The README's literal `UV_PROJECT_ENVIRONMENT="$HOME/.cache/uv-envs/..."` command line was not executed; QA verified the same mechanism with a different no-colon path (F-2).
3. First-ever cold setup on a machine with no uv cache and no managed Python (the report's 35.39 s scenario); QA's cold sync started from an already-provisioned uv-managed Python.
4. `uv python install 3.15.3` download size and duration claims (23.9 MiB, 22.99 s) are historical author measurements; the resulting interpreter presence, path, and version were verified, the download metrics were not.
5. Cross-platform behavior (Linux/Windows) and a real Windows install (where `colorama` becomes active) are untested.
6. Runtime compatibility of the ML/optional stack (NumPy, Pandas, PyArrow, SciPy, scikit-learn, LightGBM, FastAPI, and the plotting/frontend tooling) on CPython 3.15.3 - intentionally out of scope, remains for the phase that first needs each package (this closes the Phase 0 follow-up only for the dev toolchain).
7. `uv build` / wheel publishing and CI workflows (Phase 7, gated).
8. Whether the owner approves the proposed commit message; that approval is pending and outside this review.

## 7. Verification of Earlier Findings

Phase 0 QA-001 findings (`docs/reviews/QA_PHASE_0_REVIEW.md`):

- F-1 (M5 file list/size) and F-2 (license terms): unchanged, still deferred to DATA-001 as planned. ENV-001 did not touch dataset matters.
- F-3 (unverified plotting/frontend packages on cp315): unchanged; ENV-001 explicitly did not install them.
- F-4 (IJF citation year), F-5 (AGENTS.md "section 13" reference), F-7 (8 GB vs 16 GB wording): not yet addressed; still Low, non-blocking.
- **F-6 (no project LICENSE planned) was partially acted on in the right direction:** ENV-001 explicitly records that no `LICENSE` file was added and the code license remains open with the owner before publication (task report "Implementation Details" and README "Data and licensing"). The decision itself is still open, as expected.
- No earlier finding was contradicted by ENV-001 work.

## 8. Next Steps (for Tech Lead and owner)

1. Record this verdict and set ENV-001 status in `docs/TASKS.md`, the ENV-001 task report QA section, and `docs/PROGRESS.md` (Tech Lead; outside QA's change scope).
2. Ask the owner to approve the proposed initial commit message `chore: initialize Python 3.15.3 project environment`; commit locally only after approval. This is the single remaining action gating the first commit and is explicitly separate from this technical verdict.
3. Decide the code license (Phase 0 QA F-6) before any publication; not needed for DATA-001 to start.
4. Proceed to DATA-001 only after the owner signs in to Kaggle and accepts the M5 competition rules; verify file sizes/checksums against the M5 data tab then (Phase 0 QA F-1/F-2 close there).
