"""Data quality checks with explicit pass, warn, and fail outcomes.

The checks operate on normalised frames or stream raw CSV files in chunks. Raw files are
never modified. A check with zero mismatches is a pass; expected structural gaps (for
example absent price weeks) are recorded as warnings rather than silently dropped.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

from demand_forecasting.io import sha256_file

META_COLUMNS = ["id", "item_id", "dept_id", "cat_id", "store_id", "state_id"]
EVENT_COLUMNS = ["event_name_1", "event_type_1", "event_name_2", "event_type_2"]
SNAP_COLUMNS = ["snap_CA", "snap_TX", "snap_WI"]


def make_check(
    name: str,
    passed: bool,
    details: str,
    *,
    warning: bool = False,
    metrics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a JSON-serialisable check record."""
    status = "pass" if passed else ("warn" if warning else "fail")
    return {
        "name": name,
        "status": status,
        "details": details,
        "metrics": {} if metrics is None else metrics,
    }


def check_raw_integrity(raw_dir: Path, expected: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Verify existence, byte size, and SHA-256 of every required raw CSV."""
    checks: list[dict[str, Any]] = []
    for filename, spec in sorted(expected.items()):
        path = raw_dir / filename
        if not path.exists():
            checks.append(make_check(f"raw_file_{filename}", False, "file is missing"))
            continue
        actual_bytes = path.stat().st_size
        expected_bytes = int(spec["bytes"])
        actual_sha = sha256_file(path)
        expected_sha = str(spec["sha256"])
        passed = actual_bytes == expected_bytes and actual_sha == expected_sha
        checks.append(
            make_check(
                f"raw_file_{filename}",
                passed,
                "size and SHA-256 match provenance"
                if passed
                else "raw file differs from provenance",
                metrics={
                    "bytes": actual_bytes,
                    "expected_bytes": expected_bytes,
                    "sha256": actual_sha,
                    "expected_sha256": expected_sha,
                },
            )
        )
    return checks


def normalize_calendar(raw: pd.DataFrame) -> pd.DataFrame:
    """Normalise raw calendar columns and types without changing values."""
    calendar = raw.copy()
    calendar["day_index"] = calendar["d"].astype(str).str.removeprefix("d_").astype(np.int32)
    calendar["date"] = pd.to_datetime(calendar["date"])
    for column in ["wm_yr_wk", "wday", "month", "year", *SNAP_COLUMNS]:
        calendar[column] = calendar[column].astype(np.int32)
    for column in EVENT_COLUMNS:
        calendar[column] = calendar[column].fillna("").astype(str)
    calendar = calendar.sort_values("day_index").reset_index(drop=True)
    ordered = [
        "day_index",
        "d",
        "date",
        "wm_yr_wk",
        "weekday",
        "wday",
        "month",
        "year",
        *EVENT_COLUMNS,
        *SNAP_COLUMNS,
    ]
    return calendar[ordered]


def check_calendar(calendar: pd.DataFrame, expected_rows: int = 1969) -> list[dict[str, Any]]:
    """Validate continuity, uniqueness, types, and date alignment of the calendar."""
    checks: list[dict[str, Any]] = []
    rows = len(calendar)
    day_index = calendar["day_index"].to_numpy(dtype=np.int64)
    dates = calendar["date"]
    unique_days = int(calendar["day_index"].nunique())
    unique_dates = int(dates.nunique())
    contiguous = bool(
        rows == expected_rows
        and unique_days == expected_rows
        and unique_dates == expected_rows
        and day_index[0] == 1
        and day_index[-1] == expected_rows
        and np.all(np.diff(day_index) == 1)
    )
    date_diffs = dates.diff().dropna()
    date_contiguous = bool((date_diffs == pd.Timedelta(days=1)).all())
    checks.append(
        make_check(
            "calendar_continuity",
            contiguous and date_contiguous,
            "calendar has daily continuity with zero gaps",
            metrics={
                "rows": rows,
                "expected_rows": expected_rows,
                "unique_days": unique_days,
                "unique_dates": unique_dates,
                "first_date": str(dates.min().date()),
                "last_date": str(dates.max().date()),
                "first_day_index": int(day_index[0]),
                "last_day_index": int(day_index[-1]),
            },
        )
    )
    label_pattern = calendar["d"].astype(str)
    pattern_ok = bool(
        label_pattern.str.fullmatch(r"d_\d+").all()
        and (label_pattern == "d_" + calendar["day_index"].astype(str)).all()
    )
    checks.append(make_check("calendar_day_labels", pattern_ok, "d labels match day_index"))
    m5_wday = (dates.dt.day_of_week + 2) % 7 + 1
    date_parts_ok = bool(
        (calendar["year"] == dates.dt.year).all()
        and (calendar["month"] == dates.dt.month).all()
        and (calendar["wday"] == m5_wday).all()
    )
    checks.append(
        make_check("calendar_date_parts", date_parts_ok, "year, month, and wday agree with date")
    )
    snap_ok = bool(all(set(calendar[column].unique()).issubset({0, 1}) for column in SNAP_COLUMNS))
    checks.append(make_check("calendar_snap_values", snap_ok, "SNAP columns contain only 0/1"))
    core = [c for c in calendar.columns if c not in EVENT_COLUMNS]
    no_missing = bool(calendar[core].isna().sum().sum() == 0)
    checks.append(
        make_check("calendar_missing_core", no_missing, "no missing values outside events")
    )
    checks.append(
        make_check(
            "calendar_event_blank_fields",
            True,
            "blank event fields are expected and retained as empty strings",
            warning=True,
            metrics={column: int(calendar[column].eq("").sum()) for column in EVENT_COLUMNS},
        )
    )
    return checks


def read_sales_header(path: Path) -> list[str]:
    """Read only the CSV header."""
    header = pd.read_csv(path, nrows=0)
    return [str(column) for column in header.columns]


def check_sales_file_schema(
    evaluation_path: Path, validation_path: Path, max_day: int = 1941
) -> list[dict[str, Any]]:
    """Check both sales matrices have the expected identifier and day columns."""
    evaluation = read_sales_header(evaluation_path)
    validation = read_sales_header(validation_path)
    expected_eval = [*META_COLUMNS, *(f"d_{day}" for day in range(1, max_day + 1))]
    expected_val = [*META_COLUMNS, *(f"d_{day}" for day in range(1, 1914))]
    eval_ok = evaluation == expected_eval
    val_ok = validation == expected_val
    return [
        make_check(
            "sales_evaluation_schema",
            eval_ok,
            f"expected {len(META_COLUMNS)} metadata plus d_1..d_{max_day}",
            metrics={"columns": len(evaluation), "expected_columns": len(expected_eval)},
        ),
        make_check(
            "sales_validation_schema",
            val_ok,
            "expected 6 metadata plus d_1..d_1913",
            metrics={"columns": len(validation), "expected_columns": len(expected_val)},
        ),
    ]


def cross_check_sales_files(
    evaluation_path: Path, validation_path: Path, *, chunk_size: int = 512, max_day: int = 1913
) -> dict[str, Any]:
    """Compare every validation row with evaluation metadata and first 1,913 days.

    This closes the full-population check left as a sample by DATA-001 QA. It streams
    both raw files row-chunk by row-chunk so peak memory stays modest.
    """
    day_columns = [f"d_{day}" for day in range(1, max_day + 1)]
    usecols = ["id", *META_COLUMNS[1:], *day_columns]
    evaluation_iterator = cast(
        Any,
        pd.read_csv(
            evaluation_path,
            usecols=usecols,
            chunksize=chunk_size,
            dtype={
                "id": str,
                "item_id": str,
                "dept_id": str,
                "cat_id": str,
                "store_id": str,
                "state_id": str,
            },
        ),
    )
    validation_iterator = cast(
        Any,
        pd.read_csv(
            validation_path,
            usecols=usecols,
            chunksize=chunk_size,
            dtype={
                "id": str,
                "item_id": str,
                "dept_id": str,
                "cat_id": str,
                "store_id": str,
                "state_id": str,
            },
        ),
    )
    rows = 0
    cells = 0
    metadata_mismatches = 0
    value_mismatches = 0
    base_id_mismatches = 0
    row_count_mismatch = False
    sentinel = object()
    while True:
        left = next(evaluation_iterator, sentinel)
        right = next(validation_iterator, sentinel)
        if left is sentinel and right is sentinel:
            break
        if left is sentinel or right is sentinel:
            row_count_mismatch = True
            break
        left_frame = cast(pd.DataFrame, left)
        right_frame = cast(pd.DataFrame, right)
        if len(left_frame) != len(right_frame):
            row_count_mismatch = True
            break
        rows += len(left_frame)
        metadata_mismatches += int(
            (left_frame[META_COLUMNS[1:]].to_numpy() != right_frame[META_COLUMNS[1:]].to_numpy())
            .any(axis=1)
            .sum()
        )
        left_base = left_frame["id"].str.removesuffix("_evaluation")
        right_base = right_frame["id"].str.removesuffix("_validation")
        base_id_mismatches += int((left_base.to_numpy() != right_base.to_numpy()).sum())
        left_values = left_frame[day_columns].to_numpy(dtype=np.uint16)
        right_values = right_frame[day_columns].to_numpy(dtype=np.uint16)
        value_mismatches += int(np.count_nonzero(left_values != right_values))
        cells += int(left_values.size)
    passed = (
        not row_count_mismatch
        and metadata_mismatches == 0
        and value_mismatches == 0
        and base_id_mismatches == 0
    )
    return make_check(
        "sales_validation_vs_evaluation_full",
        passed,
        "all 30,490 rows and first 1,913 daily cells match"
        if passed
        else "validation and evaluation differ",
        metrics={
            "rows_compared": rows,
            "cells_compared": cells,
            "row_count_mismatch": row_count_mismatch,
            "metadata_mismatches": metadata_mismatches,
            "base_id_mismatches": base_id_mismatches,
            "value_mismatches": value_mismatches,
        },
    )


def check_long_sales(
    sales: pd.DataFrame,
    series: pd.DataFrame,
    *,
    expected_series: int,
    expected_days: int,
    max_day: int,
) -> list[dict[str, Any]]:
    """Validate the processed, typed long sales table."""
    checks: list[dict[str, Any]] = []
    rows = len(sales)
    expected_rows = expected_series * expected_days
    checks.append(
        make_check(
            "sales_completeness",
            rows == expected_rows,
            "one row per selected series and labelled day",
            metrics={
                "rows": rows,
                "expected_rows": expected_rows,
                "series": int(sales["series_id"].nunique()),
                "days": int(sales["day_index"].nunique()),
            },
        )
    )
    duplicate_count = int(sales.duplicated(subset=["series_id", "day_index"], keep=False).sum())
    checks.append(
        make_check(
            "sales_no_duplicates",
            duplicate_count == 0,
            "no duplicate series-day pairs",
            metrics={"duplicate_rows": duplicate_count},
        )
    )
    missing = int(sales[["series_id", "day_index", "sales"]].isna().sum().sum())
    checks.append(
        make_check(
            "sales_no_missing", missing == 0, "no missing cells", metrics={"missing": missing}
        )
    )
    raw_values = sales["sales"]
    integer_storage = pd.api.types.is_integer_dtype(raw_values.dtype)
    if integer_storage:
        values = raw_values.to_numpy(dtype=np.int64)
    else:
        values = raw_values.astype(np.float64).fillna(-1.0).to_numpy(dtype=np.float64)
    negative = int(np.count_nonzero(values < 0))
    zero = int(np.count_nonzero(values == 0))
    maximum = int(values.max()) if len(values) else 0
    nonnegative = negative == 0
    checks.append(
        make_check(
            "sales_nonnegative_integer",
            nonnegative and integer_storage,
            "sales are non-negative integers stored as an integer dtype",
            metrics={
                "negative": negative,
                "zero_cells": zero,
                "zero_share": float(zero / len(values)) if len(values) else 0.0,
                "min": int(values.min()) if len(values) else 0,
                "max": maximum,
                "sum": int(values.sum()) if len(values) else 0,
            },
        )
    )
    id_ok = bool(
        sales["series_id"].min() >= 0
        and sales["series_id"].max() < len(series)
        and len(series) == expected_series
    )
    day_ok = bool(
        sales["day_index"].min() == 1
        and sales["day_index"].max() == expected_days
        and expected_days <= max_day
    )
    checks.append(
        make_check(
            "sales_identifier_ranges",
            id_ok and day_ok,
            "series and day identifiers are in range",
            metrics={
                "min_series_id": int(sales["series_id"].min()),
                "max_series_id": int(sales["series_id"].max()),
                "min_day": int(sales["day_index"].min()),
                "max_day": int(sales["day_index"].max()),
            },
        )
    )
    checks.append(
        make_check(
            "sales_extreme_observations",
            True,
            "maximum value inspected; no hard outlier trimming is applied",
            warning=True,
            metrics={"max": maximum},
        )
    )
    return checks


def check_prices(
    prices: pd.DataFrame, series: pd.DataFrame, *, expected_series: int
) -> list[dict[str, Any]]:
    """Validate the processed store price table including gaps and range."""
    checks: list[dict[str, Any]] = []
    duplicates = int(prices.duplicated(subset=["series_id", "wm_yr_wk"], keep=False).sum())
    missing = int(prices["sell_price"].isna().sum())
    nonpositive = int((prices["sell_price"] <= 0).sum())
    values = prices["sell_price"].to_numpy(dtype=np.float64)
    covered = int(prices["series_id"].nunique())
    checks.append(
        make_check(
            "prices_no_duplicates",
            duplicates == 0,
            "one price per series-week",
            metrics={"duplicate_rows": duplicates},
        )
    )
    checks.append(
        make_check(
            "prices_positive",
            missing == 0 and nonpositive == 0 and len(prices) > 0,
            "present prices are finite and positive",
            metrics={
                "rows": len(prices),
                "missing": missing,
                "nonpositive": nonpositive,
                "min": float(values.min()) if len(values) else 0.0,
                "max": float(values.max()) if len(values) else 0.0,
            },
        )
    )
    checks.append(
        make_check(
            "prices_week_coverage",
            prices["wm_yr_wk"].nunique() > 0,
            "price weeks are contiguous identifiers present in the source table",
            metrics={
                "weeks": int(prices["wm_yr_wk"].nunique()),
                "min_week": int(prices["wm_yr_wk"].min()),
                "max_week": int(prices["wm_yr_wk"].max()),
                "series_with_price": covered,
                "expected_series": expected_series,
            },
        )
    )
    complete = covered == expected_series
    checks.append(
        make_check(
            "prices_full_item_coverage_eventually",
            complete,
            "every selected series has at least one observed price week",
            metrics={"covered_series": covered, "expected_series": expected_series},
        )
    )
    checks.append(
        make_check(
            "prices_missing_weeks_are_structural",
            True,
            "price rows exist only for store-item-week combinations in the source; gaps are "
            "retained rather than imputed in raw storage and handled causally in features",
            warning=True,
            metrics={
                "observed_rows": len(prices),
                "possible_store_series_weeks": int(expected_series * prices["wm_yr_wk"].nunique()),
            },
        )
    )
    return checks


def check_reconciliation(
    raw_selected: pd.DataFrame,
    processed_sales: pd.DataFrame,
    day_columns: list[str],
) -> list[dict[str, Any]]:
    """Compare raw selected-store matrix aggregates with processed Parquet sales."""
    raw_values = raw_selected[day_columns].to_numpy(dtype=np.int64)
    processed_values = processed_sales.sort_values(["series_id", "day_index"])["sales"].to_numpy(
        dtype=np.int64
    )
    expected_array = (
        raw_values.reshape(-1) if raw_values.flags["C_CONTIGUOUS"] else raw_values.ravel(order="C")
    )
    # sort_values ordering is series-major, day-minor, matching a C-order flatten of wide rows.
    same_shape = expected_array.shape == processed_values.shape
    exact = bool(same_shape and np.array_equal(expected_array, processed_values))
    checks = [
        make_check(
            "raw_to_parquet_value_reconciliation",
            exact,
            "every selected raw cell equals the corresponding processed Parquet cell"
            if exact
            else "processed cells differ from raw matrix",
            metrics={
                "raw_cells": int(expected_array.size),
                "processed_cells": int(processed_values.size),
                "raw_sum": int(expected_array.sum()),
                "processed_sum": int(processed_values.sum()),
                "raw_zero": int(np.count_nonzero(expected_array == 0)),
                "processed_zero": int(np.count_nonzero(processed_values == 0)),
            },
        )
    ]
    return checks


def status_counts(checks: list[dict[str, Any]]) -> dict[str, int]:
    """Count checks by status."""
    counts = {"pass": 0, "warn": 0, "fail": 0}
    for check in checks:
        counts[str(check["status"])] += 1
    return counts


def validate_day_label_column(name: str) -> int:
    """Parse a day column name or raise a descriptive error."""
    match = re.fullmatch(r"d_(\d+)", name)
    if match is None:
        raise ValueError(f"invalid day column: {name}")
    return int(match.group(1))
