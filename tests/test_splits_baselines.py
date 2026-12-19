"""Tiny hand-checked cases for temporal splits and transparent baselines."""

from __future__ import annotations

import numpy as np
import pytest

from demand_forecasting.evaluation.splits import (
    SplitError,
    assert_fit_origin_before_holdout,
    assert_targets_before_holdout,
    holdout_bounds,
    target_days,
    training_origins,
    validation_origins,
)
from demand_forecasting.models.baselines import (
    forecast_with_baseline,
    moving_average_forecast,
    naive_forecast,
    seasonal_naive_forecast,
)


def _backtest_config() -> dict[str, object]:
    return {
        "horizon": 28,
        "validation_origins": [1801, 1829, 1857, 1885],
        "first_validation_origin_day": 1801,
        "holdout": {"origin_day": 1913, "start_day": 1914, "end_day": 1941},
    }


def test_configured_origins_and_holdout_boundaries_are_clean() -> None:
    config = _backtest_config()
    assert holdout_bounds(config) == (1913, 1914, 1941)
    assert validation_origins(config) == [1801, 1829, 1857, 1885]
    assert target_days(1885, 28)[0] == 1886
    assert target_days(1885, 28)[-1] == 1913
    assert_targets_before_holdout(1913, 1914)
    assert_fit_origin_before_holdout(1913, 1913)
    with pytest.raises(SplitError):
        assert_targets_before_holdout(1914, 1914)
    with pytest.raises(SplitError):
        assert_fit_origin_before_holdout(1914, 1913)


def test_validation_origin_reaching_holdout_is_rejected() -> None:
    config = _backtest_config()
    config["validation_origins"] = [1801, 1829, 1886, 1877]
    with pytest.raises(SplitError):
        validation_origins(config)
    config["validation_origins"] = [1801, 1829, 1885]
    config["first_validation_origin_day"] = 1801
    # 1885 + 28 = 1913 is allowed; changing horizon crosses the boundary.
    config["horizon"] = 29
    config["holdout"] = {"origin_day": 1913, "start_day": 1914, "end_day": 1942}
    with pytest.raises(SplitError):
        validation_origins(config)


def test_training_origin_grid_never_exceeds_fit_origin() -> None:
    origins = training_origins(start_day=91, step_days=14, fit_origin_day=1801, horizon=28)
    assert origins[0] == 91
    assert origins[-1] == 1773
    assert origins[-1] + 28 == 1801 <= 1801
    assert all(right > left for left, right in zip(origins, origins[1:], strict=False))
    assert all(origin + 28 <= 1801 for origin in origins)
    with pytest.raises(SplitError):
        training_origins(start_day=10, step_days=14, fit_origin_day=1801, horizon=28)


def test_naive_and_zero_history_cases() -> None:
    history = np.array([[1.0, 2.0, 3.0], [0.0, 0.0, 0.0]])
    forecasts = naive_forecast(history, 4)
    assert forecasts.shape == (2, 4)
    assert np.array_equal(forecasts[0], [3.0, 3.0, 3.0, 3.0])
    assert np.array_equal(forecasts[1], [0.0, 0.0, 0.0, 0.0])
    with pytest.raises(ValueError):
        naive_forecast(np.empty((2, 0)), 7)
    with pytest.raises(ValueError):
        naive_forecast(history, 0)


def test_seasonal_naive_uses_last_observed_same_weekday_and_rejects_short_series() -> None:
    history = np.array([list(map(float, range(1, 11)))])
    forecasts = seasonal_naive_forecast(history, 8, season_length=7)
    assert np.array_equal(forecasts[0], [4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 4.0])
    with pytest.raises(ValueError):
        seasonal_naive_forecast(np.ones((1, 6)), 7)
    with pytest.raises(ValueError):
        seasonal_naive_forecast(np.empty((1, 0)), 7)


def test_moving_average_window_and_short_history() -> None:
    history = np.array([[1.0, 2.0, 3.0, 4.0], [0.0, 0.0, 0.0, 0.0]])
    forecasts = moving_average_forecast(history, 3, window=3)
    assert np.allclose(forecasts[0], [3.0, 3.0, 3.0])
    assert np.allclose(forecasts[1], [0.0, 0.0, 0.0])
    with pytest.raises(ValueError):
        moving_average_forecast(np.ones((1, 5)), 7, window=6)
    dispatch = forecast_with_baseline("moving_average", history, 3, {"window": 3})
    assert np.allclose(dispatch, forecasts)
    with pytest.raises(ValueError):
        forecast_with_baseline("unknown", history, 3, {})
