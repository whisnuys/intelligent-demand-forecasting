"""Readers for the validated processed Parquet tables."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from demand_forecasting.config import load_config, project_root


def processed_paths(root: Path | None = None, store_id: str | None = None) -> dict[str, Path]:
    """Return canonical paths to processed M5 tables and metrics output."""
    base = root if root is not None else project_root()
    config = load_config("data", base)
    store = store_id if store_id is not None else str(config["store_id"])
    processed = base / str(config["processed_dir"])
    return {
        "root": base,
        "processed": processed,
        "metrics": base / str(config["metrics_dir"]),
        "calendar": processed / "calendar.parquet",
        "series": processed / "series.parquet",
        "ml_series": processed / "ml_series.parquet",
        "sales": processed / f"sales_{store}.parquet",
        "prices": processed / f"prices_{store}.parquet",
    }


def load_calendar_processed(root: Path | None = None) -> pd.DataFrame:
    """Load the normalised calendar indexed by day_index (1-based)."""
    paths = processed_paths(root)
    calendar = pd.read_parquet(paths["calendar"])
    return calendar.set_index("day_index", drop=False).sort_index()


def load_series_processed(root: Path | None = None) -> pd.DataFrame:
    """Load the selected-store series dimension table."""
    paths = processed_paths(root)
    return pd.read_parquet(paths["series"]).sort_values("series_id").reset_index(drop=True)


def load_ml_series_processed(root: Path | None = None) -> pd.DataFrame:
    """Load the frozen 140-series ML subset."""
    paths = processed_paths(root)
    return pd.read_parquet(paths["ml_series"]).sort_values("series_id").reset_index(drop=True)


def load_sales_matrix(
    root: Path | None = None,
    *,
    series_ids: list[int] | None = None,
    max_day: int | None = None,
) -> pd.DataFrame:
    """Pivot the processed long sales table to series x day (columns are day numbers)."""
    paths = processed_paths(root)
    sales = pd.read_parquet(paths["sales"])
    if series_ids is not None:
        sales = sales.loc[sales["series_id"].isin(series_ids)]
    if max_day is not None:
        sales = sales.loc[sales["day_index"] <= max_day]
    matrix = sales.pivot(index="series_id", columns="day_index", values="sales")
    matrix = matrix.sort_index(axis=0).sort_index(axis=1)
    if series_ids is not None and len(matrix) != len(series_ids):
        raise RuntimeError("some requested series are absent from processed sales")
    if max_day is not None and matrix.shape[1] != max_day:
        raise RuntimeError("processed sales do not cover every requested day")
    matrix.columns.name = None
    return matrix.astype(np.float32)


def load_price_matrix_weekly(root: Path | None = None) -> tuple[pd.DataFrame, list[int]]:
    """Return a series x week matrix of observed prices and sorted week identifiers."""
    paths = processed_paths(root)
    prices = pd.read_parquet(paths["prices"])
    known_weeks = sorted(int(week) for week in prices["wm_yr_wk"].unique())
    continuous_weeks = list(range(known_weeks[0], known_weeks[-1] + 1))
    matrix = prices.pivot(index="series_id", columns="wm_yr_wk", values="sell_price")
    matrix = matrix.sort_index(axis=0).reindex(columns=continuous_weeks)
    matrix.columns.name = None
    return matrix.astype(np.float32), continuous_weeks


def load_prices_processed(root: Path | None = None) -> pd.DataFrame:
    """Load the processed single-store price table."""
    paths = processed_paths(root)
    return pd.read_parquet(paths["prices"])


def data_config(root: Path | None = None) -> dict[str, Any]:
    """Load the data configuration from the canonical root."""
    return load_config("data", root if root is not None else project_root())
