"""Forecast origins, rolling training grids, and the untouched holdout guard."""

from __future__ import annotations

from typing import Any


class SplitError(ValueError):
    """Raised when a requested origin or training target would violate temporal order."""


def holdout_bounds(config: dict[str, Any]) -> tuple[int, int, int]:
    """Return (origin_day, first_holdout_day, last_holdout_day) after consistency checks."""
    holdout = config["holdout"]
    origin = int(holdout["origin_day"])
    start = int(holdout["start_day"])
    end = int(holdout["end_day"])
    horizon = int(config["horizon"])
    if start != origin + 1 or end != origin + horizon:
        raise SplitError("holdout must immediately follow its origin and match the horizon")
    return origin, start, end


def validation_origins(config: dict[str, Any]) -> list[int]:
    """Validate and return the configured rolling validation origins."""
    origins = [int(value) for value in config["validation_origins"]]
    horizon = int(config["horizon"])
    holdout_origin, holdout_start, _ = holdout_bounds(config)
    if len(origins) < 3:
        raise SplitError("at least three validation origins are required")
    if origins != sorted(set(origins)):
        raise SplitError("validation origins must be strictly increasing and unique")
    if origins[0] != int(config["first_validation_origin_day"]):
        raise SplitError("first validation origin disagrees with configuration")
    for origin in origins:
        if origin < 56:
            raise SplitError("origin has insufficient history for lag and rolling features")
        if origin + horizon > holdout_origin:
            raise SplitError("validation target window overlaps the final holdout")
        if origin + horizon >= holdout_start and origin > holdout_origin:
            raise SplitError("validation origin is after the holdout boundary")
    for left, right in zip(origins, origins[1:], strict=False):
        if right < left + horizon:
            raise SplitError("validation target windows overlap; use non-overlapping windows")
    return origins


def target_days(origin: int, horizon: int) -> list[int]:
    """Return target day numbers origin+1 through origin+horizon."""
    if origin < 0 or horizon < 1:
        raise SplitError("origin and horizon must be positive")
    return list(range(origin + 1, origin + horizon + 1))


def training_origins(
    *,
    start_day: int,
    step_days: int,
    fit_origin_day: int,
    horizon: int,
    minimum_history_days: int = 56,
) -> list[int]:
    """Return historical training origins whose targets end no later than fit_origin_day.

    At a forecast origin T, a training row from origin t uses only features observed at
    t and a target at t+h. It is permitted only when t+h <= T for every h <= horizon.
    """
    if start_day < minimum_history_days:
        raise SplitError("training origins need the full lag/rolling history")
    if step_days < 1:
        raise SplitError("training origin step must be positive")
    latest_origin = fit_origin_day - horizon
    if latest_origin < start_day:
        raise SplitError("not enough history to fit the model before the forecast origin")
    origins = list(range(start_day, latest_origin + 1, step_days))
    # Ensure the most recent permitted target window ending exactly at fit_origin_day
    # is represented even when the regular grid does not land on fit_origin_day - horizon.
    if origins[-1] != latest_origin:
        origins.append(latest_origin)
    if origins[-1] + horizon > fit_origin_day:
        raise SplitError("training target ends after the fit origin")
    return origins


def assert_targets_before_holdout(target_end_day: int, holdout_start_day: int) -> None:
    """Fail loudly if a training or validation target reaches the holdout."""
    if target_end_day >= holdout_start_day:
        raise SplitError(
            f"target end day {target_end_day} reaches holdout start {holdout_start_day}"
        )


def assert_fit_origin_before_holdout(fit_origin_day: int, holdout_origin_day: int) -> None:
    """Fail loudly if fitting for the holdout score sees data after the holdout origin."""
    if fit_origin_day > holdout_origin_day:
        raise SplitError("fit origin is after the holdout origin")
