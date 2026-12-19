"""CPU LightGBM wrapper with explicit feature validation and non-negative clipping."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, cast

import lightgbm as lgb
import numpy as np
import pandas as pd

from demand_forecasting.io import atomic_write_bytes


class FeatureMismatchError(ValueError):
    """Raised when a model is asked to predict with a stale or reordered feature list."""


def train_lgbm(
    frame: pd.DataFrame,
    feature_columns: list[str],
    categorical_columns: list[str],
    params: dict[str, Any],
) -> tuple[Any, float]:
    """Train a LightGBM booster on a feature frame with a ``y`` target."""
    if "y" not in frame.columns:
        raise ValueError("training frame must contain target column y")
    missing = [column for column in feature_columns if column not in frame.columns]
    if missing:
        raise ValueError(f"training frame misses features: {missing}")
    categorical = [column for column in categorical_columns if column in feature_columns]
    if any(column not in categorical for column in categorical_columns):
        raise ValueError("categorical feature list must be a subset of feature_columns")
    train_params = dict(params)
    num_iterations = int(train_params.pop("num_iterations", 100))
    features = frame.loc[:, feature_columns].copy()
    for column in categorical:
        features[column] = features[column].astype(np.int16)
    target = frame["y"].to_numpy(dtype=np.float64)
    started = time.perf_counter()
    dataset = lgb.Dataset(
        features,
        label=target,
        feature_name=feature_columns,
        categorical_feature=categorical,
        free_raw_data=True,
    )
    booster: Any = lgb.train(train_params, dataset, num_boost_round=num_iterations)
    elapsed = time.perf_counter() - started
    trained_names = [str(name) for name in booster.feature_name()]
    if trained_names != feature_columns:
        raise RuntimeError("LightGBM stored feature names in an unexpected order")
    return booster, elapsed


def predict_lgbm(
    booster: Any,
    frame: pd.DataFrame,
    feature_columns: list[str],
    *,
    clip_nonnegative: bool = True,
) -> np.ndarray:
    """Predict with feature-order validation, then clip negative values to zero."""
    trained_names = [str(name) for name in booster.feature_name()]
    if trained_names != feature_columns:
        raise FeatureMismatchError("model feature order does not match the requested feature list")
    missing = [column for column in feature_columns if column not in frame.columns]
    if missing:
        raise FeatureMismatchError(f"prediction frame misses features: {missing}")
    raw = np.asarray(booster.predict(frame.loc[:, feature_columns]), dtype=np.float64)
    if raw.ndim != 1 or len(raw) != len(frame):
        raise RuntimeError("LightGBM returned an unexpected prediction shape")
    if not np.isfinite(raw).all():
        raise RuntimeError("LightGBM produced a non-finite prediction")
    return np.clip(raw, 0.0, None) if clip_nonnegative else raw


def model_to_text(booster: Any) -> str:
    """Return the portable LightGBM native model text."""
    return str(cast(Any, booster).model_to_string())


def save_booster(booster: Any, path: Path) -> None:
    """Atomically write a native LightGBM text model."""
    text = model_to_text(booster)
    atomic_write_bytes(path, (text + "\n").encode("utf-8"))


def load_booster(path: Path) -> Any:
    """Load a native LightGBM text model from disk."""
    text = path.read_text(encoding="utf-8")
    return lgb.Booster(model_str=text)


def fitted_iterations(booster: Any) -> int:
    """Return the number of trees in a fitted booster."""
    return int(cast(Any, booster).num_trees())
