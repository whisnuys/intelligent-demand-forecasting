"""Turn immutable M5 raw CSVs into a validated, typed, single-store Parquet subset."""

from __future__ import annotations

import resource
import sys
import time
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

from demand_forecasting.config import load_config, project_root
from demand_forecasting.data.validate import (
    META_COLUMNS,
    check_calendar,
    check_long_sales,
    check_prices,
    check_raw_integrity,
    check_reconciliation,
    check_sales_file_schema,
    cross_check_sales_files,
    make_check,
    normalize_calendar,
    status_counts,
)
from demand_forecasting.io import sha256_file, write_json

DayMatrix = pd.DataFrame


def peak_memory_bytes() -> int:
    """Return the process peak RSS in bytes (macOS reports bytes, Linux KiB)."""
    raw = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return raw if sys.platform == "darwin" else raw * 1024


def _write_parquet(frame: pd.DataFrame, path: Path, compression: str, row_group_size: int) -> None:
    """Write a deterministic-compression Parquet table with a typed Any bridge for stats."""
    cast(Any, frame).to_parquet(
        path,
        index=False,
        engine="pyarrow",
        compression=compression,
        row_group_size=row_group_size,
    )


def choose_store(raw_dir: Path, config: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Apply the pre-declared metadata-only store rule and return the selected store."""
    metadata = pd.read_csv(raw_dir / "sales_train_evaluation.csv", usecols=META_COLUMNS, dtype=str)
    grouped = metadata.groupby("store_id", sort=True).agg(
        series=("id", "size"),
        items=("item_id", "nunique"),
        departments=("dept_id", "nunique"),
        categories=("cat_id", "nunique"),
        state=("state_id", "first"),
    )
    price_rows: dict[str, int] = {}
    price_items: dict[str, set[str]] = {store: set() for store in grouped.index}
    price_weeks: dict[str, set[int]] = {store: set() for store in grouped.index}
    iterator = cast(
        Any,
        pd.read_csv(
            raw_dir / "sell_prices.csv",
            usecols=["store_id", "item_id", "wm_yr_wk"],
            chunksize=1_000_000,
        ),
    )
    for chunk in iterator:
        frame = cast(pd.DataFrame, chunk)
        for store, group in frame.groupby("store_id", sort=False):
            store_name = str(store)
            price_rows[store_name] = price_rows.get(store_name, 0) + len(group)
            price_items[store_name].update(group["item_id"].astype(str).tolist())
            price_weeks[store_name].update(group["wm_yr_wk"].astype(int).tolist())
    max_series = int(grouped["series"].max())
    max_items = int(grouped["items"].max())
    max_departments = int(grouped["departments"].max())
    max_categories = int(grouped["categories"].max())
    stores: list[dict[str, Any]] = []
    candidates: list[str] = []
    for store in sorted(grouped.index):
        row = grouped.loc[store]
        price_item_count = len(price_items[store])
        eligible = bool(
            int(row["series"]) == max_series
            and int(row["items"]) == max_items
            and int(row["departments"]) == max_departments
            and int(row["categories"]) == max_categories
            and price_item_count == int(row["items"])
        )
        if eligible:
            candidates.append(store)
        stores.append(
            {
                "store_id": store,
                "series": int(row["series"]),
                "items": int(row["items"]),
                "departments": int(row["departments"]),
                "categories": int(row["categories"]),
                "state": str(row["state"]),
                "price_rows": price_rows.get(store, 0),
                "price_items": price_item_count,
                "price_weeks": len(price_weeks[store]),
                "eligible_by_metadata_rule": eligible,
            }
        )
    if not candidates:
        raise RuntimeError("no store satisfies the pre-declared metadata selection rule")
    selected = sorted(candidates)[0]
    configured = str(config["store_id"])
    if selected != configured:
        raise RuntimeError(
            f"metadata rule selected {selected}, but frozen configuration names {configured}"
        )
    summary = {
        "rule": config["store_selection"]["rule"],
        "selected_store_id": selected,
        "eligible_stores": sorted(candidates),
        "tie_break": "store_id ascending",
        "stores": stores,
        "uses_sales_outcomes": False,
    }
    return selected, summary


def load_series_metadata(raw_dir: Path, store_id: str, state_id: str) -> pd.DataFrame:
    """Build the selected-store series dimension table sorted by item_id."""
    metadata = pd.read_csv(raw_dir / "sales_train_evaluation.csv", usecols=META_COLUMNS, dtype=str)
    selected = metadata.loc[metadata["store_id"] == store_id].copy()
    selected["series_key"] = selected["id"].str.removesuffix("_evaluation")
    selected = selected.sort_values("item_id", kind="mergesort").reset_index(drop=True)
    selected.insert(0, "series_id", np.arange(len(selected), dtype=np.uint16))
    selected["state_id"] = state_id
    selected = selected[
        ["series_id", "series_key", "item_id", "dept_id", "cat_id", "store_id", "state_id"]
    ]
    return selected


def read_store_wide(
    raw_dir: Path,
    store_id: str,
    series: pd.DataFrame,
    day_columns: list[str],
    chunk_size: int = 1024,
) -> DayMatrix:
    """Read selected-store rows from the wide evaluation CSV in chunks."""
    dtype: dict[str, Any] = {
        "id": str,
        "item_id": str,
        "dept_id": str,
        "cat_id": str,
        "store_id": str,
        "state_id": str,
    }
    dtype.update({column: np.uint32 for column in day_columns})
    usecols = ["id", *META_COLUMNS[1:], *day_columns]
    iterator = cast(
        Any,
        pd.read_csv(
            raw_dir / "sales_train_evaluation.csv",
            usecols=usecols,
            dtype=dtype,
            chunksize=chunk_size,
        ),
    )
    selected_parts: list[pd.DataFrame] = []
    for chunk in iterator:
        frame = cast(pd.DataFrame, chunk)
        part = frame.loc[frame["store_id"] == store_id, ["id", *day_columns]].copy()
        if len(part):
            selected_parts.append(part)
    selected = pd.concat(selected_parts, ignore_index=True)
    selected["series_key"] = selected["id"].str.removesuffix("_evaluation")
    mapping = dict(zip(series["series_key"], series["series_id"], strict=True))
    selected["series_id"] = selected["series_key"].map(mapping)
    if selected["series_id"].isna().any():
        raise RuntimeError("raw series key missing from series metadata")
    selected["series_id"] = selected["series_id"].astype(np.uint16)
    selected = selected.sort_values("series_id", kind="mergesort").reset_index(drop=True)
    if len(selected) != len(series):
        raise RuntimeError("selected-store row count differs from series metadata")
    day_frame = selected[day_columns].astype(np.uint16)
    day_frame.insert(0, "series_id", selected["series_id"].to_numpy())
    return day_frame


def normalize_prices(
    raw_dir: Path, store_id: str, series: pd.DataFrame, chunk_size: int = 1_000_000
) -> pd.DataFrame:
    """Filter sell_prices.csv to the store and map item_id to series_id."""
    item_to_series = dict(zip(series["item_id"], series["series_id"], strict=True))
    iterator = cast(
        Any,
        pd.read_csv(
            raw_dir / "sell_prices.csv",
            usecols=["store_id", "item_id", "wm_yr_wk", "sell_price"],
            dtype={"store_id": str, "item_id": str, "wm_yr_wk": np.int32, "sell_price": np.float64},
            chunksize=chunk_size,
        ),
    )
    parts: list[pd.DataFrame] = []
    for chunk in iterator:
        frame = cast(pd.DataFrame, chunk)
        part = frame.loc[
            frame["store_id"] == store_id, ["item_id", "wm_yr_wk", "sell_price"]
        ].copy()
        if len(part):
            part["series_id"] = part["item_id"].map(item_to_series)
            if part["series_id"].isna().any():
                raise RuntimeError("raw price item missing from series metadata")
            parts.append(part[["series_id", "wm_yr_wk", "sell_price"]])
    prices = pd.concat(parts, ignore_index=True)
    prices["series_id"] = prices["series_id"].astype(np.uint16)
    prices["wm_yr_wk"] = prices["wm_yr_wk"].astype(np.uint16)
    prices["sell_price"] = prices["sell_price"].astype(np.float32)
    return prices.sort_values(["wm_yr_wk", "series_id"], kind="mergesort").reset_index(drop=True)


def melt_store_sales(wide: DayMatrix, day_columns: list[str]) -> pd.DataFrame:
    """Convert the selected wide sales matrix into compact long format."""
    day_map = {column: int(column.split("_")[1]) for column in day_columns}
    long = wide.melt(
        id_vars=["series_id"], value_vars=day_columns, var_name="d", value_name="sales"
    )
    long["day_index"] = long["d"].map(day_map).astype(np.uint16)
    long["sales"] = long["sales"].astype(np.uint16)
    long = long[["series_id", "day_index", "sales"]].sort_values(
        ["day_index", "series_id"], kind="mergesort"
    )
    return long.reset_index(drop=True)


def select_ml_series(
    wide: DayMatrix,
    series: pd.DataFrame,
    day_columns: list[str],
    cutoff_day: int,
    top_n_per_department: int,
) -> pd.DataFrame:
    """Select fast-moving items by department using only d_1..cutoff_day sales."""
    columns = day_columns[:cutoff_day]
    values = wide.set_index("series_id")[columns]
    totals = values.sum(axis=1).astype(np.int64)
    zeros = values.eq(0).sum(axis=1).astype(np.int64)
    stats = pd.DataFrame(
        {
            "series_id": totals.index.to_numpy(dtype=np.uint16),
            "total_units_pre": totals.to_numpy(dtype=np.int64),
            "zero_days_pre": zeros.to_numpy(dtype=np.int64),
        }
    )
    merged = series.merge(stats, on="series_id", how="left", validate="one_to_one")
    merged["zero_share_pre"] = merged["zero_days_pre"] / float(cutoff_day)
    merged = merged.sort_values(
        ["dept_id", "total_units_pre", "item_id"],
        ascending=[True, False, True],
        kind="mergesort",
    )
    merged["rank_in_department"] = merged.groupby("dept_id").cumcount() + 1
    selected = merged.loc[merged["rank_in_department"] <= top_n_per_department].copy()
    selected = selected.sort_values(
        ["total_units_pre", "item_id"], ascending=[False, True], kind="mergesort"
    ).reset_index(drop=True)
    selected["volume_rank_pre"] = np.arange(1, len(selected) + 1, dtype=np.int32)
    count = len(selected)
    selected["volume_tier"] = np.where(
        selected["volume_rank_pre"] <= count / 3.0,
        "high",
        np.where(selected["volume_rank_pre"] <= 2.0 * count / 3.0, "medium", "low"),
    )
    selected["intermittency_segment"] = np.where(
        selected["zero_share_pre"] >= 0.5,
        "intermittent_ge_50pct_zero",
        "regular_lt_50pct_zero",
    )
    selected = selected.sort_values("series_id", kind="mergesort").reset_index(drop=True)
    ordered = [
        "series_id",
        "item_id",
        "dept_id",
        "cat_id",
        "store_id",
        "state_id",
        "total_units_pre",
        "zero_days_pre",
        "zero_share_pre",
        "rank_in_department",
        "volume_rank_pre",
        "volume_tier",
        "intermittency_segment",
    ]
    return selected[ordered]


def run_data_pipeline(root: Path | None = None) -> dict[str, Any]:
    """Execute validation, subset selection, preprocessing, and Parquet reconciliation."""
    started = time.perf_counter()
    base = root if root is not None else project_root()
    config = load_config("data", base)
    raw_dir = base / str(config["raw_dir"])
    processed_dir = base / str(config["processed_dir"])
    metrics_dir = base / str(config["metrics_dir"])
    processed_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)
    compression = str(config["parquet"]["compression"])
    row_group_size = int(config["parquet"]["row_group_size"])
    max_day = int(config["max_day"])
    day_columns = [f"d_{day}" for day in range(1, max_day + 1)]

    checks: list[dict[str, Any]] = []
    checks.extend(check_raw_integrity(raw_dir, config["expected_raw_files"]))
    checks.extend(
        check_sales_file_schema(
            raw_dir / "sales_train_evaluation.csv",
            raw_dir / "sales_train_validation.csv",
            max_day=max_day,
        )
    )
    cross = cross_check_sales_files(
        raw_dir / "sales_train_evaluation.csv",
        raw_dir / "sales_train_validation.csv",
    )
    checks.append(cross)

    store_start = time.perf_counter()
    store_id, store_summary = choose_store(raw_dir, config)
    checks.append(
        make_check(
            "metadata_store_selection",
            store_id == str(config["store_id"]),
            store_summary["rule"],
            metrics={
                "selected": store_id,
                "eligible_stores": store_summary["eligible_stores"],
                "uses_sales_outcomes": False,
            },
        )
    )
    series = load_series_metadata(raw_dir, store_id, str(config["state_id"]))
    raw_calendar = pd.read_csv(raw_dir / "calendar.csv", dtype={"d": str})
    calendar = normalize_calendar(raw_calendar)
    checks.extend(check_calendar(calendar, expected_rows=1969))
    wide = read_store_wide(raw_dir, store_id, series, day_columns)
    checks.append(
        make_check(
            "series_metadata_dimensions",
            len(series) == 3049
            and series["item_id"].nunique() == 3049
            and series["dept_id"].nunique() == 7
            and series["cat_id"].nunique() == 3
            and series["store_id"].nunique() == 1
            and series["series_id"].is_unique,
            "single store keeps 3,049 unique item series across 7 departments and 3 categories",
            metrics={
                "series": len(series),
                "items": int(series["item_id"].nunique()),
                "departments": int(series["dept_id"].nunique()),
                "categories": int(series["cat_id"].nunique()),
                "store": store_id,
            },
        )
    )
    long_sales = melt_store_sales(wide, day_columns)
    checks.extend(
        check_long_sales(
            long_sales,
            series,
            expected_series=len(series),
            expected_days=max_day,
            max_day=max_day,
        )
    )
    prices = normalize_prices(raw_dir, store_id, series)
    checks.extend(check_prices(prices, series, expected_series=len(series)))

    # Write Parquet files. Raw files remain untouched and read-only.
    _write_parquet(calendar, processed_dir / "calendar.parquet", compression, row_group_size)
    _write_parquet(series, processed_dir / "series.parquet", compression, row_group_size)
    sales_path = processed_dir / f"sales_{store_id}.parquet"
    _write_parquet(long_sales, sales_path, compression, row_group_size)
    prices_path = processed_dir / f"prices_{store_id}.parquet"
    _write_parquet(prices, prices_path, compression, row_group_size)

    processed_sales = pd.read_parquet(sales_path)
    checks.extend(check_reconciliation(wide, processed_sales, day_columns))

    subset_config = config["ml_subset"]
    selection_start = time.perf_counter()
    ml_series = select_ml_series(
        wide,
        series,
        day_columns,
        cutoff_day=int(subset_config["volume_cutoff_day"]),
        top_n_per_department=int(subset_config["top_n_per_department"]),
    )
    selection_elapsed = time.perf_counter() - selection_start
    ml_series_path = processed_dir / "ml_series.parquet"
    _write_parquet(ml_series, ml_series_path, compression, row_group_size)
    per_department = ml_series.groupby("dept_id").size().to_dict()
    tier_counts = ml_series.groupby("volume_tier").size().to_dict()
    intermittency_counts = ml_series.groupby("intermittency_segment").size().to_dict()
    checks.append(
        make_check(
            "ml_subset_selection",
            len(ml_series) == 7 * int(subset_config["top_n_per_department"])
            and all(
                int(count) == int(subset_config["top_n_per_department"])
                for count in per_department.values()
            )
            and int(ml_series["total_units_pre"].max()) >= 0,
            "ML series fixed before the first validation origin, 20 per department",
            metrics={
                "selected_series": len(ml_series),
                "cutoff_day": int(subset_config["volume_cutoff_day"]),
                "per_department": {str(k): int(v) for k, v in per_department.items()},
                "volume_tiers": {str(k): int(v) for k, v in tier_counts.items()},
                "intermittency": {str(k): int(v) for k, v in intermittency_counts.items()},
            },
        )
    )

    counts = status_counts(checks)
    processed_files: dict[str, dict[str, Any]] = {}
    row_counts = {
        "calendar.parquet": len(calendar),
        "series.parquet": len(series),
        sales_path.name: len(long_sales),
        prices_path.name: len(prices),
        ml_series_path.name: len(ml_series),
    }
    for path in sorted(processed_dir.glob("*.parquet")):
        processed_files[path.name] = {
            "bytes": path.stat().st_size,
            "rows": int(row_counts.get(path.name, 0)),
            "sha256": sha256_file(path),
        }
    elapsed = time.perf_counter() - started
    report = {
        "status": "pass" if counts["fail"] == 0 else "fail",
        "store_id": store_id,
        "checks": checks,
        "check_counts": counts,
        "store_selection": store_summary,
        "subset_selection": {
            "rule": subset_config["method"],
            "cutoff_day": int(subset_config["volume_cutoff_day"]),
            "top_n_per_department": int(subset_config["top_n_per_department"]),
            "series_count": len(ml_series),
            "per_department": {str(k): int(v) for k, v in per_department.items()},
            "volume_tiers": {str(k): int(v) for k, v in tier_counts.items()},
            "intermittency": {str(k): int(v) for k, v in intermittency_counts.items()},
            "selection_elapsed_seconds": round(selection_elapsed, 4),
            "uses_validation_or_holdout_outcomes": False,
        },
        "processed_files": processed_files,
        "timings_seconds": {
            "store_metadata_selection": round(selection_start - store_start, 4),
            "selection": round(selection_elapsed, 4),
            "total": round(elapsed, 4),
        },
        "peak_memory_bytes": peak_memory_bytes(),
        "peak_memory_mib": round(peak_memory_bytes() / (1024 * 1024), 2),
    }
    write_json(metrics_dir / "data_validation.json", report)
    manifest = {
        "store_id": store_id,
        "raw_files": config["expected_raw_files"],
        "processed_files": processed_files,
        "subset_rule": subset_config,
        "checks_status": counts,
        "peak_memory_bytes": peak_memory_bytes(),
        "total_elapsed_seconds": round(elapsed, 4),
    }
    write_json(processed_dir / "manifest.json", manifest)
    if counts["fail"] != 0:
        failures = [check["name"] for check in checks if check["status"] == "fail"]
        raise RuntimeError(f"data validation failed: {failures}")
    return report


if __name__ == "__main__":
    summary = run_data_pipeline()
    print(
        f"store={summary['store_id']} checks={summary['check_counts']} "
        f"files={len(summary['processed_files'])} total_s={summary['timings_seconds']['total']}"
    )
