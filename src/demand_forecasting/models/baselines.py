"""Transparent vectorised baselines: naive, seasonal naive, and moving average."""

from __future__ import annotations

import math
from typing import Any, cast

import numpy as np


def _as_history_matrix(history: np.ndarray) -> np.ndarray:
    matrix = np.asarray(history, dtype=np.float64)
    if matrix.ndim != 2:
        raise ValueError("history must be a 2D array of shape (series, observed_days)")
    if matrix.shape[1] == 0:
        raise ValueError("baseline requires at least one observed day")
    if not np.isfinite(matrix).all():
        raise ValueError("history must be finite")
    return matrix


def naive_forecast(history: np.ndarray, horizon: int) -> np.ndarray:
    """Repeat the last observed value for every series and horizon."""
    if horizon < 1:
        raise ValueError("horizon must be positive")
    matrix = _as_history_matrix(history)
    forecasts = np.repeat(matrix[:, -1:], horizon, axis=1)
    return cast(np.ndarray, np.clip(forecasts, 0.0, None))


def seasonal_naive_forecast(
    history: np.ndarray, horizon: int, season_length: int = 7
) -> np.ndarray:
    """Use the most recent observed value of the same weekday for each target day.

    For target horizon h, the selected day is T + h - season_length * ceil(h / season_length),
    always inside the last observed seasonal cycle. Short histories raise an error.
    """
    if horizon < 1 or season_length < 1:
        raise ValueError("horizon and season length must be positive")
    matrix = _as_history_matrix(history)
    observed = matrix.shape[1]
    if observed < season_length:
        raise ValueError("seasonal naive needs at least one complete seasonal cycle in history")
    column_indices: list[int] = []
    for h in range(1, horizon + 1):
        day = observed + h - season_length * math.ceil(h / season_length)
        if day < 1 or day > observed:
            raise ValueError("seasonal naive index fell outside observed history")
        column_indices.append(day - 1)
    forecasts = matrix[:, column_indices]
    return cast(np.ndarray, np.clip(forecasts, 0.0, None))


def moving_average_forecast(history: np.ndarray, horizon: int, window: int = 28) -> np.ndarray:
    """Repeat the trailing mean of the last ``window`` observed days."""
    if horizon < 1 or window < 1:
        raise ValueError("horizon and window must be positive")
    matrix = _as_history_matrix(history)
    if matrix.shape[1] < window:
        raise ValueError("moving average history is shorter than the pre-declared window")
    trailing_mean = matrix[:, -window:].mean(axis=1)
    forecasts = np.repeat(trailing_mean[:, None], horizon, axis=1)
    return cast(np.ndarray, np.clip(forecasts, 0.0, None))


def forecast_with_baseline(
    model_name: str, history: np.ndarray, horizon: int, parameters: dict[str, Any]
) -> np.ndarray:
    """Dispatch a configured baseline by name."""
    if model_name == "naive":
        return naive_forecast(history, horizon)
    if model_name == "seasonal_naive":
        return seasonal_naive_forecast(history, horizon, int(parameters.get("season_length", 7)))
    if model_name == "moving_average":
        return moving_average_forecast(history, horizon, int(parameters.get("window", 28)))
    raise ValueError(f"unknown baseline: {model_name}")
