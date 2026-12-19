"""Validation-only LightGBM experiments on the frozen ML subset."""

from __future__ import annotations

import resource
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from demand_forecasting.config import load_config, project_root
from demand_forecasting.data.access import (
    load_calendar_processed,
    load_ml_series_processed,
    processed_paths,
)
from demand_forecasting.evaluation.backtest import naive_one_step_scale
from demand_forecasting.evaluation.reporting import (
    attach_report_dimensions,
    build_all_breakdowns,
    records_for_json,
)
from demand_forecasting.evaluation.splits import training_origins, validation_origins
from demand_forecasting.features.build import load_feature_context, resolve_feature_columns
from demand_forecasting.io import write_json
from demand_forecasting.models.gbdt import predict_lgbm, train_lgbm


def peak_memory_bytes() -> int:
    raw = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return raw if sys.platform == "darwin" else raw * 1024


def run_validation_experiment(
    root: Path | None = None,
    *,
    candidate_names: list[str] | None = None,
    report_stem: str = "ml_validation",
) -> dict[str, Any]:
    """Train and score configured LightGBM candidates on validation origins only."""
    started = time.perf_counter()
    base = root if root is not None else project_root()
    data_config = load_config("data", base)
    backtest_config = load_config("backtest", base)
    ml_config = load_config("ml", base)
    paths = processed_paths(base)
    origins = validation_origins(backtest_config)
    horizon = int(backtest_config["horizon"])
    observation_end = int(backtest_config["holdout"]["origin_day"])
    candidates_config = ml_config["candidates"]
    names = list(candidates_config.keys()) if candidate_names is None else candidate_names
    for name in names:
        if name not in candidates_config:
            raise ValueError(f"unknown ML candidate: {name}")

    # Strictly exclude d_1914-d_1941 labels from the validation context.
    context = load_feature_context(base, ml_subset=True, max_sales_day=observation_end)
    ml_series = load_ml_series_processed(base)
    calendar = load_calendar_processed(base)
    start_day = int(ml_config["train_origin_start_day"])
    step_days = int(ml_config["train_origin_step_days"])
    seed = int(ml_config["seed"])
    clip = bool(ml_config["clip_predictions_at_zero"])
    scale_by_origin = {
        origin: naive_one_step_scale(context.sales_values[:, :origin]) for origin in origins
    }

    prediction_frames: list[pd.DataFrame] = []
    candidate_summaries: dict[str, Any] = {}
    for candidate_name in names:
        candidate_config = candidates_config[candidate_name]
        tokens = [str(token) for token in candidate_config["features"]]
        overrides = dict(candidate_config.get("param_overrides", {}))
        params = {**ml_config["params"], **overrides}
        feature_columns, categorical_columns = resolve_feature_columns(tokens)
        candidate_started = time.perf_counter()
        timings: list[dict[str, Any]] = []
        for origin in origins:
            fit_origins = training_origins(
                start_day=start_day,
                step_days=step_days,
                fit_origin_day=origin,
                horizon=horizon,
                minimum_history_days=57,
            )
            train_frame = context.build_frame(
                fit_origins, tokens, horizon=horizon, include_target=True
            )
            booster, fit_seconds = train_lgbm(
                train_frame, feature_columns, categorical_columns, params
            )
            del train_frame
            validation_frame = context.build_frame(
                [origin], tokens, horizon=horizon, include_target=True
            )
            inference_started = time.perf_counter()
            forecast = predict_lgbm(
                booster, validation_frame, feature_columns, clip_nonnegative=clip
            )
            inference_seconds = time.perf_counter() - inference_started
            actual = validation_frame["y"].to_numpy(dtype=np.float64)
            if not np.isfinite(actual).all():
                raise RuntimeError("validation targets contain missing values")
            scale = scale_by_origin[origin]
            frame = pd.DataFrame(
                {
                    "model": candidate_name,
                    "origin_day": validation_frame["origin_day"].to_numpy(dtype=np.int32),
                    "series_id": validation_frame["series_id"].to_numpy(dtype=np.int32),
                    "target_day": validation_frame["target_day"].to_numpy(dtype=np.int32),
                    "horizon": validation_frame["horizon"].to_numpy(dtype=np.int16),
                    "actual": actual,
                    "forecast": forecast,
                    "rmsse_scale": np.repeat(scale, horizon).astype(np.float64),
                }
            )
            prediction_frames.append(frame)
            timings.append(
                {
                    "origin_day": origin,
                    "training_origin_count": len(fit_origins),
                    "first_training_origin_day": fit_origins[0],
                    "last_training_origin_day": fit_origins[-1],
                    "last_training_target_day": fit_origins[-1] + horizon,
                    "training_rows": len(fit_origins) * len(ml_series) * horizon,
                    "validation_rows": len(frame),
                    "fit_seconds": round(fit_seconds, 4),
                    "inference_seconds": round(inference_seconds, 5),
                }
            )
            del booster, validation_frame
        candidate_elapsed = time.perf_counter() - candidate_started
        candidate_summaries[candidate_name] = {
            "features_tokens": tokens,
            "feature_columns": feature_columns,
            "categorical_columns": categorical_columns,
            "params": params,
            "seed": seed,
            "fit_runs": len(timings),
            "timings": timings,
            "total_fit_seconds": round(sum(row["fit_seconds"] for row in timings), 4),
            "mean_fit_seconds": round(sum(row["fit_seconds"] for row in timings) / len(timings), 4),
            "mean_inference_seconds": round(
                sum(row["inference_seconds"] for row in timings) / len(timings), 5
            ),
            "candidate_elapsed_seconds": round(candidate_elapsed, 4),
        }

    predictions = pd.concat(prediction_frames, ignore_index=True)
    predictions["model"] = predictions["model"].astype("category")
    predictions = attach_report_dimensions(predictions, ml_series, calendar)
    metrics = build_all_breakdowns(predictions)
    csv_path = paths["metrics"] / f"{report_stem}_metrics.csv"
    json_path = paths["metrics"] / f"{report_stem}_metrics.json"
    predictions_path = paths["metrics"] / f"{report_stem}_predictions.parquet"
    metrics.to_csv(csv_path, index=False)
    write_json(json_path, records_for_json(metrics))
    predictions.to_parquet(predictions_path, index=False)

    overall = records_for_json(metrics.loc[metrics["breakdown"] == "overall"])
    per_origin = records_for_json(metrics.loc[metrics["breakdown"] == "origin"])
    per_origin_h28 = [row for row in per_origin if int(row["horizon"]) == 28]
    summary = {
        "scope": {
            "store_id": str(data_config["store_id"]),
            "series": int(len(ml_series)),
            "origins": origins,
            "horizon": horizon,
            "observation_end_day": observation_end,
            "holdout_labels_excluded_from_context": True,
            "row_count_per_candidate": int(len(origins) * len(ml_series) * horizon),
            "identical_rows_across_candidates": True,
            "subset_selection_cutoff_day": int(data_config["first_validation_origin_day"]),
        },
        "candidates": candidate_summaries,
        "overall": overall,
        "per_origin_horizon_28": per_origin_h28,
        "timings_seconds": {"total": round(time.perf_counter() - started, 4)},
        "peak_memory_bytes": peak_memory_bytes(),
        "peak_memory_mib": round(peak_memory_bytes() / (1024 * 1024), 2),
        "outputs": {
            "metrics_csv": str(csv_path.relative_to(base)),
            "metrics_json": str(json_path.relative_to(base)),
            "predictions_parquet": str(predictions_path.relative_to(base)),
        },
        "all_metrics_rows": len(metrics),
    }
    write_json(paths["metrics"] / f"{report_stem}_summary.json", summary)
    return summary


if __name__ == "__main__":
    report = run_validation_experiment()
    print("timings", report["timings_seconds"])
    for row in report["overall"]:
        print(
            str(row["model"]),
            int(row["horizon"]),
            f"wape={row['wape']:.4f}",
            f"mae={row['mae']:.4f}",
            f"bias={row['bias']:.4f}",
        )
