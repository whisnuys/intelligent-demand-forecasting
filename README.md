# Intelligent Demand Forecasting

A retail forecasting case study that asks how many units of each product a store is likely to sell over the next 7, 14, and 28 days.

**Current stage: project foundation.** The pinned Python environment and development checks passed independent QA. Dataset acquisition, forecasting, and the dashboard are planned. [Project progress](docs/PROGRESS.md) · [QA report](docs/reviews/QA_ENV_001_REVIEW.md)

## Case study

### Problem

Store planners have to decide how much stock to carry across products and locations. A storewide sales total can hide a slow seller or a weekly peak in a specific item. The project forecasts daily unit sales for each product and store, the level at which planners make those decisions.

Recorded sales serve as a proxy for demand. A stockout can suppress sales, and M5 does not provide stock on hand, stockout flags, or supplier lead times.

### Method

1. **Prepare the data.** Use a fixed subset of the M5 Forecasting competition data. Select stores using metadata before looking at model performance, and store the cleaned daily sales history in Parquet.
2. **Compare simple baselines first.** Carry forward the last observed sales, repeat the weekly pattern, and average recent sales. Then compare a LightGBM model on the same products, stores, forecast dates, and horizons.
3. **Backtest in time order.** At several historical cutoff dates, train with information available at the cutoff and score the following days. Reserve the final 28 days of labeled history for a one-time evaluation after model selection.
4. **Measure errors by segment.** Use weighted absolute percentage error (WAPE) as the main metric and report absolute error, larger misses, and systematic over- or under-forecasting. Break results down by forecast horizon, store, and product group. [Evaluation design](docs/PROJECT_SPEC.md#31-evaluation-strategy-and-metrics)

### Solution

The planned system turns historical sales into daily forecasts through a single pipeline. A FastAPI service will return forecasts by product, store, and horizon. A Next.js dashboard will show historical sales, the forecast, and how it compares with simple baselines. [Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md)

```mermaid
flowchart LR
    A["M5 sales and calendar data"] --> B["Validated daily sales in Parquet"]
    B --> C["Backtests and model selection"]
    C --> D["Daily forecasts through FastAPI"]
    D --> E["Planner dashboard"]
```

### Impact

- **Verified today.** Independent QA rebuilt the pinned Python environment from the lock file. Both smoke tests, lint, formatting, and type checks passed, giving contributors a reproducible starting point.
- **What the project will measure.** Forecast error against simple baselines, which products and stores benefit, and where forecasts tend to run high or low. Forecast accuracy and inventory outcomes have yet to be measured. [Independent review](docs/reviews/QA_ENV_001_REVIEW.md)

## Repository guide

| Area | Start here |
|---|---|
| Python package and checks | [Project configuration](pyproject.toml) · [Dependency lock](uv.lock) · [Package](src/demand_forecasting/) · [Smoke tests](tests/test_smoke.py) |
| Design and decisions | [Project specification](docs/PROJECT_SPEC.md) · [Decision records](docs/decisions/) · [Dataset research](docs/data/DATASET_RESEARCH.md) |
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

The setup does not require the dataset. [Measured setup results](docs/tasks/ENV-001.md#actual-results)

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

## Data and licensing

M5 Forecasting is distributed through Kaggle under its competition rules. The project keeps raw and processed data out of Git. See the [dataset research](docs/data/DATASET_RESEARCH.md) for sources and access notes.

Project code and documentation are available under the [MIT License](LICENSE). The M5 dataset is governed by its own competition rules.
