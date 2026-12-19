# Intelligent Demand Forecasting

A retail forecasting case study that asks how many units of each product a store is likely to sell over the next 7, 14, and 28 days.

**Status: local MVP completed and independently reviewed.** The API and dashboard serve 7-, 14-, and 28-day forecasts for 140 products at store CA_1. [QA report](docs/reviews/QA_LOCAL_MVP_REVIEW.md) · [Local demo](#run-the-local-demo) · [Data provenance](docs/data/M5_PROVENANCE.md)

## Case study

### Problem

Store planners have to decide how much stock to carry across products and locations. A storewide sales total can hide a slow seller or a weekly peak in a specific item. The project forecasts daily unit sales for each product and store, the level at which planners make those decisions.

Recorded sales serve as a proxy for demand. A stockout can suppress sales, and M5 does not provide stock on hand, stockout flags, or supplier lead times.

### Method

1. **Prepare the data.** Use a fixed subset of the M5 Forecasting competition data. Select store CA_1 by metadata, then select 20 products per department using only sales available by the first validation cutoff. Store the cleaned daily sales history in Parquet.
2. **Compare simple baselines first.** Carry forward the last observed sales, repeat the weekly pattern, and average recent sales. Then compare a LightGBM model on the same products, stores, forecast dates, and horizons.
3. **Backtest in time order.** At several historical cutoff dates, train with information available at the cutoff and score the following days. Reserve the final 28 days of labeled history for a one-time evaluation after model selection.
4. **Measure errors by segment.** Use weighted absolute percentage error (WAPE) as the main metric and report absolute error, larger misses, and systematic over- or under-forecasting. Break results down by forecast horizon, store, and product group. [Evaluation design](docs/PROJECT_SPEC.md#31-evaluation-strategy-and-metrics)

### Solution

The pipeline validates M5, runs four historical backtests, freezes the selected LightGBM Tweedie model, and evaluates it on the final labeled window. A batch export refits the chosen model using all available labels, then generates a checksummed bundle. FastAPI reads the bundle at startup, and the Next.js dashboard shows recorded sales, predicted sales, and the validation benchmark. [Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md)

```mermaid
flowchart LR
    A["M5 sales and calendar data"] --> B["Validated daily sales in Parquet"]
    B --> C["Backtests and model selection"]
    C --> D["Versioned forecast bundle"]
    D --> E["FastAPI"]
    E --> F["Next.js dashboard"]
```

### Impact

On the held-out period from 25 April through 22 May 2016, the model achieved **48.48% WAPE** over 28 days versus **53.08%** for the 28-day moving average. WAPE divides total absolute unit error by total recorded sales. Lower is better. The reduction was **4.60 percentage points**, or **8.66% relative** using unrounded scores. [Final evaluation](docs/experiments/EXP-FINAL-holdout.md)

| Forecast horizon | LightGBM Tweedie | Moving average |
|---|---:|---:|
| 7 days | 47.87% | 53.89% |
| 14 days | 48.23% | 53.32% |
| 28 days | 48.48% | 53.08% |

The moving average performed better for products with intermittent sales. The experiment covers one store and one historical holdout. Inventory savings, stockout reductions, performance at other stores, and current demand remain unmeasured. [Model card](docs/experiments/MODEL_CARD.md)

## Repository guide

| Area | Start here |
|---|---|
| Python package and checks | [Project configuration](pyproject.toml) · [Dependency lock](uv.lock) · [Package](src/demand_forecasting/) · [Smoke tests](tests/test_smoke.py) |
| Design and decisions | [Project specification](docs/PROJECT_SPEC.md) · [Decision records](docs/decisions/) · [Dataset research](docs/data/DATASET_RESEARCH.md) · [M5 provenance](docs/data/M5_PROVENANCE.md) |
| Project tracking and learning | [Backlog](docs/TASKS.md) · [Implementation report](docs/tasks/ENV-001.md) · [Learning guide in Bahasa Indonesia](docs/LEARNING_GUIDE.md) |

## Environment setup

The Python environment is pinned to CPython 3.15.3 and was verified with uv 0.14.0. Run these commands from the repository root. Initial setup needs network access.

```sh
# Install uv if needed
curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh
export PATH="$HOME/.local/bin:$PATH"

uv python install 3.15.3
uv sync --locked

uv run --locked pytest -q
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
```

On the tested Intel Mac, install the system OpenMP runtime with `brew install libomp` before using LightGBM. The dependency restore and fixture-based checks can run without M5. Checks requiring the real dataset or model artifacts may be skipped on a clean checkout. [Measured setup results](docs/tasks/ENV-001.md#actual-results)

### Host path limitation with `uv run`

On the original development machine, the checkout is under a directory named `AI:ML`. The colon prevents uv 0.14.0 from adding that virtual environment to the Unix command search path. Set the environment location to a path without a colon, then repeat the sync and checks above.

```sh
export UV_PROJECT_ENVIRONMENT="$HOME/.cache/uv-envs/intelligent-demand-forecasting"
uv sync --locked
uv run --locked pytest -q
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
```

You can also keep the default environment and invoke the tools directly after `uv sync --locked`, for example `.venv/bin/pytest -q`. QA reproduced both approaches on the development machine. [Path reproduction details](docs/reviews/QA_ENV_001_REVIEW.md#33-colon-path-blocker-and-the-two-documented-workarounds)

## Run the local demo

The API needs the verified bundle in `artifacts/mvp/`. The existing local workspace already has it. To rebuild it from the authorized M5 files under `data/raw/m5/`, see the [reproduction guide](docs/deployment/LOCAL_RUNBOOK.md#rebuild-from-m5).

Start the API from the repository root after dependency restore.

```sh
.venv/bin/python -m uvicorn demand_forecasting.serving.app:app --host 127.0.0.1 --port 8000
```

In another terminal, start the dashboard. The tested versions are Node 24.19.0 and pnpm 11.25.0.

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm build
pnpm start
```

Open the [local dashboard](http://127.0.0.1:3000). The demo forecasts from the historical cutoff of **22 May 2016**. The comparison panel shows WAPE from historical validation across four cutoffs. The results table uses the fit through 24 April. The dashboard forecasts use the same recipe refit through 22 May after scoring. The dashboard forecast dates have no recorded sales labels in the supplied data. [Local runbook](docs/deployment/LOCAL_RUNBOOK.md) · [API reference](docs/deployment/API_CONTRACT.md)

## Data and licensing

M5 Forecasting originates from Kaggle under its competition rules. Following the owner's instruction not to join the competition, the raw files were downloaded on 2026-12-19 from the public Zenodo mirror https://zenodo.org/records/12636070 (DOI 10.5281/zenodo.12636070), whose metadata declares CC BY 4.0 with Kaggle as creator. The raw data stays local, uncommitted, and is not redistributed. See [M5 provenance](docs/data/M5_PROVENANCE.md) and [dataset research](docs/data/DATASET_RESEARCH.md) for checksums, schema facts, and license caveats; review licensing before any public demo or derived-data release.

Project code and documentation are available under the [MIT License](LICENSE). The M5 dataset is governed by its own terms.
