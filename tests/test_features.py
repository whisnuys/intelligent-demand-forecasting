"""Hand-checked feature snapshots and future-mutation leakage tests."""

from __future__ import annotations

from typing import Any, cast

import numpy as np
import pandas as pd
import pytest

from demand_forecasting.features.build import (
    CATEGORICAL_FEATURES,
    FeatureContext,
    resolve_feature_columns,
)


def _tiny_frames() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    n_days = 70
    dates = pd.date_range("2011-01-29", periods=n_days, freq="D")
    day_index = np.arange(1, n_days + 1)
    wday = (dates.day_of_week + 2) % 7 + 1
    calendar = pd.DataFrame(
        {
            "day_index": day_index,
            "date": dates,
            "wm_yr_wk": 11101 + (day_index - 1) // 7,
            "wday": wday,
            "month": dates.month,
            "event_type_1": ["Cultural" if day % 10 == 0 else "" for day in day_index],
            "event_type_2": [""] * n_days,
            "snap_CA": (day_index % 2).astype(int),
        }
    ).set_index("day_index", drop=False)
    series = pd.DataFrame(
        {
            "series_id": [0, 1],
            "series_key": ["A_CA_1", "B_CA_1"],
            "item_id": ["A", "B"],
            "dept_id": ["FOODS_1", "HOUSEHOLD_1"],
            "cat_id": ["FOODS", "HOUSEHOLD"],
            "store_id": ["CA_1", "CA_1"],
            "state_id": ["CA", "CA"],
        }
    )
    sales = pd.DataFrame(
        {
            day: [
                float((day + 1) % 5 if day >= 30 else day),
                float((day * 3) % 11),
            ]
            for day in range(1, n_days + 1)
        },
        index=pd.Index([0, 1], name="series_id"),
    )
    weeks = list(range(11101, 11111))
    prices = pd.DataFrame(
        {
            week: [
                [1.0, 1.0, 1.0, 1.0, 1.2, 1.2, 1.2, 1.2, 1.5, 1.5][offset],
                2.0,
            ]
            for offset, week in enumerate(weeks)
        },
        index=pd.Index([0, 1], name="series_id"),
    )
    return sales, series, calendar, prices


def _context(
    sales: pd.DataFrame,
    series: pd.DataFrame,
    calendar: pd.DataFrame,
    prices: pd.DataFrame,
) -> FeatureContext:
    return FeatureContext.from_frames(sales, series, calendar, prices, state_id="CA")


def test_feature_snapshot_matches_hand_calculation() -> None:
    sales, series, calendar, prices = _tiny_frames()
    context = _context(sales, series, calendar, prices)
    tokens = ["history", "identifiers", "horizon", "calendar", "price"]
    frame = context.build_frame([60], tokens, horizon=7, include_target=True)
    assert len(frame) == 2 * 7
    first = frame.iloc[0]
    history = sales.loc[0].to_numpy(dtype=float)
    assert first["origin_day"] == 60
    assert first["series_id"] == 0
    assert first["target_day"] == 61
    assert first["horizon"] == 1
    assert first["lag_0"] == pytest.approx(history[59])
    assert first["lag_1"] == pytest.approx(history[58])
    assert first["lag_6"] == pytest.approx(history[53])
    assert first["lag_56"] == pytest.approx(history[3])
    assert first["rolling_mean_7"] == pytest.approx(history[53:60].mean())
    assert first["rolling_mean_14"] == pytest.approx(history[46:60].mean())
    assert first["rolling_mean_28"] == pytest.approx(history[32:60].mean())
    assert first["rolling_std_28"] == pytest.approx(history[32:60].std(ddof=0))
    assert first["zero_rate_28"] == pytest.approx(np.mean(history[32:60] == 0))
    assert first["momentum_7_28"] == pytest.approx(
        (history[53:60].mean() + 1) / (history[32:60].mean() + 1)
    )
    assert first["target_wday"] == calendar.loc[61, "wday"]
    assert first["target_month"] == calendar.loc[61, "month"]
    assert first["target_snap"] == calendar.loc[61, "snap_CA"]
    assert first["target_event_type_1_code"] == 0
    # Origin day 60 is in week index 8 (11109); last 4 carried prices are 1.2,1.2,1.2,1.5.
    assert first["price_origin"] == pytest.approx(1.5)
    assert first["price_change_4w"] == pytest.approx(0.3)
    assert first["price_mean_4w"] == pytest.approx((1.2 + 1.2 + 1.2 + 1.5) / 4.0)
    assert first["price_vs_mean_4w"] == pytest.approx(1.5 / ((1.2 + 1.2 + 1.2 + 1.5) / 4.0))
    assert first["price_missing"] == 0.0
    assert first["y"] == pytest.approx(history[60])
    last = frame[frame["series_id"] == 0].iloc[-1]
    assert last["horizon"] == 7
    assert last["target_day"] == 67
    assert last["y"] == pytest.approx(history[66])


def test_future_sales_and_future_prices_do_not_change_origin_features() -> None:
    sales, series, calendar, prices = _tiny_frames()
    tokens = ["history", "identifiers", "horizon", "calendar", "price"]
    before = _context(sales, series, calendar, prices).build_frame(
        [60], tokens, horizon=7, include_target=False
    )
    mutated_sales = sales.copy()
    for day in range(61, 71):
        mutated_sales.loc[0, day] = 9999.0
        mutated_sales.loc[1, day] = 8888.0
    mutated_prices = prices.copy()
    for week in price_columns_after_origin_week(prices):
        mutated_prices.loc[0, week] = 99.0
        mutated_prices.loc[1, week] = 77.0
    after = _context(mutated_sales, series, calendar, mutated_prices).build_frame(
        [60], tokens, horizon=7, include_target=False
    )
    feature_columns, _ = resolve_feature_columns(tokens)
    pd.testing.assert_frame_equal(before[feature_columns], after[feature_columns], check_exact=True)
    assert "y" not in after.columns


def price_columns_after_origin_week(prices: pd.DataFrame) -> list[int]:
    # Origin day 60 has wm_yr_wk 11109; only later observed weeks are mutated.
    return [int(column) for column in prices.columns if int(column) > 11109]


def test_target_label_uses_only_its_own_row_and_frame_is_reproducible() -> None:
    sales, series, calendar, prices = _tiny_frames()
    context = _context(sales, series, calendar, prices)
    tokens = ["history", "identifiers", "horizon", "calendar", "price"]
    first = context.build_frame([60], tokens, horizon=7, include_target=True)
    second = context.build_frame([60], tokens, horizon=7, include_target=True)
    pd.testing.assert_frame_equal(first, second)
    for record in first[["series_id", "target_day", "y"]].to_dict(orient="records"):
        series_id = int(record["series_id"])
        target_day = int(record["target_day"])
        assert float(cast(Any, record["y"])) == pytest.approx(
            float(cast(Any, sales.loc[series_id, target_day]))
        )


def test_categorical_metadata_and_invalid_feature_requests() -> None:
    columns, categorical = resolve_feature_columns(["history", "calendar", "horizon"])
    assert "item_code" not in columns
    assert categorical == ["target_event_type_1_code", "target_event_type_2_code"]
    assert set(categorical).issubset(CATEGORICAL_FEATURES)
    with pytest.raises(ValueError):
        resolve_feature_columns(["history", "future_sales"])
    sales, series, calendar, prices = _tiny_frames()
    context = _context(sales, series, calendar, prices)
    with pytest.raises(ValueError):
        context.build_frame([56], ["history", "identifiers", "horizon"], horizon=7)
    with pytest.raises(ValueError):
        context.build_frame(
            [60], ["history", "identifiers", "horizon"], horizon=28, include_target=True
        )
    empty = context.build_frame([60], ["identifiers", "horizon"], horizon=7, include_target=False)
    assert "history" not in empty.columns
    assert len(empty) == 14
