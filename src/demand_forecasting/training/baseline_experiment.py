"""Validation-only baseline experiments on the whole store and the frozen ML subset."""

from __future__ import annotations

import resource
import sys
import time
from pathlib import Path
from typing import Any

from demand_forecasting.config import load_config, project_root
from demand_forecasting.data.access import (
    load_calendar_processed,
    load_ml_series_processed,
    load_sales_matrix,
    load_series_processed,
    processed_paths,
)
from demand_forecasting.evaluation.backtest import (
    backtest_baselines,
    volume_segments_for_all_series,
)
from demand_forecasting.evaluation.reporting import (
    attach_report_dimensions,
    build_all_breakdowns,
    records_for_json,
)
from demand_forecasting.evaluation.splits import validation_origins
from demand_forecasting.io import write_json


def peak_memory_bytes() -> int:
    raw = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return raw if sys.platform == "darwin" else raw * 1024


def run_baselines(root: Path | None = None) -> dict[str, Any]:
    """Score all three baselines on identical validation origins and series scopes."""
    started = time.perf_counter()
    base = root if root is not None else project_root()
    data_config = load_config("data", base)
    backtest_config = load_config("backtest", base)
    paths = processed_paths(base)
    origins = validation_origins(backtest_config)
    horizon = int(backtest_config["horizon"])
    cutoff_day = int(backtest_config["first_validation_origin_day"])
    observation_end = int(backtest_config["holdout"]["origin_day"])  # holdout is excluded
    configs = backtest_config["baselines"]

    sales = load_sales_matrix(base, max_day=observation_end)
    series = load_series_processed(base)
    calendar = load_calendar_processed(base)
    segments_all = volume_segments_for_all_series(sales.loc[:, :cutoff_day], series, cutoff_day)

    full_started = time.perf_counter()
    full_predictions = backtest_baselines(sales, origins, horizon, configs)
    full_predictions = attach_report_dimensions(full_predictions, segments_all, calendar)
    full_metrics = build_all_breakdowns(full_predictions)
    full_elapsed = time.perf_counter() - full_started

    subset_started = time.perf_counter()
    ml_series = load_ml_series_processed(base)
    subset_sales = sales.loc[ml_series["series_id"].tolist()].copy()
    subset_predictions = backtest_baselines(subset_sales, origins, horizon, configs)
    subset_predictions = attach_report_dimensions(subset_predictions, ml_series, calendar)
    subset_metrics = build_all_breakdowns(subset_predictions)
    subset_elapsed = time.perf_counter() - subset_started

    full_csv = paths["metrics"] / "baselines_all_store_metrics.csv"
    full_json = paths["metrics"] / "baselines_all_store_metrics.json"
    subset_csv = paths["metrics"] / "baselines_ml_subset_metrics.csv"
    subset_json = paths["metrics"] / "baselines_ml_subset_metrics.json"
    full_metrics.to_csv(full_csv, index=False)
    subset_metrics.to_csv(subset_csv, index=False)
    write_json(full_json, records_for_json(full_metrics))
    write_json(subset_json, records_for_json(subset_metrics))
    full_predictions.to_parquet(
        paths["metrics"] / "baselines_all_store_predictions.parquet", index=False
    )
    subset_predictions.to_parquet(
        paths["metrics"] / "baselines_ml_subset_predictions.parquet", index=False
    )

    summary = {
        "scope": {
            "all_store_series": int(len(sales)),
            "all_store": str(data_config["store_id"]),
            "ml_subset_series": int(len(ml_series)),
            "ml_subset_rule": data_config["ml_subset"],
        },
        "origins": origins,
        "horizon": horizon,
        "observation_end_day": observation_end,
        "holdout_not_loaded_or_scored": True,
        "baseline_configs": configs,
        "rows": {
            "all_store_predictions": int(len(full_predictions)),
            "ml_subset_predictions": int(len(subset_predictions)),
        },
        "timings_seconds": {
            "all_store": round(full_elapsed, 4),
            "ml_subset": round(subset_elapsed, 4),
            "total": round(time.perf_counter() - started, 4),
        },
        "peak_memory_bytes": peak_memory_bytes(),
        "peak_memory_mib": round(peak_memory_bytes() / (1024 * 1024), 2),
        "outputs": {
            "all_store_metrics_csv": str(full_csv.relative_to(base)),
            "all_store_metrics_json": str(full_json.relative_to(base)),
            "ml_subset_metrics_csv": str(subset_csv.relative_to(base)),
            "ml_subset_metrics_json": str(subset_json.relative_to(base)),
        },
        "all_store_overall": records_for_json(
            full_metrics.loc[(full_metrics["breakdown"] == "overall")]
        ),
        "ml_subset_overall": records_for_json(
            subset_metrics.loc[(subset_metrics["breakdown"] == "overall")]
        ),
    }
    write_json(paths["metrics"] / "baselines_summary.json", summary)
    return summary


if __name__ == "__main__":
    report = run_baselines()
    print(report["timings_seconds"])
    for scope in ("all_store_overall", "ml_subset_overall"):
        print(scope)
        for row in report[scope]:
            print(row["model"], row["horizon"], round(row["wape"], 4), round(row["mae"], 4))
