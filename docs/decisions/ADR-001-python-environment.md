# ADR-001 - Python Environment Management

- Decision ID: ADR-001
- Status: Accepted by owner on 2026-12-19. Revised the same day from the initial Python 3.12 proposal to Python 3.15.3 after checking actual wheel availability.
- Date: 2026-12-17, revised 2026-12-19
- Owners: Tech Lead Portfolio, Executioner Portfolio

## Context

The project is Python-based and must be reproducible by the owner on a modest consumer machine. The host, observed on 2026-12-17 and confirmed 2026-12-19, is macOS 15.7.9 on x86_64 (Intel) with 16 GB RAM, 8 logical CPUs, and Python 3.15.3. At the Phase 0 gate, `uv` was not installed; the latest version on PyPI was 0.14.0. ENV-001 installed uv 0.14.0 on 2026-12-19 (see runtime verification below). The owner's target constraint is about 8 GB RAM and a consumer CPU. Dependencies must be pinned and restored reliably during interviews or future sessions.

## Problem

Choose a Python environment and dependency management approach that is simple, fast, reproducible, and compatible with the data and machine learning stack without installing unnecessary packages. The owner asked why the initial proposal pinned Python 3.12 instead of a newer version.

## Considered Alternatives

1. **Python 3.15.3 with uv (accepted).** Current stable CPython available for Intel macOS through python-build-standalone, with matching wheels for the planned core stack checked on 2026-12-19.
2. **Python 3.14.11 or 3.13.18.** Both available with wheels; would work, but older than necessary with no compatibility advantage found for this stack.
3. **Python 3.12.16.** Initial conservative proposal. Still supported, but chosen without checking current wheel availability; after checking, no reason remains to stay that old for this project.
4. **Python 3.16.0a3.** Alpha prerelease, rejected for reproducibility and stability.
5. **pip with requirements files, Conda, or Poetry.** Workable alternatives, but uv matches the owner preference, is fast, and produces a single lock file.

## Verification Performed on 2026-12-19

Static availability checks, not yet an installed runtime test:

- python-build-standalone release `20261215` (published 2026-12-15) lists `cpython-3.15.3+20261215-x86_64-apple-darwin-install_only.tar.gz`, so uv can provision CPython 3.15.3 on this Intel Mac. uv 0.14.0 is available on PyPI.
- PyPI latest releases inspected for Python 3.15 wheels compatible with macOS x86_64:
  - NumPy 2.5.5: `cp315-cp315-macosx_10_15_x86_64` and `macosx_14_0_x86_64` wheels.
  - Pandas 3.1.2: `cp315-cp315-macosx_10_15_x86_64` wheel.
  - PyArrow 26.0.1: `cp315-cp315-macosx_12_0_x86_64` wheel.
  - SciPy 1.18.1 and scikit-learn 1.10.0: cp315 macOS x86_64 wheels.
  - Pydantic Core 2.50.5: cp315 macOS x86_64 wheel; FastAPI, Pydantic, Uvicorn, pytest, and most helpers are pure Python wheels.
  - LightGBM 4.7.0: `py3-none-macosx_10_15_x86_64` wheel, Python-version independent tag and compatible with macOS 15.
  - Ruff 0.17.8: standalone binary wheel for macOS x86_64.
- The host macOS 15.7.9 satisfies the `macosx_10_15`, `10_12`, and `12_0` wheel platform tags listed above.

Polars was not verified as the primary data library in this check, so the plan keeps Pandas as the default, with Polars only if a later install test confirms support. The stack intentionally excludes TensorFlow and PyTorch, which are the most likely packages to lag new Python versions.

### Runtime Verification in ENV-001 (2026-12-19)

- uv 0.14.0 was installed and provisioned uv-managed CPython 3.15.3 (`cpython-3.15.3-macos-x86_64-none`) on this host. `.venv/pyvenv.cfg` reports `version_info = 3.15.3`.
- `uv lock` resolved 14 packages. `uv sync --locked --no-cache` from an absent `.venv` installed the project and its dev tooling with no wheel or build failures (13 installed packages on macOS: the project plus 12 dependencies; `colorama` is Windows-only).
- Installed dev tools: pytest 9.2.0, Ruff 0.17.8, mypy 2.5.0. Smoke tests, `ruff check .`, `ruff format --check .`, and strict mypy all passed. The build backend `uv_build==0.14.0` built the package successfully.
- Installed uv, CPython, and dev-tool versions matched the metadata recorded above; no version fallback was needed. ML and optional packages remain uninstalled and will be runtime-checked when a phase first requires each one.
- Host caveat: workspace path `AI:ML` contains `:`, so plain `uv run` fails in uv 0.14.0 with `error: path segment contains separator ':'`. Direct `.venv/bin/...` commands work; `UV_PROJECT_ENVIRONMENT` set to a no-colon path made `uv run --locked` pass. See [ENV-001 report](../tasks/ENV-001.md).

## Selected Option

Use `uv` with CPython **3.15.3** pinned in `.python-version`, dependencies declared in `pyproject.toml`, and a committed `uv.lock`. All commands use `uv run`; restore with `uv sync --locked`. Install only what each phase needs. ENV-001 must verify the actual install and run a smoke test; if a concrete package fails at that point, document the blocker and step down to Python 3.14.11 (or 3.13.18) with owner notification and an update to this ADR.

## Justification

- 3.15.3 is the current stable CPython on the host and is provisionable by uv for this Intel Mac.
- Every planned core dependency checked has a compatible Python 3.15 or Python-independent macOS x86_64 wheel, so choosing the older 3.12 would be unnecessary conservatism.
- Matches the owner's preference for a current version and reduces version drift between the host and project environment.
- uv still provides a pinned, reproducible environment independent of the system Python.

## Consequences

- The project targets Python 3.15.3, not 3.12. Initial docs that said 3.12 are superseded by this revision.
- Runtime verification of the ENV-001 toolchain succeeded on 2026-12-19. The ML stack is still not installed; its wheel metadata is static evidence only until the phase that first requires each package.
- If an unforeseen dependency lacks support in a later phase, the team either selects a compatible alternative with justification or steps down to Python 3.14.11 with owner approval; it never silently changes the pinned version.
- Development and training remain native, no Docker.

## Limitations

- Wheel metadata was checked on 2026-12-19; newer releases can change support, and the lock file will freeze tested versions.
- Optional future packages for dashboards or monitoring are not yet verified on 3.15 and will be checked when that phase needs them.

## Conditions for Revisiting

- ENV-001 fails to install or smoke-test the locked environment on Python 3.15.3.
- A required dependency for a later phase lacks Python 3.15 support on macOS x86_64 and no reasonable alternative exists.
- Any revision is recorded here and communicated to the owner.
