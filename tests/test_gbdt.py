"""Small fixture tests for LightGBM round-trip, determinism, clipping, and feature checks."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from demand_forecasting.models.gbdt import (
    FeatureMismatchError,
    fitted_iterations,
    load_booster,
    predict_lgbm,
    save_booster,
    train_lgbm,
)


def _fixture_frame() -> pd.DataFrame:
    rows = 240
    rng = np.random.default_rng(7)
    x1 = rng.uniform(0, 10, size=rows)
    x2 = rng.integers(0, 4, size=rows)
    horizon = np.tile(np.arange(1, 9), rows // 8)
    y = np.clip(2.0 * x1 + 0.5 * x2 - 0.3 * horizon + rng.normal(0, 0.2, rows), 0, None)
    frame = pd.DataFrame({"x1": x1, "x2": x2, "horizon": horizon, "y": y})
    return frame


PARAMS = {
    "objective": "regression",
    "learning_rate": 0.1,
    "num_leaves": 7,
    "min_data_in_leaf": 5,
    "num_iterations": 12,
    "num_threads": 2,
    "deterministic": True,
    "force_row_wise": True,
    "seed": 7,
    "verbosity": -1,
}


def test_tiny_training_prediction_is_nonnegative_and_deterministic() -> None:
    frame = _fixture_frame()
    booster_one, _ = train_lgbm(frame, ["x1", "x2", "horizon"], ["x2"], PARAMS)
    booster_two, _ = train_lgbm(frame, ["x1", "x2", "horizon"], ["x2"], PARAMS)
    predictions_one = predict_lgbm(booster_one, frame, ["x1", "x2", "horizon"])
    predictions_two = predict_lgbm(booster_two, frame, ["x1", "x2", "horizon"])
    assert np.array_equal(predictions_one, predictions_two)
    assert np.all(predictions_one >= 0)
    assert fitted_iterations(booster_one) == 12
    raw = predict_lgbm(booster_one, frame, ["x1", "x2", "horizon"], clip_nonnegative=False)
    assert np.allclose(predictions_one, np.clip(raw, 0.0, None))


def test_native_model_roundtrip_and_feature_mismatch(tmp_path: Path) -> None:
    frame = _fixture_frame()
    booster, _ = train_lgbm(frame, ["x1", "x2", "horizon"], ["x2"], PARAMS)
    before = predict_lgbm(booster, frame, ["x1", "x2", "horizon"])
    path = tmp_path / "model.txt"
    save_booster(booster, path)
    loaded = load_booster(path)
    after = predict_lgbm(loaded, frame, ["x1", "x2", "horizon"])
    assert np.allclose(before, after, atol=0.0, rtol=0.0)
    with pytest.raises(FeatureMismatchError):
        predict_lgbm(loaded, frame, ["x2", "x1", "horizon"])
    with pytest.raises(FeatureMismatchError):
        predict_lgbm(loaded, frame, ["x1", "x2", "horizon", "stale_feature"])
    with pytest.raises(ValueError):
        train_lgbm(frame.drop(columns="x1"), ["x1", "x2", "horizon"], ["x2"], PARAMS)
    with pytest.raises(ValueError):
        train_lgbm(frame.drop(columns="y"), ["x1", "x2"], ["x2"], PARAMS)
