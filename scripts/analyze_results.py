"""Post-experiment analysis tables and figures from saved validation predictions.

This script only reads saved validation/holdout metrics and the exported native model. It
does not fit or tune a model and does not touch scoring code covered by the freeze.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from demand_forecasting.config import load_json, project_root
from demand_forecasting.training.artifacts import load_mvp_artifact

METRICS_ORDER = [
    "naive",
    "seasonal_naive",
    "moving_average",
    "lgbm_lags",
    "lgbm_lags_calendar",
    "lgbm_lags_calendar_price",
    "lgbm_tweedie_calendar_price",
]


def _wape(group: pd.DataFrame) -> float | None:
    actual = float(group["actual"].sum())
    return (
        None if actual == 0 else float((group["forecast"] - group["actual"]).abs().sum() / actual)
    )


def _summary(group: pd.DataFrame) -> pd.Series:
    error = group["forecast"] - group["actual"]
    actual_sum = float(group["actual"].sum())
    return pd.Series(
        {
            "rows": int(len(group)),
            "actual_sum": actual_sum,
            "forecast_sum": float(group["forecast"].sum()),
            "abs_error_sum": float(error.abs().sum()),
            "wape": _wape(group),
            "mae": float(error.abs().mean()),
            "rmse": float(np.sqrt((error * error).mean())),
            "bias": float(error.mean()),
            "relative_bias": None if actual_sum == 0 else float(error.sum() / actual_sum),
        }
    )


def _save(fig: plt.Figure, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=130, metadata={"Software": "matplotlib"})
    plt.close(fig)


def run_analysis(root: Path | None = None) -> dict[str, Any]:
    base = root if root is not None else project_root()
    metrics_dir = base / "reports" / "metrics"
    figures_dir = base / "reports" / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    selection = load_json(metrics_dir / "model_selection.json")
    selected = str(selection["selected"]["model"])
    freeze = load_json(base / "configs" / "final.json")
    origins = [int(value) for value in freeze["validation_origins"]]

    baseline_metrics = pd.read_csv(metrics_dir / "baselines_ml_subset_metrics.csv")
    ml_metrics = pd.read_csv(metrics_dir / "ml_validation_metrics.csv")
    validation_metrics = pd.concat([baseline_metrics, ml_metrics], ignore_index=True, sort=False)
    comparison = validation_metrics.loc[validation_metrics["breakdown"] == "overall"].copy()
    comparison["order"] = (
        comparison["model"]
        .astype(str)
        .map({name: index for index, name in enumerate(METRICS_ORDER)})
    )
    comparison = comparison.sort_values(["order", "horizon"]).drop(columns="order")
    comparison.to_csv(metrics_dir / "comparison_validation.csv", index=False)

    predictions = pd.read_parquet(metrics_dir / "ml_validation_predictions.parquet")
    selected_predictions = predictions.loc[predictions["model"].astype(str) == selected].copy()
    selected_predictions["error"] = (
        selected_predictions["forecast"] - selected_predictions["actual"]
    )
    selected_predictions["abs_error"] = selected_predictions["error"].abs()

    tables: dict[str, pd.DataFrame] = {}
    for name, column in [
        ("horizon", "horizon"),
        ("origin", "origin_day"),
        ("volume_tier", "volume_tier"),
        ("intermittency", "intermittency_segment"),
        ("category", "cat_id"),
        ("department", "dept_id"),
        ("weekday", "target_weekday"),
    ]:
        frame = (
            selected_predictions.groupby(column, sort=True, dropna=False)
            .apply(_summary, include_groups=False)
            .reset_index()
        )
        frame.to_csv(metrics_dir / f"error_analysis_by_{name}.csv", index=False)
        tables[name] = frame

    # Baseline comparison per origin and horizon for the selected model and moving average.
    baseline_predictions = pd.read_parquet(metrics_dir / "baselines_ml_subset_predictions.parquet")
    moving_average = baseline_predictions.loc[
        baseline_predictions["model"].astype(str) == "moving_average"
    ].copy()
    moving_average["error"] = moving_average["forecast"] - moving_average["actual"]
    moving_average["abs_error"] = moving_average["error"].abs()
    horizon_compare = (
        pd.concat(
            [
                moving_average.assign(comparison_model="moving_average"),
                selected_predictions.assign(comparison_model=selected),
            ],
            ignore_index=True,
            sort=False,
        )
        .groupby(["comparison_model", "horizon"], sort=True)
        .apply(_summary, include_groups=False)
        .reset_index()
    )
    horizon_compare.to_csv(metrics_dir / "error_analysis_horizon_selected_vs_ma.csv", index=False)

    # Comparison figure at horizon 28.
    h28 = comparison.loc[comparison["horizon"] == 28].copy()
    model_order = [name for name in METRICS_ORDER if name in set(h28["model"].astype(str))]
    h28["model"] = pd.Categorical(h28["model"].astype(str), categories=model_order, ordered=True)
    h28 = h28.sort_values("model")
    colors = ["#9AA5B1"] * 3 + ["#72B7B2"] * 3 + ["#E45756"]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    bars = ax.barh(h28["model"].astype(str), h28["wape"].astype(float), color=colors[: len(h28)])
    ax.invert_yaxis()
    ax.set_xlabel("Validation WAPE at horizon 28 (lower is better)")
    ax.set_title("Identical 140 series, 4 origins, and 15,680 validation rows per candidate")
    ax.bar_label(bars, labels=[f"{value:.3f}" for value in h28["wape"]], padding=2, fontsize=8)
    ax.grid(axis="x", alpha=0.25)
    _save(fig, figures_dir / "ml_validation_wape_h28.png")

    # Per-origin stability figure.
    per_origin_metrics = validation_metrics.loc[
        (validation_metrics["breakdown"] == "origin")
        & (validation_metrics["horizon"] == 28)
        & (validation_metrics["model"].astype(str).isin(["moving_average", selected]))
    ]
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    for model_name, style, color in [
        ("moving_average", "--", "#9AA5B1"),
        (selected, "-", "#E45756"),
    ]:
        subset = per_origin_metrics.loc[
            per_origin_metrics["model"].astype(str) == model_name
        ].sort_values("origin_day")
        ax.plot(
            subset["origin_day"].astype(int),
            subset["wape"].astype(float),
            style,
            marker="o",
            color=color,
            label=model_name,
        )
    ax.set_xticks(origins)
    ax.set_xlabel("Forecast origin (day index)")
    ax.set_ylabel("Validation WAPE at horizon 28")
    ax.set_title("Selected model versus best baseline across four validation origins")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.25)
    _save(fig, figures_dir / "ml_validation_origin_stability.png")

    # Per-horizon exact-day WAPE comparison.
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    for model_name, color in [("moving_average", "#9AA5B1"), (selected, "#E45756")]:
        subset = horizon_compare.loc[horizon_compare["comparison_model"] == model_name].sort_values(
            "horizon"
        )
        ax.plot(
            subset["horizon"].astype(int),
            subset["wape"].astype(float),
            marker="o",
            markersize=3,
            color=color,
            label=model_name,
        )
    ax.set_xlabel("Exact forecast horizon (days after origin)")
    ax.set_ylabel("Validation WAPE for that exact day")
    ax.set_title("Validation error by exact horizon day")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.25)
    _save(fig, figures_dir / "ml_error_by_exact_horizon.png")

    # Segment WAPE at horizon 28: selected vs moving average.
    segment_metrics = validation_metrics.loc[
        (validation_metrics["breakdown"].isin(["volume_tier", "intermittency"]))
        & (validation_metrics["horizon"] == 28)
        & (validation_metrics["model"].astype(str).isin(["moving_average", selected]))
    ]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0))
    for axis, breakdown, column, order in [
        (axes[0], "volume_tier", "volume_tier", ["high", "medium", "low"]),
        (
            axes[1],
            "intermittency",
            "intermittency_segment",
            ["regular_lt_50pct_zero", "intermittent_ge_50pct_zero"],
        ),
    ]:
        subset = segment_metrics.loc[segment_metrics["breakdown"] == breakdown]
        pivot = subset.pivot(index=column, columns="model", values="wape").reindex(order)
        x = np.arange(len(pivot.index))
        width = 0.36
        axis.bar(
            x - width / 2,
            pivot["moving_average"].astype(float),
            width,
            color="#9AA5B1",
            label="moving_average",
        )
        axis.bar(
            x + width / 2, pivot[selected].astype(float), width, color="#E45756", label=selected
        )
        axis.set_xticks(x)
        axis.set_xticklabels(["regular", "intermittent"] if breakdown == "intermittency" else order)
        axis.set_ylabel("Validation WAPE at horizon 28")
        axis.set_title(breakdown.replace("_", " ").title())
        axis.grid(axis="y", alpha=0.25)
    axes[0].legend(frameon=False, fontsize=8)
    _save(fig, figures_dir / "ml_validation_segment_wape.png")

    # Feature importance from the exported native model, descriptive only.
    booster, metadata = load_mvp_artifact(base)
    names = [str(name) for name in booster.feature_name()]
    gain = np.asarray(booster.feature_importance(importance_type="gain"), dtype=np.float64)
    split = np.asarray(booster.feature_importance(importance_type="split"), dtype=np.int64)
    total_gain = float(gain.sum())
    importance = pd.DataFrame(
        {
            "feature": names,
            "gain": gain,
            "gain_share": gain / total_gain if total_gain > 0 else 0.0,
            "split_count": split,
            "feature_group": [_feature_group(name) for name in names],
        }
    ).sort_values(["gain", "feature"], ascending=[False, True], kind="mergesort")
    importance.to_csv(metrics_dir / "feature_importance.csv", index=False)
    top = importance.head(18).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.8))
    bars = ax.barh(top["feature"], top["gain_share"] * 100, color="#4C78A8")
    ax.set_xlabel("Share of total split gain (%)")
    ax.set_title("Exported model gain importance (descriptive, not causal)")
    ax.bar_label(
        bars, labels=[f"{value:.1f}%" for value in top["gain_share"] * 100], padding=2, fontsize=7
    )
    ax.grid(axis="x", alpha=0.25)
    _save(fig, figures_dir / "ml_feature_importance.png")

    selected_origin = (
        selected_predictions.groupby("origin_day")
        .apply(_summary, include_groups=False)
        .reset_index()
    )
    result = {
        "selected_model": selected,
        "model_version": metadata["model"]["version"],
        "validation_rows_selected": int(len(selected_predictions)),
        "feature_count": int(len(names)),
        "top_gain_features": [
            {
                "feature": str(row.feature),
                "gain_share": float(row.gain_share),
                "split_count": int(row.split_count),
            }
            for row in importance.head(12).itertuples(index=False)
        ],
        "selected_per_origin": selected_origin.to_dict(orient="records"),
        "horizon_table_rows": int(len(tables["horizon"])),
        "figures": [
            "ml_validation_wape_h28.png",
            "ml_validation_origin_stability.png",
            "ml_error_by_exact_horizon.png",
            "ml_validation_segment_wape.png",
            "ml_feature_importance.png",
        ],
    }
    return result


def _feature_group(name: str) -> str:
    if name.startswith(("lag_", "rolling_", "zero_rate", "days_since", "momentum_")):
        return "history"
    if name in {"item_code", "dept_code", "cat_code"}:
        return "identifiers"
    if name == "horizon":
        return "horizon"
    if name.startswith("target_"):
        return "calendar"
    if name.startswith("price_"):
        return "price"
    return "other"


if __name__ == "__main__":
    summary = run_analysis()
    print(summary["selected_model"], summary["model_version"], summary["top_gain_features"][:5])
