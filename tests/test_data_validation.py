"""Validation checks on tiny fixtures and the full raw cross-file check."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

from demand_forecasting.data.validate import (
    check_calendar,
    check_long_sales,
    cross_check_sales_files,
    normalize_calendar,
    status_counts,
)


def _tiny_calendar() -> pd.DataFrame:
    dates = pd.date_range("2011-01-29", periods=3, freq="D")
    raw = pd.DataFrame(
        {
            "date": dates.strftime("%Y-%m-%d"),
            "wm_yr_wk": [11101] * 3,
            "weekday": ["Saturday", "Sunday", "Monday"],
            "wday": [1, 2, 3],
            "month": [1, 1, 1],
            "year": [2011, 2011, 2011],
            "d": ["d_1", "d_2", "d_3"],
            "event_name_1": ["", "", "Event"],
            "event_type_1": ["", "", "Cultural"],
            "event_name_2": ["", "", ""],
            "event_type_2": ["", "", ""],
            "snap_CA": [0, 1, 0],
            "snap_TX": [0, 0, 1],
            "snap_WI": [1, 0, 0],
        }
    )
    return normalize_calendar(raw)


def test_calendar_validation_passes_and_catches_gap_and_duplicate() -> None:
    calendar = _tiny_calendar()
    checks = check_calendar(calendar, expected_rows=3)
    assert status_counts(checks)["fail"] == 0
    gapped = calendar.copy()
    cast(Any, gapped).loc[2, "date"] = cast(Any, gapped.loc[2, "date"]) + pd.Timedelta(days=1)
    assert any(
        check["name"] == "calendar_continuity" and check["status"] == "fail"
        for check in check_calendar(gapped, expected_rows=3)
    )
    duplicate = calendar.copy()
    duplicate.loc[1, "day_index"] = 1
    assert any(
        check["name"] == "calendar_continuity" and check["status"] == "fail"
        for check in check_calendar(duplicate, expected_rows=3)
    )


def test_long_sales_checks_catch_duplicate_negative_missing_and_short_rows() -> None:
    series = pd.DataFrame({"series_id": [0, 1]})
    good = pd.DataFrame(
        {
            "series_id": [0, 0, 0, 1, 1, 1],
            "day_index": [1, 2, 3, 1, 2, 3],
            "sales": pd.Series([0, 2, 3, 1, 0, 4], dtype="uint16"),
        }
    )
    checks = check_long_sales(good, series, expected_series=2, expected_days=3, max_day=3)
    assert status_counts(checks)["fail"] == 0
    duplicate = pd.concat([good, good.iloc[[0]]], ignore_index=True)
    duplicate_check = check_long_sales(
        duplicate, series, expected_series=2, expected_days=3, max_day=3
    )
    assert any(
        check["name"] == "sales_no_duplicates" and check["status"] == "fail"
        for check in duplicate_check
    )
    negative = good.copy()
    negative["sales"] = negative["sales"].astype("int64")
    negative.loc[0, "sales"] = -1
    neg_check = check_long_sales(negative, series, expected_series=2, expected_days=3, max_day=3)
    assert any(
        check["name"] == "sales_nonnegative_integer" and check["status"] == "fail"
        for check in neg_check
    )
    missing = good.copy()
    missing["sales"] = missing["sales"].astype("float64")
    missing.loc[2, "sales"] = np.nan
    miss_check = check_long_sales(missing, series, expected_series=2, expected_days=3, max_day=3)
    assert any(
        check["name"] == "sales_no_missing" and check["status"] == "fail" for check in miss_check
    )
    short_check = check_long_sales(
        good.iloc[:-1], series, expected_series=2, expected_days=3, max_day=3
    )
    assert any(
        check["name"] == "sales_completeness" and check["status"] == "fail" for check in short_check
    )


def test_cross_file_streaming_check_accepts_equal_and_flags_mismatch(tmp_path: Path) -> None:
    base = pd.DataFrame(
        {
            "id": ["A_one", "B_one"],
            "item_id": ["A", "B"],
            "dept_id": ["FOODS_1", "FOODS_1"],
            "cat_id": ["FOODS", "FOODS"],
            "store_id": ["CA_1", "CA_1"],
            "state_id": ["CA", "CA"],
            "d_1": [0, 2],
            "d_2": [3, 4],
        }
    )
    validation = base.copy()
    validation["id"] = ["A_validation", "B_validation"]
    evaluation = base.copy()
    evaluation["id"] = ["A_evaluation", "B_evaluation"]
    eval_path = tmp_path / "evaluation.csv"
    val_path = tmp_path / "validation.csv"
    evaluation.to_csv(eval_path, index=False)
    validation.to_csv(val_path, index=False)
    passed = cross_check_sales_files(eval_path, val_path, chunk_size=1, max_day=2)
    assert passed["status"] == "pass"
    assert passed["metrics"]["rows_compared"] == 2
    assert passed["metrics"]["cells_compared"] == 4
    validation.loc[0, "d_2"] = 99
    validation.to_csv(val_path, index=False)
    failed = cross_check_sales_files(eval_path, val_path, chunk_size=1, max_day=2)
    assert failed["status"] == "fail"
    assert failed["metrics"]["value_mismatches"] == 1


def test_full_raw_cross_file_comparison_when_raw_is_available() -> None:
    root = Path(__file__).resolve().parents[1]
    raw = root / "data" / "raw" / "m5"
    eval_path = raw / "sales_train_evaluation.csv"
    val_path = raw / "sales_train_validation.csv"
    if not eval_path.exists() or not val_path.exists():
        return
    result = cross_check_sales_files(eval_path, val_path)
    assert result["status"] == "pass"
    assert result["metrics"]["rows_compared"] == 30490
    assert result["metrics"]["cells_compared"] == 58327370
    assert result["metrics"]["value_mismatches"] == 0
    assert result["metrics"]["metadata_mismatches"] == 0
    assert result["metrics"]["base_id_mismatches"] == 0
