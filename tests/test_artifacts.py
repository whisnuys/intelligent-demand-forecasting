"""Bundle contract, atomic checksum writing, and fresh artifact round-trip tests."""

from __future__ import annotations

import copy
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest

from demand_forecasting.features.build import load_feature_context
from demand_forecasting.io import atomic_write_bytes, sha256_file
from demand_forecasting.models.gbdt import predict_lgbm
from demand_forecasting.training.artifacts import (
    BundleChecksumError,
    BundleContractError,
    load_and_verify_bundle,
    load_mvp_artifact,
    validate_bundle_contract,
    write_bundle_atomic,
)

ORIGIN = date(2016, 5, 22)


def _valid_bundle() -> dict[str, Any]:
    history_dates = [(ORIGIN - timedelta(days=55 - index)).isoformat() for index in range(56)]
    forecast_dates = [(ORIGIN + timedelta(days=index + 1)).isoformat() for index in range(28)]
    return {
        "schema_version": 1,
        "model": {
            "name": "lgbm_tiny_fixture",
            "version": "gbt-20261219-01",
            "origin": ORIGIN.isoformat(),
            "generated_at": "2026-12-19T12:00:00Z",
        },
        "metrics": [
            {"model": "lgbm_tiny_fixture", "horizon": 7, "wape": 0.5},
            {"model": "lgbm_tiny_fixture", "horizon": 14, "wape": 0.52},
            {"model": "lgbm_tiny_fixture", "horizon": 28, "wape": 0.54},
            {"model": "empty_denominator_model", "horizon": 7, "wape": None},
        ],
        "series": [
            {
                "store_id": "CA_1",
                "item_id": item_id,
                "history": [
                    {"date": history_date, "units": index % 5}
                    for index, history_date in enumerate(history_dates)
                ],
                "forecast": [
                    {"date": forecast_date, "units": float(index + offset)}
                    for index, forecast_date in enumerate(forecast_dates)
                ],
            }
            for offset, item_id in enumerate(("A", "B"))
        ],
    }


def test_valid_bundle_contract_passes() -> None:
    validate_bundle_contract(_valid_bundle(), expected_series=2)
    validate_bundle_contract(_valid_bundle(), expected_series=None)


def test_atomic_write_and_checksum_verification(tmp_path: Path) -> None:
    bundle_path = tmp_path / "bundle.json"
    checksum_path = tmp_path / "bundle.sha256"
    digest = write_bundle_atomic(_valid_bundle(), bundle_path, checksum_path)
    assert digest == sha256_file(bundle_path)
    assert checksum_path.read_text(encoding="ascii") == digest + "\n"
    loaded = load_and_verify_bundle(bundle_path, checksum_path, expected_series=2)
    assert loaded["model"]["version"] == "gbt-20261219-01"
    atomic_write_bytes(bundle_path, bundle_path.read_bytes() + b" ")
    with pytest.raises(BundleChecksumError):
        load_and_verify_bundle(bundle_path, checksum_path)


def test_checksum_sidecar_must_be_hex_and_match(tmp_path: Path) -> None:
    bundle_path = tmp_path / "bundle.json"
    checksum_path = tmp_path / "bundle.sha256"
    write_bundle_atomic(_valid_bundle(), bundle_path, checksum_path)
    checksum_path.write_text("not-a-sha\n", encoding="ascii")
    with pytest.raises(BundleChecksumError):
        load_and_verify_bundle(bundle_path, checksum_path)
    checksum_path.write_text(("0" * 64) + "\n", encoding="ascii")
    with pytest.raises(BundleChecksumError):
        load_and_verify_bundle(bundle_path, checksum_path)


def test_contract_rejects_schema_and_model_violations() -> None:
    bad_schema = _valid_bundle()
    bad_schema["schema_version"] = 2
    with pytest.raises(BundleContractError):
        validate_bundle_contract(bad_schema)
    no_tz = _valid_bundle()
    no_tz["model"]["generated_at"] = "2026-12-19T12:00:00"
    with pytest.raises(BundleContractError):
        validate_bundle_contract(no_tz)
    bad_origin = _valid_bundle()
    bad_origin["model"]["origin"] = "22-05-2016"
    with pytest.raises(BundleContractError):
        validate_bundle_contract(bad_origin)
    bad_metric = _valid_bundle()
    bad_metric["metrics"][0]["horizon"] = 30
    with pytest.raises(BundleContractError):
        validate_bundle_contract(bad_metric)
    duplicate_metric = _valid_bundle()
    duplicate_metric["metrics"].append({"model": "lgbm_tiny_fixture", "horizon": 7, "wape": 0.5})
    with pytest.raises(BundleContractError):
        validate_bundle_contract(duplicate_metric)
    with pytest.raises(BundleContractError):
        validate_bundle_contract(_valid_bundle(), expected_series=3)


def test_contract_rejects_history_and_forecast_temporal_or_value_errors() -> None:
    mutations: list[Any] = []
    bundle = _valid_bundle()
    bundle["series"][0]["history"].pop()
    mutations.append(bundle)
    bundle = _valid_bundle()
    bundle["series"][0]["history"][10]["date"] = (
        date.fromisoformat(bundle["series"][0]["history"][10]["date"]) + timedelta(days=1)
    ).isoformat()
    mutations.append(bundle)
    bundle = _valid_bundle()
    bundle["series"][0]["history"][0]["units"] = -1
    mutations.append(bundle)
    bundle = _valid_bundle()
    bundle["series"][0]["history"][0]["units"] = 1.5
    mutations.append(bundle)
    bundle = _valid_bundle()
    bundle["series"][0]["forecast"].pop()
    mutations.append(bundle)
    bundle = _valid_bundle()
    bundle["series"][0]["forecast"][-1]["date"] = "2016-06-20"
    mutations.append(bundle)
    bundle = _valid_bundle()
    bundle["series"][0]["forecast"][0]["units"] = -0.01
    mutations.append(bundle)
    bundle = _valid_bundle()
    bundle["series"][0]["forecast"][0]["units"] = float("inf")
    mutations.append(bundle)
    bundle = _valid_bundle()
    bundle["series"][1]["store_id"] = "CA_1"
    bundle["series"][1]["item_id"] = "A"
    mutations.append(bundle)
    for mutated in mutations:
        with pytest.raises(BundleContractError):
            validate_bundle_contract(mutated)


def test_contract_is_not_mutated_by_validation() -> None:
    bundle = _valid_bundle()
    before = copy.deepcopy(bundle)
    validate_bundle_contract(bundle)
    assert bundle == before


def test_actual_mvp_artifact_roundtrip_predictions_match_bundle() -> None:
    root = Path(__file__).resolve().parents[1]
    artifact_dir = root / "artifacts" / "mvp"
    if not (artifact_dir / "bundle.json").exists():
        pytest.skip("MVP artifact has not been exported in this checkout")
    booster, metadata = load_mvp_artifact(root)
    bundle = load_and_verify_bundle(
        artifact_dir / "bundle.json",
        artifact_dir / "bundle.sha256",
        expected_series=metadata["served_series"]["count"],
    )
    context = load_feature_context(root, ml_subset=True, max_sales_day=1941)
    tokens = metadata["model"]["features_tokens"]
    frame = context.build_frame([1941], tokens, horizon=28, include_target=False)
    prediction = predict_lgbm(
        booster, frame, metadata["model"]["feature_columns"], clip_nonnegative=True
    ).reshape(len(context.series), 28)
    position_by_item = {
        str(item): position
        for position, item in enumerate(context.series["item_id"].astype(str).tolist())
    }
    assert len(bundle["series"]) == metadata["served_series"]["count"]
    for entry in bundle["series"]:
        position = position_by_item[entry["item_id"]]
        expected_history = [
            int(round(float(value))) for value in context.sales_values[position, 1885:1941]
        ]
        assert [point["units"] for point in entry["history"]] == expected_history
        expected_forecast = [round(float(value), 6) for value in prediction[position]]
        assert [point["units"] for point in entry["forecast"]] == pytest.approx(
            expected_forecast, abs=1e-9
        )
    json.loads((artifact_dir / "metadata.json").read_text(encoding="utf-8"))
