"""Turn forecast rows into consistent metric tables for reports and JSON."""

from __future__ import annotations

from typing import Any, cast

import numpy as np
import pandas as pd

from demand_forecasting.evaluation.metrics import compute_metrics


def attach_report_dimensions(
    predictions: pd.DataFrame,
    series_meta: pd.DataFrame,
    calendar: pd.DataFrame,
) -> pd.DataFrame:
    """Join display dimensions (department, category, tiers, target weekday)."""
    frame = predictions.copy()
    columns = [
        "series_id",
        "item_id",
        "dept_id",
        "cat_id",
        "volume_tier",
        "intermittency_segment",
    ]
    dims = series_meta[columns].copy()
    frame = frame.merge(dims, on="series_id", how="left", validate="many_to_one")
    weekday = calendar.set_index("day_index")["weekday"].astype(str)
    frame["target_weekday"] = frame["target_day"].map(weekday)
    return frame


def _metric_records(
    group: pd.DataFrame, *, breakdown: str, group_columns: list[str], model: str, horizon: int
) -> dict[str, Any]:
    values = compute_metrics(
        group["actual"].to_numpy(dtype=np.float64),
        group["forecast"].to_numpy(dtype=np.float64),
        group["rmsse_scale"].to_numpy(dtype=np.float64) if "rmsse_scale" in group.columns else None,
    )
    record: dict[str, Any] = {
        "breakdown": breakdown,
        "model": model,
        "horizon": horizon,
        **values,
    }
    for column in group_columns:
        record[column] = group[column].iloc[0]
    return record


def metric_table(
    predictions: pd.DataFrame,
    *,
    group_columns: list[str] | None = None,
    horizons: tuple[int, ...] = (7, 14, 28),
    breakdown: str | None = None,
) -> pd.DataFrame:
    """Compute metrics for every model, group, and cumulative forecast horizon."""
    columns = [] if group_columns is None else group_columns
    label = (
        breakdown if breakdown is not None else ("overall" if not columns else "_".join(columns))
    )
    records: list[dict[str, Any]] = []
    models = [str(model) for model in predictions["model"].drop_duplicates().tolist()]
    if columns:
        for model in models:
            model_frame = predictions.loc[predictions["model"].astype(str) == model]
            for key, group in model_frame.groupby(columns, sort=True, dropna=False):
                key_tuple = key if isinstance(key, tuple) else (key,)
                for horizon in horizons:
                    selected = group.loc[group["horizon"] <= horizon]
                    record = _metric_records(
                        selected,
                        breakdown=label,
                        group_columns=columns,
                        model=model,
                        horizon=horizon,
                    )
                    for column, value in zip(columns, key_tuple, strict=True):
                        record[column] = value
                    records.append(record)
    else:
        for model in models:
            model_frame = predictions.loc[predictions["model"].astype(str) == model]
            for horizon in horizons:
                selected = model_frame.loc[model_frame["horizon"] <= horizon]
                records.append(
                    _metric_records(
                        selected,
                        breakdown=label,
                        group_columns=[],
                        model=model,
                        horizon=horizon,
                    )
                )
    return pd.DataFrame(records)


def build_all_breakdowns(
    predictions: pd.DataFrame,
    *,
    horizons: tuple[int, ...] = (7, 14, 28),
) -> pd.DataFrame:
    """Build overall, per-origin, and segment metric tables in one frame."""
    tables = [
        metric_table(predictions, horizons=horizons, breakdown="overall"),
        metric_table(
            predictions, group_columns=["origin_day"], horizons=horizons, breakdown="origin"
        ),
        metric_table(
            predictions, group_columns=["dept_id"], horizons=horizons, breakdown="department"
        ),
        metric_table(
            predictions, group_columns=["cat_id"], horizons=horizons, breakdown="category"
        ),
        metric_table(
            predictions, group_columns=["volume_tier"], horizons=horizons, breakdown="volume_tier"
        ),
        metric_table(
            predictions,
            group_columns=["intermittency_segment"],
            horizons=horizons,
            breakdown="intermittency",
        ),
        metric_table(
            predictions,
            group_columns=["target_weekday"],
            horizons=horizons,
            breakdown="target_weekday",
        ),
    ]
    return pd.concat(tables, ignore_index=True, sort=False)


def records_for_json(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Convert a metrics frame to JSON-safe Python values, preserving nulls."""
    records: list[dict[str, Any]] = []
    for row in frame.to_dict(orient="records"):
        clean: dict[str, Any] = {}
        for key, value in row.items():
            if value is None or (isinstance(value, float) and np.isnan(value)):
                clean[str(key)] = None
            elif isinstance(value, (np.integer,)):
                clean[str(key)] = int(value)
            elif isinstance(value, (np.floating,)):
                clean[str(key)] = float(value)
            elif isinstance(value, (np.bool_,)):
                clean[str(key)] = bool(value)
            else:
                clean[str(key)] = value
        records.append(clean)
    return records


def overall_horizon_wapes(metrics: pd.DataFrame) -> list[dict[str, Any]]:
    """Extract contract rows: overall validation WAPE for each model and horizon."""
    overall = metrics.loc[metrics["breakdown"] == "overall"]
    rows: list[dict[str, Any]] = []
    for record in overall[["model", "horizon", "wape"]].to_dict(orient="records"):
        model = str(cast(Any, record)["model"])
        horizon_value = cast(Any, record)["horizon"]
        value = cast(Any, record)["wape"]
        if pd.isna(horizon_value):
            continue
        horizon = int(horizon_value)
        if horizon in (7, 14, 28):
            rows.append(
                {
                    "model": model,
                    "horizon": horizon,
                    "wape": None if pd.isna(value) else float(value),
                }
            )
    return sorted(rows, key=lambda item: (item["model"], item["horizon"]))
