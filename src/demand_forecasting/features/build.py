"""Origin-aware causal history, calendar, event, price, and identifier features.

Every origin-level statistic is computed from sales up to and including the origin T.
Target-day calendar/event fields come from the known calendar table, not from future sales.
Price features use the last observed price at or before the origin week and never future
price rows. The same builder is used for training, validation, final scoring, and export.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from demand_forecasting.data.access import (
    load_calendar_processed,
    load_ml_series_processed,
    load_price_matrix_weekly,
    load_sales_matrix,
    load_series_processed,
)

HISTORY_FEATURES = [
    "lag_0",
    "lag_1",
    "lag_2",
    "lag_3",
    "lag_4",
    "lag_5",
    "lag_6",
    "lag_7",
    "lag_14",
    "lag_21",
    "lag_28",
    "lag_42",
    "lag_56",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_mean_28",
    "rolling_mean_56",
    "rolling_std_28",
    "zero_rate_28",
    "days_since_sale",
    "momentum_7_28",
]
IDENTIFIER_FEATURES = ["item_code", "dept_code", "cat_code"]
HORIZON_FEATURES = ["horizon"]
CALENDAR_FEATURES = [
    "target_wday",
    "target_month",
    "target_day_of_year",
    "target_event_type_1_code",
    "target_event_type_2_code",
    "target_is_event",
    "target_snap",
]
PRICE_FEATURES = [
    "price_origin",
    "price_change_4w",
    "price_mean_4w",
    "price_vs_mean_4w",
    "price_missing",
]
CATEGORICAL_FEATURES = {
    "item_code",
    "dept_code",
    "cat_code",
    "target_event_type_1_code",
    "target_event_type_2_code",
}
TOKEN_COLUMNS: dict[str, list[str]] = {
    "history": HISTORY_FEATURES,
    "identifiers": IDENTIFIER_FEATURES,
    "horizon": HORIZON_FEATURES,
    "calendar": CALENDAR_FEATURES,
    "price": PRICE_FEATURES,
}
MIN_ORIGIN_DAY = 57


def resolve_feature_columns(tokens: list[str]) -> tuple[list[str], list[str]]:
    """Expand configuration tokens into ordered feature and categorical names."""
    columns: list[str] = []
    for token in tokens:
        if token not in TOKEN_COLUMNS:
            raise ValueError(f"unknown feature token: {token}")
        for column in TOKEN_COLUMNS[token]:
            if column not in columns:
                columns.append(column)
    categorical = [column for column in columns if column in CATEGORICAL_FEATURES]
    return columns, categorical


def _rolling_sum_panel(sales: np.ndarray, window: int) -> np.ndarray:
    """Causal trailing sum for every series and day; invalid prefixes are NaN."""
    n_series, n_days = sales.shape
    panel = np.full((n_series, n_days), np.nan, dtype=np.float32)
    cumulative = np.concatenate(
        [np.zeros((n_series, 1), dtype=np.float64), np.cumsum(sales, axis=1, dtype=np.float64)],
        axis=1,
    )
    if n_days >= window:
        trailing = cumulative[:, window:] - cumulative[:, :-window]
        panel[:, window - 1 :] = (trailing / float(window)).astype(np.float32)
    return panel


def _rolling_std_panel(sales: np.ndarray, window: int) -> np.ndarray:
    n_series, n_days = sales.shape
    panel = np.full((n_series, n_days), np.nan, dtype=np.float32)
    cumulative = np.concatenate(
        [np.zeros((n_series, 1), dtype=np.float64), np.cumsum(sales, axis=1, dtype=np.float64)],
        axis=1,
    )
    cumulative_sq = np.concatenate(
        [
            np.zeros((n_series, 1), dtype=np.float64),
            np.cumsum(np.square(sales, dtype=np.float64), axis=1, dtype=np.float64),
        ],
        axis=1,
    )
    if n_days >= window:
        sums = cumulative[:, window:] - cumulative[:, :-window]
        sums_sq = cumulative_sq[:, window:] - cumulative_sq[:, :-window]
        variance = np.maximum(sums_sq / float(window) - np.square(sums / float(window)), 0.0)
        panel[:, window - 1 :] = np.sqrt(variance).astype(np.float32)
    return panel


def _days_since_sale_panel(sales: np.ndarray) -> np.ndarray:
    n_series, n_days = sales.shape
    panel = np.full((n_series, n_days), 999.0, dtype=np.float32)
    last_sale = np.full(n_series, -1, dtype=np.int64)
    for day_zero_based in range(n_days):
        observed = sales[:, day_zero_based] > 0
        last_sale = np.where(observed, day_zero_based, last_sale)
        elapsed = np.where(last_sale >= 0, day_zero_based - last_sale, 999)
        panel[:, day_zero_based] = elapsed.astype(np.float32)
    return panel


@dataclass
class FeatureContext:
    """Arrays and vocabularies needed to create causal features for a fixed catalogue."""

    series: pd.DataFrame
    calendar: pd.DataFrame
    sales_values: np.ndarray
    price_ffill: np.ndarray
    weeks: list[int]
    week_index_by_day: np.ndarray
    event_vocabulary: dict[str, int]
    item_codes: np.ndarray
    dept_codes: np.ndarray
    cat_codes: np.ndarray
    snap_column: str
    history_panels: dict[str, np.ndarray]
    calendar_arrays: dict[str, np.ndarray]

    @classmethod
    def from_frames(
        cls,
        sales_by_series: pd.DataFrame,
        series: pd.DataFrame,
        calendar: pd.DataFrame,
        prices_by_series_week: pd.DataFrame,
        *,
        state_id: str = "CA",
    ) -> FeatureContext:
        """Build a context from processed-style frames (also used by tiny fixtures)."""
        sales_frame = sales_by_series.sort_index(axis=0).sort_index(axis=1).astype(np.float32)
        if [int(column) for column in sales_frame.columns.tolist()] != list(
            range(1, sales_frame.shape[1] + 1)
        ):
            raise ValueError("sales columns must be consecutive day numbers starting at 1")
        sales = sales_frame.to_numpy(dtype=np.float32)
        ordered_series = series.sort_values("series_id", kind="mergesort").reset_index(drop=True)
        ids = ordered_series["series_id"].tolist()
        if sales_frame.index.tolist() != ids:
            raise ValueError("sales matrix rows must align with series_id")
        if len(ordered_series["store_id"].unique()) != 1:
            raise ValueError("feature context supports one store")
        calendar_sorted = calendar.sort_index().copy()
        max_calendar_day = int(calendar_sorted["day_index"].max())
        if list(calendar_sorted.index) != list(range(1, max_calendar_day + 1)):
            raise ValueError("calendar must be consecutive day_index 1..max")
        calendar_sorted["day_of_year"] = calendar_sorted["date"].dt.day_of_year.astype(np.int32)

        item_vocabulary = {
            value: index
            for index, value in enumerate(sorted(ordered_series["item_id"].astype(str).unique()))
        }
        dept_vocabulary = {
            value: index
            for index, value in enumerate(sorted(ordered_series["dept_id"].astype(str).unique()))
        }
        cat_vocabulary = {
            value: index
            for index, value in enumerate(sorted(ordered_series["cat_id"].astype(str).unique()))
        }
        item_codes = (
            ordered_series["item_id"].astype(str).map(item_vocabulary).to_numpy(dtype=np.int16)
        )
        dept_codes = (
            ordered_series["dept_id"].astype(str).map(dept_vocabulary).to_numpy(dtype=np.int16)
        )
        cat_codes = (
            ordered_series["cat_id"].astype(str).map(cat_vocabulary).to_numpy(dtype=np.int16)
        )

        events_1 = calendar_sorted["event_type_1"].astype(str)
        events_2 = calendar_sorted["event_type_2"].astype(str)
        event_vocabulary = {
            value: index
            for index, value in enumerate(sorted(set(events_1.unique()) | set(events_2.unique())))
        }
        calendar_arrays: dict[str, np.ndarray] = {
            "wday": np.full(max_calendar_day + 1, -1, dtype=np.int16),
            "month": np.full(max_calendar_day + 1, -1, dtype=np.int16),
            "day_of_year": np.full(max_calendar_day + 1, -1, dtype=np.int16),
            "event_1": np.zeros(max_calendar_day + 1, dtype=np.int16),
            "event_2": np.zeros(max_calendar_day + 1, dtype=np.int16),
            "is_event": np.zeros(max_calendar_day + 1, dtype=np.int16),
            "snap": np.zeros(max_calendar_day + 1, dtype=np.int16),
        }
        snap_column = f"snap_{state_id}"
        if snap_column not in calendar_sorted.columns:
            raise ValueError(f"calendar has no {snap_column} column")
        days = calendar_sorted["day_index"].to_numpy(dtype=np.int64)
        calendar_arrays["wday"][days] = calendar_sorted["wday"].to_numpy(dtype=np.int16)
        calendar_arrays["month"][days] = calendar_sorted["month"].to_numpy(dtype=np.int16)
        calendar_arrays["day_of_year"][days] = calendar_sorted["day_of_year"].to_numpy(
            dtype=np.int16
        )
        calendar_arrays["event_1"][days] = events_1.map(event_vocabulary).to_numpy(dtype=np.int16)
        calendar_arrays["event_2"][days] = events_2.map(event_vocabulary).to_numpy(dtype=np.int16)
        calendar_arrays["is_event"][days] = events_1.ne("").to_numpy(dtype=np.int16)
        calendar_arrays["snap"][days] = calendar_sorted[snap_column].to_numpy(dtype=np.int16)

        price_matrix = prices_by_series_week.reindex(index=ids).sort_index(axis=1)
        weeks = [int(week) for week in price_matrix.columns]
        price_ffill = price_matrix.ffill(axis=1).to_numpy(dtype=np.float32)
        calendar_weeks = calendar_sorted["wm_yr_wk"].to_numpy(dtype=np.int64)
        week_array = np.asarray(weeks, dtype=np.int64)
        week_index_by_day = np.full(max_calendar_day + 1, -1, dtype=np.int32)
        week_index_by_day[days] = np.searchsorted(week_array, calendar_weeks, side="right") - 1

        history_panels: dict[str, np.ndarray] = {}
        for lag in (0, 1, 2, 3, 4, 5, 6, 7, 14, 21, 28, 42, 56):
            panel = np.full(sales.shape, np.nan, dtype=np.float32)
            if lag == 0:
                panel = sales.copy()
            elif sales.shape[1] > lag:
                panel[:, lag:] = sales[:, :-lag]
            history_panels[f"lag_{lag}"] = panel
        for window in (7, 14, 28, 56):
            history_panels[f"rolling_mean_{window}"] = _rolling_sum_panel(sales, window)
        history_panels["rolling_std_28"] = _rolling_std_panel(sales, 28)
        history_panels["zero_rate_28"] = 1.0 - _rolling_sum_panel(
            (sales > 0).astype(np.float32), 28
        )
        history_panels["days_since_sale"] = _days_since_sale_panel(sales)
        history_panels["momentum_7_28"] = (history_panels["rolling_mean_7"] + 1.0) / (
            history_panels["rolling_mean_28"] + 1.0
        )
        return cls(
            series=ordered_series,
            calendar=calendar_sorted,
            sales_values=sales,
            price_ffill=price_ffill,
            weeks=weeks,
            week_index_by_day=week_index_by_day,
            event_vocabulary=event_vocabulary,
            item_codes=item_codes,
            dept_codes=dept_codes,
            cat_codes=cat_codes,
            snap_column=snap_column,
            history_panels=history_panels,
            calendar_arrays=calendar_arrays,
        )

    @property
    def n_series(self) -> int:
        return len(self.series)

    @property
    def max_sales_day(self) -> int:
        return int(self.sales_values.shape[1])

    def _origin_history(self, feature: str, origins: np.ndarray) -> np.ndarray:
        origin_index = origins - 1
        values = self.history_panels[feature][:, origin_index]
        return values.T.astype(np.float32)

    def _price_origin_features(self, origins: np.ndarray) -> dict[str, np.ndarray]:
        origin_columns = self.week_index_by_day[origins]
        n_origins = len(origins)
        price_origin = np.full((n_origins, self.n_series), np.nan, dtype=np.float32)
        price_lag4 = np.full((n_origins, self.n_series), np.nan, dtype=np.float32)
        price_mean4 = np.full((n_origins, self.n_series), np.nan, dtype=np.float32)
        for row, column in enumerate(origin_columns):
            if column < 0 or column >= len(self.weeks):
                continue
            price_origin[row] = self.price_ffill[:, column]
            if column >= 4:
                price_lag4[row] = self.price_ffill[:, column - 4]
            start = max(0, int(column) - 3)
            window_values = self.price_ffill[:, start : int(column) + 1]
            finite_and_positive = np.isfinite(window_values) & (window_values > 0)
            counts = finite_and_positive.sum(axis=1)
            sums = np.where(finite_and_positive, window_values, 0.0).sum(axis=1)
            price_mean4[row] = np.where(counts > 0, sums / np.maximum(counts, 1), np.nan)
        price_missing = ~np.isfinite(price_origin)
        change_4w = price_origin - price_lag4
        vs_mean = price_origin / np.where(
            np.isfinite(price_mean4) & (price_mean4 > 0), price_mean4, np.nan
        )
        return {
            "price_origin": np.where(price_missing, 0.0, price_origin).astype(np.float32),
            "price_change_4w": np.where(np.isfinite(change_4w), change_4w, 0.0).astype(np.float32),
            "price_mean_4w": np.where(np.isfinite(price_mean4), price_mean4, 0.0).astype(
                np.float32
            ),
            "price_vs_mean_4w": np.where(np.isfinite(vs_mean), vs_mean, 0.0).astype(np.float32),
            "price_missing": price_missing.astype(np.float32),
        }

    def build_frame(
        self,
        origin_days: list[int],
        feature_tokens: list[str],
        *,
        horizon: int = 28,
        include_target: bool = True,
    ) -> pd.DataFrame:
        """Build a flat feature frame for origins x series x horizons."""
        origins = np.asarray(origin_days, dtype=np.int64)
        if origins.ndim != 1 or origins.size == 0:
            raise ValueError("origin_days must be a non-empty one-dimensional list")
        if origins.min() < MIN_ORIGIN_DAY:
            raise ValueError(
                f"origin day must be at least {MIN_ORIGIN_DAY} for full history features"
            )
        if origins.max() > self.max_sales_day:
            raise ValueError("origin day exceeds available observed sales history")
        if horizon < 1 or horizon > 28:
            raise ValueError("horizon must be between 1 and 28")
        target_days = origins[:, None] + np.arange(1, horizon + 1, dtype=np.int64)[None, :]
        if target_days.max() > len(self.calendar_arrays["wday"]) - 1:
            raise ValueError("target day exceeds calendar availability")
        if include_target and target_days.max() > self.max_sales_day:
            raise ValueError("target labels are unavailable beyond the last labelled sales day")

        columns, _ = resolve_feature_columns(feature_tokens)
        n_origins = len(origins)
        n_horizon = horizon
        shape = (n_origins, self.n_series, n_horizon)
        feature_arrays: dict[str, np.ndarray] = {}

        if "history" in feature_tokens or any(column in columns for column in HISTORY_FEATURES):
            for feature in HISTORY_FEATURES:
                if feature in columns:
                    origin_values = self._origin_history(feature, origins)
                    feature_arrays[feature] = np.repeat(
                        origin_values[:, :, None], n_horizon, axis=2
                    ).reshape(shape)
        if "identifiers" in feature_tokens:
            for name, codes in (
                ("item_code", self.item_codes),
                ("dept_code", self.dept_codes),
                ("cat_code", self.cat_codes),
            ):
                if name in columns:
                    feature_arrays[name] = (
                        np.broadcast_to(codes[None, :, None], shape).astype(np.int16).copy()
                    )
        if "horizon" in feature_tokens:
            feature_arrays["horizon"] = np.broadcast_to(
                np.arange(1, horizon + 1, dtype=np.int16)[None, None, :], shape
            ).copy()
        if "calendar" in feature_tokens:
            arrays = self.calendar_arrays
            calendar_sources = {
                "target_wday": arrays["wday"][target_days],
                "target_month": arrays["month"][target_days],
                "target_day_of_year": arrays["day_of_year"][target_days],
                "target_event_type_1_code": arrays["event_1"][target_days],
                "target_event_type_2_code": arrays["event_2"][target_days],
                "target_is_event": arrays["is_event"][target_days],
                "target_snap": arrays["snap"][target_days],
            }
            for name in CALENDAR_FEATURES:
                if name in columns:
                    dtypes = np.int16
                    feature_arrays[name] = (
                        np.broadcast_to(calendar_sources[name][:, None, :], shape)
                        .astype(dtypes)
                        .copy()
                    )
        if "price" in feature_tokens or any(column in columns for column in PRICE_FEATURES):
            price_origin = self._price_origin_features(origins)
            for name in PRICE_FEATURES:
                if name in columns:
                    feature_arrays[name] = np.repeat(
                        price_origin[name][:, :, None], n_horizon, axis=2
                    ).reshape(shape)

        flat_size = int(np.prod(shape))
        data: dict[str, np.ndarray] = {}
        for column in columns:
            data[column] = feature_arrays[column].reshape(flat_size)
        frame = pd.DataFrame(data)

        origin_values = np.repeat(np.repeat(origins, self.n_series), n_horizon).astype(np.int32)
        series_values = np.tile(
            np.repeat(self.series["series_id"].to_numpy(dtype=np.int32), n_horizon), n_origins
        )
        target_values = (
            np.broadcast_to(target_days[:, None, :], (n_origins, self.n_series, n_horizon))
            .reshape(flat_size)
            .astype(np.int32)
        )
        frame.insert(0, "origin_day", origin_values)
        frame.insert(1, "series_id", series_values)
        frame.insert(2, "target_day", target_values)
        item_lookup = self.series.set_index("series_id")["item_id"].astype(str).to_dict()
        frame.insert(
            3, "item_id", pd.Series(series_values).map(item_lookup).astype("category").to_numpy()
        )
        if include_target:
            target_matrix = np.empty(shape, dtype=np.float32)
            for horizon_index in range(horizon):
                columns_for_horizon = target_days[:, horizon_index] - 1
                target_matrix[:, :, horizon_index] = self.sales_values[:, columns_for_horizon].T
            frame["y"] = target_matrix.reshape(flat_size)
        return frame


def load_feature_context(
    root: Path | None = None,
    *,
    ml_subset: bool = True,
    max_sales_day: int | None = None,
) -> FeatureContext:
    """Load processed data and construct the feature context for the ML catalogue.

    Pass ``max_sales_day`` to exclude reserved future labels from validation contexts.
    """
    series = load_ml_series_processed(root) if ml_subset else load_series_processed(root)
    series_ids = series["series_id"].astype(int).tolist()
    sales = load_sales_matrix(root, series_ids=series_ids, max_day=max_sales_day)
    calendar = load_calendar_processed(root)
    price_matrix, _ = load_price_matrix_weekly(root)
    state_id = str(series["state_id"].iloc[0])
    return FeatureContext.from_frames(sales, series, calendar, price_matrix, state_id=state_id)


def feature_availability_rows() -> list[dict[str, Any]]:
    """Return a data-dictionary style availability table for documentation checks."""
    rows: list[dict[str, Any]] = []
    descriptions = {
        "lag_0": "sales on origin day T",
        "lag_1": "sales on T-1",
        "lag_2": "sales on T-2",
        "lag_3": "sales on T-3",
        "lag_4": "sales on T-4",
        "lag_5": "sales on T-5",
        "lag_6": "sales on T-6",
        "lag_7": "sales on T-7",
        "lag_14": "sales on T-14",
        "lag_21": "sales on T-21",
        "lag_28": "sales on T-28",
        "lag_42": "sales on T-42",
        "lag_56": "sales on T-56",
        "rolling_mean_7": "mean sales on T-6..T",
        "rolling_mean_14": "mean sales on T-13..T",
        "rolling_mean_28": "mean sales on T-27..T",
        "rolling_mean_56": "mean sales on T-55..T",
        "rolling_std_28": "sample-population standard deviation of sales on T-27..T",
        "zero_rate_28": "share of zero-sales days on T-27..T",
        "days_since_sale": "days since last positive sale up to T, capped at 999",
        "momentum_7_28": "(rolling_mean_7 + 1) / (rolling_mean_28 + 1)",
        "item_code": "integer code of item_id from fixed catalogue vocabulary",
        "dept_code": "integer code of department",
        "cat_code": "integer code of category",
        "horizon": "direct forecast step h in 1..28",
        "target_wday": "M5 weekday number of target day T+h, known from calendar",
        "target_month": "month of target day, known from calendar",
        "target_day_of_year": "day-of-year of target day, known from calendar",
        "target_event_type_1_code": "coded event_type_1 on target day, known from calendar",
        "target_event_type_2_code": "coded event_type_2 on target day, known from calendar",
        "target_is_event": "whether target day has an event_name_1, known from calendar",
        "target_snap": "state SNAP indicator on target day, known from calendar",
        "price_origin": "last observed price at or before origin week; 0 with flag if unavailable",
        "price_change_4w": (
            "origin carried price minus carried price four weeks earlier; 0 if unavailable"
        ),
        "price_mean_4w": (
            "mean carried observed price over origin week and previous three weeks; "
            "0 if unavailable"
        ),
        "price_vs_mean_4w": "price_origin / price_mean_4w; 0 if unavailable",
        "price_missing": "1 when no price was observed by origin week, else 0",
    }
    availability = {
        **{name: "sales up to and including origin T" for name in HISTORY_FEATURES},
        **{name: "catalogue metadata, fixed before evaluation" for name in IDENTIFIER_FEATURES},
        "horizon": "known at forecast request",
        **{name: "calendar table, known before origin" for name in CALENDAR_FEATURES},
        **{name: "observed price table up to origin week only" for name in PRICE_FEATURES},
    }
    for token_order, token in enumerate(TOKEN_COLUMNS):
        for column in TOKEN_COLUMNS[token]:
            rows.append(
                {
                    "feature": column,
                    "group": token,
                    "group_order": token_order,
                    "description": descriptions[column],
                    "available_at": availability[column],
                    "categorical": column in CATEGORICAL_FEATURES,
                }
            )
    return rows
