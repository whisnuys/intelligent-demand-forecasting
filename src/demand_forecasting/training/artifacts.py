"""Versioned model artifact and MVP inference bundle with strict contract validation."""

from __future__ import annotations

import json
import math
import os
import re
import resource
import sys
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import pandas as pd

from demand_forecasting.config import load_config, project_root
from demand_forecasting.data.access import (
    load_calendar_processed,
    load_ml_series_processed,
    processed_paths,
)
from demand_forecasting.evaluation.reporting import records_for_json
from demand_forecasting.features.build import load_feature_context, resolve_feature_columns
from demand_forecasting.io import (
    atomic_write_bytes,
    sha256_file,
    write_json,
)
from demand_forecasting.models.gbdt import load_booster, save_booster
from demand_forecasting.training.final_evaluation import fit_selected_model
from demand_forecasting.training.freeze import verify_freeze

HEX_SHA256 = re.compile(r"^[0-9a-f]{64}$")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class BundleContractError(ValueError):
    """Raised when bundle JSON violates schema_version 1."""


class BundleChecksumError(ValueError):
    """Raised when bundle.sha256 is malformed or does not match bundle.json."""


def _calendar_date_iso(calendar: pd.DataFrame, day: int) -> str:
    value = cast(Any, calendar.loc[day, "date"])
    return str(cast(pd.Timestamp, value).date().isoformat())


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _parse_iso_date(value: Any, label: str) -> date:
    if not isinstance(value, str) or ISO_DATE.fullmatch(value) is None:
        raise BundleContractError(f"{label} must be YYYY-MM-DD")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise BundleContractError(f"{label} is not a valid date") from exc
    return parsed


def _parse_iso_utc(value: Any, label: str) -> None:
    if not isinstance(value, str) or not value:
        raise BundleContractError(f"{label} must be a non-empty ISO UTC string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise BundleContractError(f"{label} is not ISO timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        raise BundleContractError(f"{label} must have UTC timezone")


def validate_bundle_contract(bundle: Any, *, expected_series: int | None = None) -> None:
    """Validate the full schema_version 1 contract, dates, ordering, and value rules."""
    if not isinstance(bundle, dict):
        raise BundleContractError("bundle root must be a JSON object")
    if bundle.get("schema_version") != 1 or isinstance(bundle.get("schema_version"), bool):
        raise BundleContractError("schema_version must be integer 1")
    model = bundle.get("model")
    if not isinstance(model, dict):
        raise BundleContractError("model must be an object")
    for key in ("name", "version"):
        if not isinstance(model.get(key), str) or not model[key]:
            raise BundleContractError(f"model.{key} must be a non-empty string")
    origin = _parse_iso_date(model.get("origin"), "model.origin")
    _parse_iso_utc(model.get("generated_at"), "model.generated_at")

    metrics = bundle.get("metrics")
    if not isinstance(metrics, list):
        raise BundleContractError("metrics must be a list")
    seen_metrics: set[tuple[str, int]] = set()
    for index, entry in enumerate(metrics):
        if not isinstance(entry, dict):
            raise BundleContractError(f"metrics[{index}] must be an object")
        name = entry.get("model")
        horizon = entry.get("horizon")
        wape = entry.get("wape")
        if not isinstance(name, str) or not name:
            raise BundleContractError(f"metrics[{index}].model must be a non-empty string")
        if not _is_int(horizon) or horizon not in (7, 14, 28):
            raise BundleContractError(f"metrics[{index}].horizon must be 7, 14, or 28")
        if wape is not None:
            if not _is_number(wape):
                raise BundleContractError(f"metrics[{index}].wape must be a finite number or null")
            if float(wape) < 0:
                raise BundleContractError(f"metrics[{index}].wape must be non-negative")
        metric_key = (name, int(cast(int, horizon)))
        if metric_key in seen_metrics:
            raise BundleContractError("duplicate model/horizon metric entry")
        seen_metrics.add(metric_key)

    series = bundle.get("series")
    if not isinstance(series, list) or not series:
        raise BundleContractError("series must be a non-empty list")
    if expected_series is not None and len(series) != expected_series:
        raise BundleContractError(f"expected {expected_series} served series, found {len(series)}")
    seen_series: set[tuple[str, str]] = set()
    history_start = origin - timedelta(days=55)
    forecast_start = origin + timedelta(days=1)
    forecast_end = origin + timedelta(days=28)
    for index, entry in enumerate(series):
        if not isinstance(entry, dict):
            raise BundleContractError(f"series[{index}] must be an object")
        store_id = entry.get("store_id")
        item_id = entry.get("item_id")
        if (
            not isinstance(store_id, str)
            or not store_id
            or not isinstance(item_id, str)
            or not item_id
        ):
            raise BundleContractError(f"series[{index}] needs non-empty store_id and item_id")
        series_key = (store_id, item_id)
        if series_key in seen_series:
            raise BundleContractError(f"duplicate served series: {series_key}")
        seen_series.add(series_key)
        history = entry.get("history")
        forecast = entry.get("forecast")
        if not isinstance(history, list) or len(history) != 56:
            raise BundleContractError(f"series[{index}].history must have exactly 56 entries")
        if not isinstance(forecast, list) or len(forecast) != 28:
            raise BundleContractError(f"series[{index}].forecast must have exactly 28 entries")
        expected_history_date = history_start
        for point in history:
            if not isinstance(point, dict):
                raise BundleContractError("history point must be an object")
            point_date = _parse_iso_date(point.get("date"), "history.date")
            if point_date != expected_history_date:
                raise BundleContractError(
                    f"history dates must be consecutive ending at origin for series[{index}]"
                )
            units = cast(Any, point).get("units")
            if not _is_int(units) or int(cast(int, units)) < 0:
                raise BundleContractError("history units must be non-negative integers")
            expected_history_date += timedelta(days=1)
        if expected_history_date - timedelta(days=1) != origin:
            raise BundleContractError("history does not end at origin")
        expected_forecast_date = forecast_start
        for point in forecast:
            if not isinstance(point, dict):
                raise BundleContractError("forecast point must be an object")
            point_date = _parse_iso_date(point.get("date"), "forecast.date")
            if point_date != expected_forecast_date:
                raise BundleContractError(
                    f"forecast dates must be consecutive after origin for series[{index}]"
                )
            units = cast(Any, point).get("units")
            if not _is_number(units) or float(cast(float, units)) < 0:
                raise BundleContractError("forecast units must be finite non-negative numbers")
            expected_forecast_date += timedelta(days=1)
        if expected_forecast_date - timedelta(days=1) != forecast_end:
            raise BundleContractError("forecast does not end at origin + 28 days")


def write_bundle_atomic(bundle: dict[str, Any], bundle_path: Path, checksum_path: Path) -> str:
    """Validate, atomically write bundle.json, and atomically write its hex SHA-256 sidecar."""
    validate_bundle_contract(bundle)
    digest = write_json(bundle_path, bundle)
    if sha256_file(bundle_path) != digest:
        raise BundleChecksumError("bundle write digest mismatch")
    atomic_write_bytes(checksum_path, (digest + "\n").encode("ascii"))
    return digest


def load_and_verify_bundle(
    bundle_path: Path, checksum_path: Path, *, expected_series: int | None = None
) -> dict[str, Any]:
    """Verify sidecar checksum and contract, returning the loaded bundle."""
    if not bundle_path.exists() or not checksum_path.exists():
        raise BundleChecksumError("bundle or checksum file is missing")
    checksum_text = checksum_path.read_text(encoding="ascii").rstrip("\n")
    if HEX_SHA256.fullmatch(checksum_text) is None:
        raise BundleChecksumError("bundle.sha256 is not a lowercase hex SHA-256")
    actual = sha256_file(bundle_path)
    if actual != checksum_text:
        raise BundleChecksumError("bundle.sha256 does not match bundle.json bytes")
    try:
        bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BundleContractError("bundle.json is not valid JSON") from exc
    validate_bundle_contract(bundle, expected_series=expected_series)
    return cast(dict[str, Any], bundle)


def _utc_timestamp() -> str:
    override = os.environ.get("DEMAND_FORECASTING_GENERATED_AT")
    if override:
        _parse_iso_utc(override, "DEMAND_FORECASTING_GENERATED_AT")
        return override
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _validation_contract_metrics(base: Path) -> list[dict[str, Any]]:
    paths = processed_paths(base)
    baselines = pd.read_csv(paths["metrics"] / "baselines_ml_subset_metrics.csv")
    ml_metrics = pd.read_csv(paths["metrics"] / "ml_validation_metrics.csv")
    combined = pd.concat([baselines, ml_metrics], ignore_index=True, sort=False)
    overall = combined.loc[
        (combined["breakdown"] == "overall") & (combined["horizon"].isin([7, 14, 28]))
    ]
    rows: list[dict[str, Any]] = []
    for row in overall.to_dict(orient="records"):
        value = row["wape"]
        rows.append(
            {
                "model": str(row["model"]),
                "horizon": int(row["horizon"]),
                "wape": None if pd.isna(value) else float(value),
            }
        )
    return sorted(rows, key=lambda item: (item["model"], item["horizon"]))


def _peak_memory_bytes() -> int:
    raw = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return raw if sys.platform == "darwin" else raw * 1024


def _write_sidecar(path: Path, digest: str) -> None:
    atomic_write_bytes(path, (digest + "\n").encode("ascii"))


def load_mvp_artifact(root: Path | None = None) -> tuple[Any, dict[str, Any]]:
    """Load native model and metadata after verifying checksums and bundle contract."""
    base = root if root is not None else project_root()
    artifact_dir = base / "artifacts" / "mvp"
    model_path = artifact_dir / "model.txt"
    model_checksum_path = artifact_dir / "model.sha256"
    metadata_path = artifact_dir / "metadata.json"
    if not model_path.exists() or not model_checksum_path.exists() or not metadata_path.exists():
        raise BundleChecksumError("MVP artifact files are missing")
    expected = model_checksum_path.read_text(encoding="ascii").rstrip("\n")
    if HEX_SHA256.fullmatch(expected) is None or sha256_file(model_path) != expected:
        raise BundleChecksumError("native model checksum mismatch")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    bundle = load_and_verify_bundle(
        artifact_dir / "bundle.json",
        artifact_dir / "bundle.sha256",
        expected_series=len(metadata["served_series"]["items"]),
    )
    if metadata["model"]["name"] != bundle["model"]["name"]:
        raise BundleContractError("metadata and bundle model names disagree")
    if metadata["model"]["version"] != bundle["model"]["version"]:
        raise BundleContractError("metadata and bundle model versions disagree")
    booster = load_booster(model_path)
    if [str(name) for name in booster.feature_name()] != metadata["model"]["feature_columns"]:
        raise BundleContractError("native model feature order disagrees with metadata")
    return booster, metadata


def export_mvp_bundle(root: Path | None = None) -> dict[str, Any]:
    """Fit the frozen model on all labels through d_1941 and export the API batch bundle."""
    started = time.perf_counter()
    base = root if root is not None else project_root()
    frozen = verify_freeze(base)
    if frozen["model_kind"] != "lightgbm_candidate":
        raise RuntimeError("bundle export for a fallback baseline is not configured in this MVP")
    paths = processed_paths(base)
    data_config = load_config("data", base)
    ml_config = load_config("ml", base)
    ml_series = load_ml_series_processed(base)
    calendar = load_calendar_processed(base)
    origin_day = int(frozen["holdout"]["end_day"])  # last labelled day after final evaluation
    horizon = int(frozen["fit"]["horizon"])
    export_context = load_feature_context(base, ml_subset=True, max_sales_day=origin_day)
    tokens = [str(token) for token in frozen["feature_tokens"]]
    params = dict(frozen["merged_params"])
    feature_columns, categorical_columns = resolve_feature_columns(tokens)
    clip = bool(ml_config["clip_predictions_at_zero"])

    booster, forecast, forecast_frame, fit_origins, fit_seconds, inference_seconds = (
        fit_selected_model(
            export_context,
            tokens,
            params,
            fit_origin_day=origin_day,
            forecast_origin_day=origin_day,
            horizon=horizon,
            train_start_day=int(frozen["fit"]["train_origin_start_day"]),
            train_step_days=int(frozen["fit"]["train_origin_step_days"]),
            clip_nonnegative=clip,
            forecast_include_target=False,
        )
    )
    if fit_origins[-1] + horizon > origin_day:
        raise RuntimeError("export refit target would exceed the export origin")
    if origin_day + horizon > int(calendar["day_index"].max()):
        raise RuntimeError("calendar is too short for export forecast dates")
    if ml_series["series_id"].tolist() != export_context.series["series_id"].tolist():
        raise RuntimeError("served catalogue ordering disagrees with feature context")
    forecast_matrix = forecast.reshape(len(export_context.series), horizon)
    position_by_series = {
        int(series_id): position
        for position, series_id in enumerate(export_context.series["series_id"].tolist())
    }
    history_days = list(range(origin_day - 55, origin_day + 1))
    forecast_days = list(range(origin_day + 1, origin_day + horizon + 1))
    history_dates = [_calendar_date_iso(calendar, day) for day in history_days]
    forecast_dates = [_calendar_date_iso(calendar, day) for day in forecast_days]
    origin_date = _calendar_date_iso(calendar, origin_day)
    generated_at = _utc_timestamp()
    served = ml_series.sort_values("item_id", kind="mergesort").reset_index(drop=True)
    series_payload: list[dict[str, Any]] = []
    for row in served.itertuples(index=False):
        series_id = int(cast(int, row.series_id))
        position = position_by_series[series_id]
        history = [
            {
                "date": history_dates[offset],
                "units": int(round(float(export_context.sales_values[position, day - 1]))),
            }
            for offset, day in enumerate(history_days)
        ]
        forecast_points = [
            {
                "date": forecast_dates[offset],
                "units": round(float(forecast_matrix[position, offset]), 6),
            }
            for offset in range(horizon)
        ]
        series_payload.append(
            {
                "store_id": str(row.store_id),
                "item_id": str(row.item_id),
                "history": history,
                "forecast": forecast_points,
            }
        )
    metrics_entries = _validation_contract_metrics(base)
    bundle = {
        "schema_version": 1,
        "model": {
            "name": str(frozen["model_name"]),
            "version": str(frozen["model_version"]),
            "origin": origin_date,
            "generated_at": generated_at,
        },
        "metrics": metrics_entries,
        "series": series_payload,
    }
    validate_bundle_contract(bundle, expected_series=len(ml_series))
    artifact_dir = base / "artifacts" / "mvp"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    model_path = artifact_dir / "model.txt"
    save_booster(booster, model_path)
    model_digest = sha256_file(model_path)
    _write_sidecar(artifact_dir / "model.sha256", model_digest)
    bundle_path = artifact_dir / "bundle.json"
    bundle_checksum_path = artifact_dir / "bundle.sha256"
    bundle_digest = write_bundle_atomic(bundle, bundle_path, bundle_checksum_path)
    verified_bundle = load_and_verify_bundle(
        bundle_path, bundle_checksum_path, expected_series=len(ml_series)
    )
    if verified_bundle["model"]["version"] != frozen["model_version"]:
        raise BundleContractError("bundle version verification failed")

    holdout_path = paths["metrics"] / "holdout_all_models_metrics.csv"
    holdout_overall: list[dict[str, Any]] = []
    if holdout_path.exists():
        holdout_metrics = pd.read_csv(holdout_path)
        holdout_overall = records_for_json(
            holdout_metrics.loc[
                (holdout_metrics["breakdown"] == "overall")
                & (holdout_metrics["horizon"] == horizon)
            ]
        )
    validation_selected = pd.read_csv(paths["metrics"] / "ml_validation_metrics.csv")
    validation_selected_overall = records_for_json(
        validation_selected.loc[
            (validation_selected["breakdown"] == "overall")
            & (validation_selected["model"].astype(str) == str(frozen["model_name"]))
        ]
    )
    metadata = {
        "schema_version": 1,
        "generated_at": generated_at,
        "model": {
            "name": str(frozen["model_name"]),
            "version": str(frozen["model_version"]),
            "kind": str(frozen["model_kind"]),
            "family": "lightgbm",
            "objective": str(params["objective"]),
            "features_tokens": tokens,
            "feature_columns": feature_columns,
            "categorical_columns": categorical_columns,
            "params": params,
            "seed": int(ml_config["seed"]),
            "clip_predictions_at_zero": clip,
            "native_model_file": "model.txt",
            "native_model_sha256": model_digest,
        },
        "training": {
            "fit_origin_day": origin_day,
            "training_origin_count": len(fit_origins),
            "first_training_origin_day": fit_origins[0],
            "last_training_origin_day": fit_origins[-1],
            "last_training_target_day": fit_origins[-1] + horizon,
            "training_rows": len(fit_origins) * len(ml_series) * horizon,
            "fit_seconds": round(fit_seconds, 4),
            "all_labelled_days_through_export_origin_used": True,
            "fit_origin_after_holdout_scoring": origin_day,
        },
        "export": {
            "origin_day": origin_day,
            "origin_date": origin_date,
            "history_days": [history_days[0], history_days[-1]],
            "history_dates": [history_dates[0], history_dates[-1]],
            "forecast_days": [forecast_days[0], forecast_days[-1]],
            "forecast_dates": [forecast_dates[0], forecast_dates[-1]],
            "horizon": horizon,
            "history_entries_per_series": 56,
            "forecast_entries_per_series": 28,
            "forecast_rounding_decimal_places": 6,
            "future_sales_assumed_zero_or_known": False,
            "future_price_rows_used": False,
            "calendar_known_in_advance": True,
            "row_ordering": "served series sorted by item_id; dates strictly ascending",
        },
        "served_series": {
            "store_id": str(data_config["store_id"]),
            "count": int(len(ml_series)),
            "items": [str(item) for item in served["item_id"].tolist()],
            "selection": data_config["ml_subset"],
            "selection_used_validation_or_holdout_outcomes": False,
        },
        "bundle": {
            "file": "bundle.json",
            "sha256": bundle_digest,
            "schema_version": 1,
            "contains_validation_metrics_only": True,
            "served_series": int(len(series_payload)),
            "history_entries": int(len(series_payload) * 56),
            "forecast_entries": int(len(series_payload) * 28),
            "metric_entries": int(len(metrics_entries)),
        },
        "validation_metrics": {
            "split": "rolling-origin validation origins",
            "origins": [int(value) for value in frozen["validation_origins"]],
            "selected_model_overall": validation_selected_overall,
            "bundle_contains_model_horizon_wape": metrics_entries,
        },
        "holdout_metrics": {
            "split": "final preserved holdout",
            "window_days": [int(frozen["holdout"]["start_day"]), int(frozen["holdout"]["end_day"])],
            "overall_horizon_28": holdout_overall,
            "used_for_selection": False,
        },
        "reproducibility": {
            "freeze_fingerprint": frozen["freeze_fingerprint"],
            "model_selection_report": "reports/metrics/model_selection.json",
            "final_freeze_report": "reports/metrics/final_freeze.json",
            "export_command": ".venv/bin/python -m demand_forecasting.training.artifacts",
            "generated_at_override_env": "DEMAND_FORECASTING_GENERATED_AT",
        },
        "limitations": [
            "Forecasts are point estimates from recorded unit sales, not unconstrained demand.",
            "M5 has no inventory or stockout fields; zeros may include stockouts.",
            (
                "Validation/holdout performance is specific to store CA_1 and 140 fast-moving "
                "series selected before the first validation origin."
            ),
            "This is an offline historical benchmark ending 2016, not live production traffic.",
        ],
    }
    metadata_path = artifact_dir / "metadata.json"
    metadata_digest = write_json(metadata_path, metadata)
    _write_sidecar(artifact_dir / "metadata.sha256", metadata_digest)
    model_loaded, metadata_loaded = load_mvp_artifact(base)
    if (
        int(cast(Any, model_loaded).num_trees()) <= 0
        or metadata_loaded["model"]["version"] != frozen["model_version"]
    ):
        raise RuntimeError("artifact load verification failed")
    bundle_bytes = bundle_path.stat().st_size
    summary = {
        "status": "verified",
        "artifact_dir": str(artifact_dir.relative_to(base)),
        "bundle_path": str(bundle_path.relative_to(base)),
        "bundle_checksum_path": str(bundle_checksum_path.relative_to(base)),
        "bundle_bytes": int(bundle_bytes),
        "bundle_sha256": bundle_digest,
        "checksum_matches": True,
        "contract_validated": True,
        "fresh_load_verified": True,
        "schema_version": 1,
        "model": {
            "name": str(frozen["model_name"]),
            "version": str(frozen["model_version"]),
            "native_file": str(model_path.relative_to(base)),
            "native_bytes": int(model_path.stat().st_size),
            "native_sha256": model_digest,
            "fitted_trees": int(cast(Any, model_loaded).num_trees()),
        },
        "served": {
            "store_id": str(data_config["store_id"]),
            "series": int(len(series_payload)),
            "history_entries_per_series": 56,
            "forecast_entries_per_series": 28,
            "total_history_entries": int(len(series_payload) * 56),
            "total_forecast_entries": int(len(series_payload) * 28),
            "origin_day": origin_day,
            "origin_date": origin_date,
            "history_date_range": [history_dates[0], history_dates[-1]],
            "forecast_date_range": [forecast_dates[0], forecast_dates[-1]],
            "sorted_by": "item_id",
        },
        "metrics": {
            "entries": len(metrics_entries),
            "source": (
                "validation only; baselines_ml_subset_metrics.csv and ml_validation_metrics.csv"
            ),
            "horizons": [7, 14, 28],
        },
        "timings_seconds": {
            "pre_export_fit": round(fit_seconds, 4),
            "native_fit": round(fit_seconds, 4),
            "pre_export_inference": round(inference_seconds, 5),
            "total": round(time.perf_counter() - started, 4),
        },
        "peak_memory_bytes": _peak_memory_bytes(),
        "peak_memory_mib": round(_peak_memory_bytes() / (1024 * 1024), 2),
        "generated_at": generated_at,
        "holdout_scored_for_metadata_after_freeze": True,
        "bundle_metrics_are_validation_only": True,
        "future_sales_targets_used_in_export": False,
        "outputs": {
            "bundle": str(bundle_path.relative_to(base)),
            "bundle_sha256": str(bundle_checksum_path.relative_to(base)),
            "native_model": str(model_path.relative_to(base)),
            "metadata": str(metadata_path.relative_to(base)),
        },
    }
    write_json(paths["metrics"] / "export_summary.json", summary)
    return summary


if __name__ == "__main__":
    export_report = export_mvp_bundle()
    print(export_report)
