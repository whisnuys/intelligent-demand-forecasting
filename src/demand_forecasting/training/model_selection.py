"""Apply the pre-declared model-selection criteria using validation metrics only."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from demand_forecasting.config import load_config, project_root
from demand_forecasting.data.access import processed_paths
from demand_forecasting.io import write_json

MODEL_VERSION = "gbt-20261219-01"


def _normalised_records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return [
        {str(key): value for key, value in row.items()} for row in frame.to_dict(orient="records")
    ]


def _overall_rows(metrics: pd.DataFrame) -> dict[str, dict[str, Any]]:
    selected = metrics.loc[(metrics["breakdown"] == "overall") & (metrics["horizon"] == 28)]
    rows: dict[str, dict[str, Any]] = {}
    for row in _normalised_records(selected):
        rows[str(row["model"])] = row
    return rows


def _origin_rows(metrics: pd.DataFrame) -> dict[str, dict[int, dict[str, Any]]]:
    selected = metrics.loc[(metrics["breakdown"] == "origin") & (metrics["horizon"] == 28)]
    lookup: dict[str, dict[int, dict[str, Any]]] = {}
    for row in _normalised_records(selected):
        lookup.setdefault(str(row["model"]), {})[int(row["origin_day"])] = row
    return lookup


def select_model(root: Path | None = None) -> dict[str, Any]:
    """Compare baselines and ML candidates on identical validation rows and select."""
    base = root if root is not None else project_root()
    paths = processed_paths(base)
    backtest_config = load_config("backtest", base)
    ml_config = load_config("ml", base)
    criteria = load_config("model_selection", base)
    baseline_metrics = pd.read_csv(paths["metrics"] / "baselines_ml_subset_metrics.csv")
    ml_metrics = pd.read_csv(paths["metrics"] / "ml_validation_metrics.csv")
    combined = pd.concat([baseline_metrics, ml_metrics], ignore_index=True, sort=False)
    overall = _overall_rows(combined)
    origins = _origin_rows(combined)
    baseline_names = list(backtest_config["baselines"].keys())
    candidate_names = list(ml_config["candidates"].keys())
    best_baseline_name = min(baseline_names, key=lambda name: float(overall[name]["wape"]))
    baseline_wape = float(overall[best_baseline_name]["wape"])
    baseline_rmse = float(overall[best_baseline_name]["rmse"])
    origins_list = [int(origin) for origin in backtest_config["validation_origins"]]
    max_bias = float(criteria["bias_guard"]["maximum_absolute_value"])
    min_stable = int(criteria["stability"]["minimum_origins_better_than_best_baseline"])
    candidate_rows: list[dict[str, Any]] = []
    for name in candidate_names:
        row = overall[name]
        origin_lookup = origins[name]
        better_origins = [
            origin
            for origin in origins_list
            if float(origin_lookup[origin]["wape"])
            < float(origins[best_baseline_name][origin]["wape"])
        ]
        candidate_wape = float(row["wape"])
        rel_bias = float(row["relative_bias"])
        candidate_summary = ml_config["candidates"][name]
        fit_runs = [float(entry["fit_seconds"]) for entry in _candidate_timings(base, name)]
        mean_inference = _candidate_mean_inference(base, name)
        checks = {
            "lower_aggregate_wape_than_best_baseline": candidate_wape < baseline_wape,
            "stability_origins": len(better_origins) >= min_stable,
            "absolute_relative_bias_within_guard": abs(rel_bias) <= max_bias,
        }
        candidate_rows.append(
            {
                "model": name,
                "kind": "lightgbm_candidate",
                "features": candidate_summary["features"],
                "param_overrides": candidate_summary.get("param_overrides", {}),
                "validation_wape_horizon_28": candidate_wape,
                "validation_wape_difference_vs_best_baseline": candidate_wape - baseline_wape,
                "validation_wape_relative_improvement_vs_best_baseline": (
                    baseline_wape - candidate_wape
                )
                / baseline_wape,
                "validation_rmse_horizon_28": float(row["rmse"]),
                "validation_mae_horizon_28": float(row["mae"]),
                "validation_bias_horizon_28": float(row["bias"]),
                "validation_relative_bias_horizon_28": rel_bias,
                "origins_better_than_best_baseline": better_origins,
                "origins_better_count": len(better_origins),
                "checks": checks,
                "qualifies": all(checks.values()),
                "mean_fit_seconds": round(sum(fit_runs) / len(fit_runs), 4) if fit_runs else None,
                "mean_inference_seconds": mean_inference,
            }
        )
    for baseline_name in baseline_names:
        row = overall[baseline_name]
        candidate_rows.append(
            {
                "model": baseline_name,
                "kind": "baseline",
                "features": [],
                "param_overrides": backtest_config["baselines"][baseline_name],
                "validation_wape_horizon_28": float(row["wape"]),
                "validation_wape_difference_vs_best_baseline": float(row["wape"]) - baseline_wape,
                "validation_wape_relative_improvement_vs_best_baseline": (
                    baseline_wape - float(row["wape"])
                )
                / baseline_wape,
                "validation_rmse_horizon_28": float(row["rmse"]),
                "validation_mae_horizon_28": float(row["mae"]),
                "validation_bias_horizon_28": float(row["bias"]),
                "validation_relative_bias_horizon_28": float(row["relative_bias"]),
                "qualifies": baseline_name == best_baseline_name,
                "is_best_baseline": baseline_name == best_baseline_name,
            }
        )
    qualifying = [
        row for row in candidate_rows if row["kind"] == "lightgbm_candidate" and row["qualifies"]
    ]
    if qualifying:
        qualifying.sort(
            key=lambda row: (
                float(row["validation_wape_horizon_28"]),
                float(row["validation_rmse_horizon_28"]),
                float(row["mean_inference_seconds"])
                if row["mean_inference_seconds"] is not None
                else 1e9,
                str(row["model"]),
            )
        )
        selected = qualifying[0]
        selection_kind = "lightgbm_candidate"
    else:
        selected = next(row for row in candidate_rows if row.get("is_best_baseline"))
        selection_kind = "baseline"
    selected_name = str(selected["model"])
    selected_config = ml_config["candidates"].get(selected_name, {})
    result = {
        "primary_metric": criteria["primary_metric"],
        "primary_horizon": int(criteria["primary_horizon"]),
        "evaluation_scope": criteria["evaluation_scope"],
        "criteria": criteria,
        "best_baseline": {
            "model": best_baseline_name,
            "validation_wape_horizon_28": baseline_wape,
            "validation_rmse_horizon_28": baseline_rmse,
            "validation_relative_bias_horizon_28": float(
                overall[best_baseline_name]["relative_bias"]
            ),
        },
        "candidates": candidate_rows,
        "qualifying_candidates": [row["model"] for row in qualifying],
        "selected": {
            "kind": selection_kind,
            "model": selected_name,
            "version": MODEL_VERSION,
            "selection_reason": (
                "lowest aggregate validation WAPE among candidates satisfying WAPE improvement, "
                "at least two better origins, and absolute relative bias <= 0.05"
                if selection_kind == "lightgbm_candidate"
                else "best baseline fallback because no ML candidate satisfied all criteria"
            ),
            "validation_wape_horizon_28": float(selected["validation_wape_horizon_28"]),
            "validation_rmse_horizon_28": float(selected["validation_rmse_horizon_28"]),
            "validation_relative_bias_horizon_28": float(
                selected["validation_relative_bias_horizon_28"]
            ),
            "features": selected_config.get("features", []),
            "param_overrides": selected_config.get("param_overrides", {}),
        },
        "holdout_scored": False,
        "selection_inputs": [
            "reports/metrics/baselines_ml_subset_metrics.csv",
            "reports/metrics/ml_validation_metrics.csv",
        ],
        "candidate_count": len(candidate_names),
        "baseline_count": len(baseline_names),
    }
    write_json(paths["metrics"] / "model_selection.json", result)
    return result


def _candidate_timings(base: Path, candidate_name: str) -> list[dict[str, Any]]:
    import json

    summary = json.loads(
        (base / "reports" / "metrics" / "ml_validation_summary.json").read_text(encoding="utf-8")
    )
    candidate = summary["candidates"][candidate_name]
    return list(candidate["timings"])


def _candidate_mean_inference(base: Path, candidate_name: str) -> float:
    import json

    summary = json.loads(
        (base / "reports" / "metrics" / "ml_validation_summary.json").read_text(encoding="utf-8")
    )
    candidate = summary["candidates"][candidate_name]
    return float(candidate["mean_inference_seconds"])


if __name__ == "__main__":
    report = select_model()
    print(report["selected"])
    for candidate in report["candidates"]:
        if candidate["kind"] == "lightgbm_candidate":
            print(
                candidate["model"],
                f"wape={candidate['validation_wape_horizon_28']:.4f}",
                f"bias={candidate['validation_relative_bias_horizon_28']:.4f}",
                f"qualifies={candidate['qualifies']}",
            )
