"""Forecast error metrics with explicit handling of undefined denominators."""

from __future__ import annotations

import math
from typing import Any, cast

import numpy as np


def compute_metrics(
    actual: np.ndarray | list[float],
    forecast: np.ndarray | list[float],
    scale: np.ndarray | list[float] | None = None,
) -> dict[str, Any]:
    """Compute MAE, RMSE, WAPE, bias, relative bias, and optional RMSSE.

    WAPE and relative bias are undefined when total actual sales are zero. RMSSE uses
    a per-row positive naive one-step error scale; rows with zero or non-finite scale
    are excluded from its numerator and counted as undefined.
    """
    y = np.asarray(actual, dtype=np.float64)
    f = np.asarray(forecast, dtype=np.float64)
    if y.ndim != 1 or f.ndim != 1:
        raise ValueError("actual and forecast must be one-dimensional")
    if y.shape != f.shape:
        raise ValueError("actual and forecast must have the same length")
    if y.size == 0:
        raise ValueError("metrics require at least one row")
    if not np.isfinite(y).all() or not np.isfinite(f).all():
        raise ValueError("actual and forecast must be finite")
    if (y < 0).any() or (f < 0).any():
        raise ValueError("actual and forecast must be non-negative")

    error = f - y
    abs_error = np.abs(error)
    squared_error = error * error
    actual_sum = float(y.sum())
    count = int(y.size)
    wape = float(abs_error.sum() / actual_sum) if actual_sum > 0 else None
    relative_bias = float(error.sum() / actual_sum) if actual_sum > 0 else None

    rmsse: float | None = None
    defined = 0
    undefined = 0
    if scale is not None:
        s = np.asarray(scale, dtype=np.float64)
        if s.ndim != 1 or s.shape != y.shape:
            raise ValueError("scale must be one-dimensional with the same length as actual")
        valid = np.isfinite(s) & (s > 0)
        defined = int(valid.sum())
        undefined = int(count - defined)
        if defined > 0:
            rmsse = float(math.sqrt(float(np.mean(squared_error[valid] / s[valid]))))

    return {
        "count": count,
        "mae": float(abs_error.mean()),
        "rmse": float(math.sqrt(float(squared_error.mean()))),
        "wape": wape,
        "bias": float(error.mean()),
        "relative_bias": relative_bias,
        "rmsse": rmsse,
        "rmsse_defined_rows": defined,
        "rmsse_undefined_rows": undefined,
        "actual_sum": actual_sum,
        "forecast_sum": float(f.sum()),
    }


def wape(actual: np.ndarray | list[float], forecast: np.ndarray | list[float]) -> float | None:
    """Return WAPE alone, or None when total actual sales are zero."""
    return cast(float | None, compute_metrics(actual, forecast)["wape"])
