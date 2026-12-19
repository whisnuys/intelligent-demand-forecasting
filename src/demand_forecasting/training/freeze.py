"""Freeze the validation-selected model and configuration before holdout scoring."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from demand_forecasting.config import load_config, load_json, project_root
from demand_forecasting.data.access import processed_paths
from demand_forecasting.io import (
    json_bytes,
    sha256_bytes,
    sha256_file,
    write_json,
)

FROZEN_CONFIG_FILES = ["data.json", "backtest.json", "ml.json", "model_selection.json"]


class FreezeError(RuntimeError):
    """Raised when frozen configuration or source no longer matches its fingerprint."""


def _source_hashes(base: Path) -> dict[str, str]:
    """Hash only data/model/evaluation/artifact code covered by the frozen forecast."""
    package = base / "src" / "demand_forecasting"
    files: list[Path] = [package / "config.py", package / "io.py"]
    for directory in ("data", "evaluation", "features", "models", "training"):
        files.extend((package / directory).rglob("*.py"))
    return {str(path.relative_to(base)): sha256_file(path) for path in sorted(files)}


def build_freeze_core(base: Path) -> dict[str, Any]:
    """Build deterministic payload covered by the freeze fingerprint."""
    paths = processed_paths(base)
    selection = load_json(paths["metrics"] / "model_selection.json")
    selected = selection["selected"]
    ml_config = load_config("ml", base)
    backtest_config = load_config("backtest", base)
    data_config = load_config("data", base)
    merged_params = {**ml_config["params"], **selected.get("param_overrides", {})}
    config_hashes = {name: sha256_file(base / "configs" / name) for name in FROZEN_CONFIG_FILES}
    return {
        "model_name": str(selected["model"]),
        "model_version": str(selected["version"]),
        "model_kind": str(selected["kind"]),
        "feature_tokens": list(selected["features"]),
        "param_overrides": dict(selected.get("param_overrides", {})),
        "merged_params": merged_params,
        "fit": {
            "train_origin_start_day": int(ml_config["train_origin_start_day"]),
            "train_origin_step_days": int(ml_config["train_origin_step_days"]),
            "minimum_history_days": 57,
            "horizon": int(backtest_config["horizon"]),
        },
        "validation_origins": [int(origin) for origin in backtest_config["validation_origins"]],
        "holdout": {
            "origin_day": int(backtest_config["holdout"]["origin_day"]),
            "start_day": int(backtest_config["holdout"]["start_day"]),
            "end_day": int(backtest_config["holdout"]["end_day"]),
        },
        "store_id": str(data_config["store_id"]),
        "ml_subset_cutoff_day": int(data_config["first_validation_origin_day"]),
        "metric_definitions": {
            "primary": selection["primary_metric"],
            "primary_horizon": int(selection["primary_horizon"]),
            "secondary": ["mae", "rmse", "wape", "bias", "relative_bias", "rmsse"],
            "rmsse_scale": (
                "per-series mean squared in-sample naive one-step error up to origin; "
                "zero scales excluded and counted"
            ),
        },
        "selection_report_sha256": sha256_file(paths["metrics"] / "model_selection.json"),
        "config_sha256": config_hashes,
        "source_sha256": _source_hashes(base),
    }


def freeze_fingerprint(core: dict[str, Any]) -> str:
    """Hash the canonical JSON representation of the freeze core."""
    return sha256_bytes(json_bytes(core))


def freeze_model(root: Path | None = None) -> dict[str, Any]:
    """Write configs/final.json and the freeze evidence before holdout use."""
    base = root if root is not None else project_root()
    paths = processed_paths(base)
    final_path = base / "configs" / "final.json"
    if final_path.exists():
        raise FreezeError(f"frozen model already exists at {final_path}")
    core = build_freeze_core(base)
    fingerprint = freeze_fingerprint(core)
    frozen_at = datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    payload = {
        **core,
        "freeze_fingerprint": fingerprint,
        "frozen_at": frozen_at,
    }
    write_json(final_path, payload)
    years = str(frozen_at[:10].replace("-", ""))
    if str(core["model_version"]) != f"gbt-{years}-01":
        raise FreezeError("model version does not match its frozen date sequence")
    evidence = {
        **payload,
        "final_config_sha256": sha256_file(final_path),
        "selection_report_sha256": sha256_file(paths["metrics"] / "model_selection.json"),
        "holdout_scored_before_freeze": False,
    }
    evidence_path = paths["metrics"] / "final_freeze.json"
    write_json(evidence_path, evidence)
    return {
        "freeze_fingerprint": fingerprint,
        "final_config": str(final_path),
        "final_config_sha256": sha256_file(final_path),
        "frozen_at": frozen_at,
        "model_name": core["model_name"],
        "model_version": core["model_version"],
        "frozen_source_files": len(core["source_sha256"]),
    }


def verify_freeze(root: Path | None = None) -> dict[str, Any]:
    """Recompute hashes and reject stale or tampered freeze configuration."""
    base = root if root is not None else project_root()
    final_path = base / "configs" / "final.json"
    if not final_path.exists():
        raise FreezeError("model has not been frozen; run scripts/freeze_model.py first")
    payload = load_json(final_path)
    expected = str(payload.get("freeze_fingerprint", ""))
    core = build_freeze_core(base)
    actual = freeze_fingerprint(core)
    if actual != expected:
        raise FreezeError(
            "frozen configuration/source hash mismatch; "
            "selection or scoring code changed after freeze"
        )
    return payload


if __name__ == "__main__":
    result = freeze_model()
    print(result)
