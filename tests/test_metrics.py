"""Hand-computed metric tests and edge cases."""

from __future__ import annotations

import math

import numpy as np
import pytest

from demand_forecasting.evaluation.metrics import compute_metrics, wape


def test_metrics_hand_calculated_values() -> None:
    actual = [1.0, 2.0, 3.0, 4.0]
    forecast = [1.0, 1.0, 4.0, 2.0]
    scale = [1.0, 1.0, 4.0, 4.0]
    result = compute_metrics(actual, forecast, scale)
    assert result["count"] == 4
    assert result["mae"] == pytest.approx(1.0)
    assert result["rmse"] == pytest.approx(math.sqrt(1.5))
    assert result["wape"] == pytest.approx(0.4)
    assert result["bias"] == pytest.approx(-0.5)
    assert result["relative_bias"] == pytest.approx(-0.2)
    # squared errors / scales = 0, 1, 0.25, 1 -> mean 0.5625 -> sqrt 0.75
    assert result["rmsse"] == pytest.approx(0.75)
    assert result["rmsse_defined_rows"] == 4
    assert result["rmsse_undefined_rows"] == 0


def test_zero_actuals_leave_wape_and_relative_bias_undefined() -> None:
    result = compute_metrics([0.0, 0.0, 0.0], [0.0, 1.0, 2.0])
    assert result["mae"] == pytest.approx(1.0)
    assert result["rmse"] == pytest.approx(math.sqrt(5.0 / 3.0))
    assert result["wape"] is None
    assert result["relative_bias"] is None
    assert result["bias"] == pytest.approx(1.0)


def test_rmsse_zero_scale_rows_are_counted_undefined() -> None:
    result = compute_metrics([1.0, 2.0, 0.0], [1.0, 3.0, 0.0], [4.0, 4.0, 0.0])
    assert result["rmsse"] == pytest.approx(math.sqrt(0.25 / 2.0))
    assert result["rmsse_defined_rows"] == 2
    assert result["rmsse_undefined_rows"] == 1
    none_defined = compute_metrics([1.0, 2.0], [2.0, 3.0], [0.0, 0.0])
    assert none_defined["rmsse"] is None
    assert none_defined["rmsse_undefined_rows"] == 2


def test_wape_helper_and_invalid_inputs() -> None:
    assert wape([1.0, 3.0], [2.0, 2.0]) == pytest.approx(0.5)
    assert wape([0.0, 0.0], [1.0, 1.0]) is None
    with pytest.raises(ValueError):
        compute_metrics([1.0], [1.0, 2.0])
    with pytest.raises(ValueError):
        compute_metrics([], [])
    with pytest.raises(ValueError):
        compute_metrics([1.0, -1.0], [1.0, 1.0])
    with pytest.raises(ValueError):
        compute_metrics([1.0, np.nan], [1.0, 1.0])
    with pytest.raises(ValueError):
        compute_metrics([1.0, 2.0], [1.0, 2.0], [1.0])
