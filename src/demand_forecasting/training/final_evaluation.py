"""Single-run final holdout evaluation after the model and configuration are frozen."""

from __future__ import annotations

import os
import resource
import sys
import time
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

from demand_forecasting.config import load_config, project_root
from demand_forecasting.data.access import (
    load_calendar_processed,
    load_ml_series_processed,
    load_sales_matrix,
    processed_paths,
)
from demand_forecasting.evaluation.backtest import (
    backtest_baselines,
    naive_one_step_scale,
)
from demand_forecasting.evaluation.reporting import (
    attach_report_dimensions,
    build_all_breakdowns,
    records_for_json,
)
from demand_forecasting.evaluation.splits import (
    SplitError,
    assert_targets_before_holdout,
    target_days,
    training_origins,
)
from demand_forecasting.features.build import (
    FeatureContext,
    load_feature_context,
    resolve_feature_columns,
)
from demand_forecasting.io import write_json
from demand_forecasting.models.gbdt import predict_lgbm, train_lgbm
from demand_forecasting.training.freeze import verify_freeze


def peak_memory_bytes() -> int:
    raw = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return raw if sys.platform == "darwin" else raw * 1024


def _calendar_date_iso(calendar: pd.DataFrame, day: int) -> str:
    value = cast(Any, calendar.loc[day, "date"])
    return str(cast(pd.Timestamp, value).date().isoformat())


def fit_selected_model(
    context: FeatureContext,
    tokens: list[str],
    params: dict[str, Any],
    *,
    fit_origin_day: int,
    forecast_origin_day: int,
    horizon: int = 28,
    train_start_day: int = 91,
    train_step_days: int = 14,
    clip_nonnegative: bool = True,
    forecast_include_target: bool = False,
) -> tuple[Any, np.ndarray, pd.DataFrame, list[int], float, float]:
    """Fit at a cutoff and predict one origin, returning booster, forecast, and frame."""
    fit_origins = training_origins(
        start_day=train_start_day,
        step_days=train_step_days,
        fit_origin_day=fit_origin_day,
        horizon=horizon,
        minimum_history_days=57,
    )
    feature_columns, categorical_columns = resolve_feature_columns(tokens)
    training_frame = context.build_frame(fit_origins, tokens, horizon=horizon, include_target=True)
    booster, fit_seconds = train_lgbm(training_frame, feature_columns, categorical_columns, params)
    del training_frame
    forecast_frame = context.build_frame(
        [forecast_origin_day], tokens, horizon=horizon, include_target=forecast_include_target
    )
    inference_started = time.perf_counter()
    forecast = predict_lgbm(
        booster, forecast_frame, feature_columns, clip_nonnegative=clip_nonnegative
    )
    inference_seconds = time.perf_counter() - inference_started
    return booster, forecast, forecast_frame, fit_origins, fit_seconds, inference_seconds


def run_final_evaluation(root: Path | None = None, *, allow_rerun: bool = False) -> dict[str, Any]:
    """Score the frozen selected model once on d_1914-d_1941 and baselines identically."""
    started = time.perf_counter()
    base = root if root is not None else project_root()
    paths = processed_paths(base)
    summary_path = paths["metrics"] / "holdout_summary.json"
    if summary_path.exists() and not allow_rerun:
        if os.environ.get("DEMAND_FORECASTING_ALLOW_HOLDOUT_RERUN") != "1":
            raise RuntimeError(
                "holdout already scored; refusing an implicit second run without explicit "
                "DEMAND_FORECASTING_ALLOW_HOLDOUT_RERUN=1"
            )
    frozen = verify_freeze(base)
    if frozen["model_kind"] != "lightgbm_candidate":
        raise RuntimeError("selected fallback baseline final scoring is not configured in this MVP")
    backtest_config = load_config("backtest", base)
    horizon = int(frozen["fit"]["horizon"])
    origin = int(frozen["holdout"]["origin_day"])
    holdout_start = int(frozen["holdout"]["start_day"])
    holdout_end = int(frozen["holdout"]["end_day"])
    tokens = [str(token) for token in frozen["feature_tokens"]]
    params = dict(frozen["merged_params"])
    model_name = str(frozen["model_name"])
    model_version = str(frozen["model_version"])
    clip = bool(load_config("ml", base)["clip_predictions_at_zero"])

    # Validation context excludes holdout labels from feature construction and fitting.
    context = load_feature_context(base, ml_subset=True, max_sales_day=origin)
    _booster, forecast, forecast_frame, fit_origins, fit_seconds, inference_seconds = (
        fit_selected_model(
            context,
            tokens,
            params,
            fit_origin_day=origin,
            forecast_origin_day=origin,
            horizon=horizon,
            train_start_day=int(frozen["fit"]["train_origin_start_day"]),
            train_step_days=int(frozen["fit"]["train_origin_step_days"]),
            clip_nonnegative=clip,
            forecast_include_target=False,
        )
    )
    if fit_origins[-1] + horizon > origin:
        raise SplitError("final holdout training target exceeds the holdout origin")
    assert_targets_before_holdout(fit_origins[-1] + horizon, holdout_start)
    target_values = forecast_frame["target_day"].to_numpy(dtype=np.int64)
    expected_targets = np.asarray(target_days(origin, horizon), dtype=np.int64)
    actual_target_days = np.tile(expected_targets, len(context.series))
    if not np.array_equal(target_values, actual_target_days):
        raise RuntimeError("holdout forecast rows do not align to target dates")

    ml_series = load_ml_series_processed(base)
    if ml_series["series_id"].tolist() != context.series["series_id"].tolist():
        raise RuntimeError("ML catalogue ordering disagrees with feature context")
    # Only after all predictions are produced do we load the reserved holdout actuals.
    all_sales = load_sales_matrix(
        base, series_ids=ml_series["series_id"].astype(int).tolist(), max_day=holdout_end
    )
    holdout_actual = (
        all_sales.loc[:, holdout_start:holdout_end].to_numpy(dtype=np.float64).reshape(-1)
    )
    if len(holdout_actual) != len(forecast):
        raise RuntimeError("holdout actual row count disagrees with forecast row count")
    holdout_scale = naive_one_step_scale(context.sales_values[:, :origin])
    model_predictions = pd.DataFrame(
        {
            "model": model_name,
            "origin_day": np.full(len(forecast), origin, dtype=np.int32),
            "series_id": forecast_frame["series_id"].to_numpy(dtype=np.int32),
            "target_day": target_values.astype(np.int32),
            "horizon": forecast_frame["horizon"].to_numpy(dtype=np.int16),
            "actual": holdout_actual,
            "forecast": forecast,
            "rmsse_scale": np.repeat(holdout_scale, horizon).astype(np.float64),
        }
    )
    calendar = load_calendar_processed(base)
    model_predictions = attach_report_dimensions(model_predictions, ml_series, calendar)
    model_metrics = build_all_breakdowns(model_predictions)
    model_metrics.insert(0, "evaluation_split", "holdout")
    model_metrics_path = paths["metrics"] / "holdout_selected_model_metrics.csv"
    model_metrics.to_csv(model_metrics_path, index=False)
    write_json(
        paths["metrics"] / "holdout_selected_model_metrics.json", records_for_json(model_metrics)
    )
    model_predictions.to_parquet(
        paths["metrics"] / "holdout_selected_model_predictions.parquet", index=False
    )

    # Baselines on the exact same rows and holdout window.
    subset_sales = all_sales.loc[ml_series["series_id"].tolist()].copy()
    baseline_predictions = backtest_baselines(
        subset_sales, [origin], horizon, backtest_config["baselines"]
    )
    baseline_predictions = attach_report_dimensions(baseline_predictions, ml_series, calendar)
    baseline_metrics = build_all_breakdowns(baseline_predictions)
    baseline_metrics.insert(0, "evaluation_split", "holdout")
    combined_metrics = pd.concat([baseline_metrics, model_metrics], ignore_index=True, sort=False)
    baseline_metrics_path = paths["metrics"] / "holdout_baselines_metrics.csv"
    combined_metrics_path = paths["metrics"] / "holdout_all_models_metrics.csv"
    baseline_metrics.to_csv(baseline_metrics_path, index=False)
    combined_metrics.to_csv(combined_metrics_path, index=False)
    write_json(
        paths["metrics"] / "holdout_all_models_metrics.json", records_for_json(combined_metrics)
    )

    overall_h28 = records_for_json(
        combined_metrics.loc[
            (combined_metrics["breakdown"] == "overall") & (combined_metrics["horizon"] == horizon)
        ]
    )
    overall_all_horizons = records_for_json(
        combined_metrics.loc[combined_metrics["breakdown"] == "overall"]
    )
    summary = {
        "status": "scored_once" if not summary_path.exists() else "rerun_requested",
        "holdout_scored": True,
        "evaluation_split": "holdout",
        "freeze_fingerprint": frozen["freeze_fingerprint"],
        "freeze_verified_before_scoring": True,
        "model": {
            "name": model_name,
            "version": model_version,
            "kind": frozen["model_kind"],
            "features": tokens,
            "param_overrides": frozen["param_overrides"],
            "params": params,
        },
        "fit": {
            "fit_origin_day": origin,
            "training_origin_count": len(fit_origins),
            "first_training_origin_day": fit_origins[0],
            "last_training_origin_day": fit_origins[-1],
            "last_training_target_day": fit_origins[-1] + horizon,
            "training_rows": len(fit_origins) * len(ml_series) * horizon,
            "holdout_labels_used_for_training": False,
        },
        "holdout": {
            "origin_day": origin,
            "start_day": holdout_start,
            "end_day": holdout_end,
            "start_date": _calendar_date_iso(calendar, holdout_start),
            "end_date": _calendar_date_iso(calendar, holdout_end),
            "rows_scored": int(len(model_predictions)),
            "series": int(len(ml_series)),
            "horizon": horizon,
            "matched_forecast_rows_between_models": True,
        },
        "timings_seconds": {
            "fit_seconds": round(fit_seconds, 4),
            "inference_seconds": round(inference_seconds, 5),
            "total": round(time.perf_counter() - started, 4),
        },
        "peak_memory_bytes": peak_memory_bytes(),
        "peak_memory_mib": round(peak_memory_bytes() / (1024 * 1024), 2),
        "overall_horizon_28": overall_h28,
        "overall_all_horizons": overall_all_horizons,
        "outputs": {
            "selected_model_metrics_csv": str(model_metrics_path.relative_to(base)),
            "baseline_metrics_csv": str(baseline_metrics_path.relative_to(base)),
            "combined_metrics_csv": str(combined_metrics_path.relative_to(base)),
        },
    }
    write_json(summary_path, summary)
    return summary


if __name__ == "__main__":
    result = run_final_evaluation()
    print("model", result["model"]["name"], result["model"]["version"])
    print("holdout", result["holdout"])
    for row in result["overall_horizon_28"]:
        print(
            row["model"],
            f"wape={row['wape']:.4f}",
            f"mae={row['mae']:.4f}",
            f"bias={row['bias']:.4f}",
        )
