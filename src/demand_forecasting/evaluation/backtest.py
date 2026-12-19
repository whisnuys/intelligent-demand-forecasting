"""Vectorised rolling-origin baseline backtests on identical series and origins."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from demand_forecasting.models.baselines import forecast_with_baseline


def naive_one_step_scale(history: np.ndarray) -> np.ndarray:
    """Mean squared in-sample naive one-step error per series at the origin."""
    matrix = np.asarray(history, dtype=np.float64)
    if matrix.ndim != 2 or matrix.shape[1] < 2:
        return np.zeros(matrix.shape[0], dtype=np.float64)
    differences = np.diff(matrix, axis=1)
    return np.mean(differences * differences, axis=1)


def backtest_baselines(
    sales_by_series: pd.DataFrame,
    origins: list[int],
    horizon: int,
    baseline_configs: dict[str, dict[str, Any]],
) -> pd.DataFrame:
    """Run named baselines for every origin and return long forecast rows.

    ``sales_by_series`` has series IDs in the index (row order defines output alignment)
    and day numbers 1..max_day as integer columns.
    """
    if sales_by_series.empty:
        raise ValueError("sales matrix is empty")
    if [int(column) for column in sales_by_series.columns.tolist()] != list(
        range(1, sales_by_series.shape[1] + 1)
    ):
        raise ValueError("sales columns must be consecutive day numbers starting at 1")
    values = sales_by_series.to_numpy(dtype=np.float64)
    series_ids = sales_by_series.index.to_numpy(dtype=np.int64)
    n_series = len(series_ids)
    horizon_values = np.tile(np.arange(1, horizon + 1, dtype=np.int32), n_series)
    frames: list[pd.DataFrame] = []
    for origin in origins:
        if origin + horizon > sales_by_series.shape[1]:
            raise ValueError(f"origin {origin} plus horizon exceeds available days")
        history = values[:, :origin]
        actual = values[:, origin : origin + horizon]
        scale = naive_one_step_scale(history)
        base_columns = {
            "origin_day": np.full(n_series * horizon, origin, dtype=np.int32),
            "series_id": np.repeat(series_ids, horizon).astype(np.int32),
            "horizon": horizon_values,
            "target_day": (origin + horizon_values).astype(np.int32),
            "actual": actual.reshape(-1).astype(np.float64),
            "rmsse_scale": np.repeat(scale, horizon).astype(np.float64),
        }
        for model_name, parameters in baseline_configs.items():
            forecast = forecast_with_baseline(model_name, history, horizon, parameters)
            frame = pd.DataFrame(base_columns)
            frame.insert(0, "model", model_name)
            frame["forecast"] = forecast.reshape(-1).astype(np.float64)
            frames.append(frame)
    combined = pd.concat(frames, ignore_index=True)
    combined["model"] = combined["model"].astype("category")
    return combined


def volume_segments_for_all_series(
    sales_by_series: pd.DataFrame,
    series_meta: pd.DataFrame,
    cutoff_day: int,
) -> pd.DataFrame:
    """Attach pre-validation volume tiers and zero-share segments to series metadata."""
    values = sales_by_series.loc[:, :cutoff_day].to_numpy(dtype=np.float64)
    totals = values.sum(axis=1)
    zeros = np.count_nonzero(values == 0, axis=1)
    segment = series_meta[["series_id", "item_id", "dept_id", "cat_id", "store_id"]].copy()
    lookup = pd.DataFrame(
        {
            "series_id": sales_by_series.index.to_numpy(dtype=np.int64),
            "total_units_pre": totals.astype(np.int64),
            "zero_share_pre": zeros / float(cutoff_day),
        }
    )
    segment = segment.merge(lookup, on="series_id", how="left", validate="one_to_one")
    ordered = segment.sort_values(
        ["total_units_pre", "item_id"], ascending=[False, True], kind="mergesort"
    ).reset_index(drop=True)
    ordered["volume_rank_pre"] = np.arange(1, len(ordered) + 1, dtype=np.int32)
    count = len(ordered)
    ordered["volume_tier"] = np.where(
        ordered["volume_rank_pre"] <= count / 3.0,
        "high",
        np.where(ordered["volume_rank_pre"] <= 2.0 * count / 3.0, "medium", "low"),
    )
    ordered["intermittency_segment"] = np.where(
        ordered["zero_share_pre"] >= 0.5,
        "intermittent_ge_50pct_zero",
        "regular_lt_50pct_zero",
    )
    return ordered.sort_values("series_id", kind="mergesort").reset_index(drop=True)
