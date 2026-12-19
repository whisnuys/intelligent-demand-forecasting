"""Exploratory analysis of the selected store using pre-holdout labelled days only."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from demand_forecasting.config import load_config, project_root
from demand_forecasting.data.access import (
    load_calendar_processed,
    load_prices_processed,
    load_sales_matrix,
    load_series_processed,
    processed_paths,
)
from demand_forecasting.evaluation.backtest import volume_segments_for_all_series
from demand_forecasting.evaluation.reporting import records_for_json
from demand_forecasting.io import write_json

WEEKDAY_ORDER = ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
MONTH_ORDER = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def _save(fig: Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=130, metadata={"Software": "matplotlib"})
    plt.close(fig)


def run_eda(root: Path | None = None) -> dict[str, Any]:
    """Compute EDA facts and write figures plus JSON/CSV summaries."""
    base = root if root is not None else project_root()
    paths = processed_paths(base)
    data_config = load_config("data", base)
    backtest_config = load_config("backtest", base)
    figures_dir = base / "reports" / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    analysis_end = int(backtest_config["holdout"]["origin_day"])
    cutoff_day = int(data_config["first_validation_origin_day"])
    store_id = str(data_config["store_id"])

    sales = load_sales_matrix(base, max_day=analysis_end)
    values = sales.to_numpy(dtype=np.float32)
    calendar = load_calendar_processed(base)
    series = load_series_processed(base)
    prices = load_prices_processed(base)
    segments = volume_segments_for_all_series(sales.loc[:, :cutoff_day], series, cutoff_day)
    segment_lookup = segments.set_index("series_id")

    days = np.arange(1, analysis_end + 1)
    dates = pd.to_datetime(calendar.loc[days, "date"].to_numpy())
    day_frame = pd.DataFrame({"day_index": days, "date": dates})
    day_frame["units"] = values.sum(axis=0).astype(np.float64)
    day_frame["weekday"] = calendar.loc[days, "weekday"].astype(str).to_numpy()
    day_frame["month"] = dates.month.to_numpy()
    day_frame["year"] = dates.year.to_numpy()
    day_frame["is_event"] = calendar.loc[days, "event_name_1"].astype(str).ne("").to_numpy()
    day_frame["snap_ca"] = calendar.loc[days, "snap_CA"].astype(int).to_numpy()

    cells = values.astype(np.float64)
    zero_cells = int(np.count_nonzero(cells == 0))
    total_cells = int(cells.size)
    cell_mean = float(cells.mean())
    cell_std = float(cells.std(ddof=1))
    positive_cells = cells[cells > 0]
    cell_quantiles = {
        f"q{int(q * 100):02d}": float(np.quantile(cells, q))
        for q in (0.5, 0.75, 0.9, 0.95, 0.99, 1.0)
    }
    series_zero_share = (cells == 0).mean(axis=1)
    series_total = cells.sum(axis=1)
    sorted_series_total = np.sort(series_total)[::-1]
    top_10pct_count = max(1, int(round(len(series_total) * 0.10)))
    top_20pct_count = max(1, int(round(len(series_total) * 0.20)))
    overall_series_total = float(series_total.sum())
    pareto = {
        "top_10pct_item_count": top_10pct_count,
        "top_10pct_unit_share": float(
            sorted_series_total[:top_10pct_count].sum() / overall_series_total
        ),
        "top_20pct_item_count": top_20pct_count,
        "top_20pct_unit_share": float(
            sorted_series_total[:top_20pct_count].sum() / overall_series_total
        ),
        "top_1pct_item_count": max(1, int(round(len(series_total) * 0.01))),
        "top_1pct_unit_share": float(
            sorted_series_total[: max(1, int(round(len(series_total) * 0.01)))].sum()
            / overall_series_total
        ),
    }

    weekday_summary: list[dict[str, Any]] = []
    for weekday in WEEKDAY_ORDER:
        mask = day_frame["weekday"] == weekday
        cell_mask = calendar.loc[days, "weekday"].astype(str).eq(weekday).to_numpy()
        weekday_summary.append(
            {
                "weekday": weekday,
                "days": int(mask.sum()),
                "mean_total_units_per_day": float(day_frame.loc[mask, "units"].mean()),
                "mean_units_per_cell": float(cells[:, cell_mask].mean()),
                "zero_share": float((cells[:, cell_mask] == 0).mean()),
            }
        )
    weekday_frame = pd.DataFrame(weekday_summary)
    weekday_frame.to_csv(paths["metrics"] / "eda_weekday_summary.csv", index=False)

    month_frame = (
        day_frame.assign(month_name=dates.month.map(lambda month: MONTH_ORDER[int(month) - 1]))
        .groupby("month_name", sort=False)["units"]
        .agg(["count", "mean"])
        .reindex(MONTH_ORDER)
        .reset_index()
        .rename(
            columns={"month_name": "month", "count": "days", "mean": "mean_total_units_per_day"}
        )
    )
    month_frame["month_number"] = np.arange(1, len(month_frame) + 1)
    month_frame.to_csv(paths["metrics"] / "eda_month_summary.csv", index=False)

    annual_frame = (
        day_frame.groupby("year", sort=True)["units"]
        .agg(["count", "sum", "mean"])
        .reset_index()
        .rename(columns={"count": "days", "sum": "total_units", "mean": "mean_total_units_per_day"})
    )
    annual_frame.to_csv(paths["metrics"] / "eda_annual_summary.csv", index=False)

    event_summary = {
        "non_event_days": int((~day_frame["is_event"]).sum()),
        "event_days": int(day_frame["is_event"].sum()),
        "mean_total_units_non_event": float(day_frame.loc[~day_frame["is_event"], "units"].mean()),
        "mean_total_units_event": float(day_frame.loc[day_frame["is_event"], "units"].mean()),
        "non_snap_days": int((day_frame["snap_ca"] == 0).sum()),
        "snap_days": int((day_frame["snap_ca"] == 1).sum()),
        "mean_total_units_non_snap": float(
            day_frame.loc[day_frame["snap_ca"] == 0, "units"].mean()
        ),
        "mean_total_units_snap": float(day_frame.loc[day_frame["snap_ca"] == 1, "units"].mean()),
    }

    dept_map = series.set_index("series_id")["dept_id"]
    cat_map = series.set_index("series_id")["cat_id"]
    series_observation = pd.DataFrame(
        {
            "series_id": sales.index.to_numpy(dtype=np.int64),
            "total_units": series_total,
            "zero_share": series_zero_share,
            "dept_id": dept_map.loc[sales.index].to_numpy(),
            "cat_id": cat_map.loc[sales.index].to_numpy(),
        }
    )
    series_observation["volume_tier"] = segment_lookup.loc[
        series_observation["series_id"], "volume_tier"
    ].to_numpy()
    series_observation["intermittency_segment"] = segment_lookup.loc[
        series_observation["series_id"], "intermittency_segment"
    ].to_numpy()
    segment_frame = (
        series_observation.groupby(["volume_tier", "intermittency_segment"], sort=True)
        .agg(
            series=("series_id", "size"),
            total_units=("total_units", "sum"),
            mean_units_per_series_day=(
                "total_units",
                lambda values: float(values.mean() / analysis_end),
            ),
            mean_series_zero_share=("zero_share", "mean"),
        )
        .reset_index()
        .sort_values(["volume_tier", "intermittency_segment"])
    )
    segment_frame.to_csv(paths["metrics"] / "eda_segment_summary.csv", index=False)

    category_frame = (
        series_observation.groupby("cat_id", sort=True)
        .agg(series=("series_id", "size"), total_units=("total_units", "sum"))
        .reset_index()
    )
    category_frame["unit_share"] = (
        category_frame["total_units"] / category_frame["total_units"].sum()
    )
    department_frame = (
        series_observation.groupby("dept_id", sort=True)
        .agg(series=("series_id", "size"), total_units=("total_units", "sum"))
        .reset_index()
    )
    department_frame["unit_share"] = (
        department_frame["total_units"] / department_frame["total_units"].sum()
    )
    category_frame.to_csv(paths["metrics"] / "eda_category_summary.csv", index=False)
    department_frame.to_csv(paths["metrics"] / "eda_department_summary.csv", index=False)

    # Price observations: no missing-price imputation and no causal or promotion claim.
    price_matrix = prices.pivot(
        index="series_id", columns="wm_yr_wk", values="sell_price"
    ).sort_index(axis=1)
    price_values = price_matrix.to_numpy(dtype=np.float64)
    previous = price_values[:, :-1]
    following = price_values[:, 1:]
    both = np.isfinite(previous) & np.isfinite(following)
    changes = (following - previous)[both]
    relative_changes = changes / previous[both]
    price_summary = {
        "observed_price_rows": int(len(prices)),
        "price_weeks": int(prices["wm_yr_wk"].nunique()),
        "min_price": float(prices["sell_price"].min()),
        "max_price": float(prices["sell_price"].max()),
        "median_price": float(prices["sell_price"].median()),
        "consecutive_week_pairs_with_both_prices": int(both.sum()),
        "decrease_pairs": int((changes < 0).sum()),
        "increase_pairs": int((changes > 0).sum()),
        "unchanged_pairs": int((changes == 0).sum()),
        "decrease_pair_share": float((changes < 0).mean()) if changes.size else None,
        "increase_pair_share": float((changes > 0).mean()) if changes.size else None,
        "unchanged_pair_share": float((changes == 0).mean()) if changes.size else None,
        "mean_relative_change_on_decrease_pairs": float(
            relative_changes[relative_changes < 0].mean()
        )
        if (relative_changes < 0).any()
        else None,
    }

    summary: dict[str, Any] = {
        "analysis_window": {
            "first_day": 1,
            "last_day": analysis_end,
            "first_date": str(dates.min().date()),
            "last_date": str(dates.max().date()),
            "days": analysis_end,
            "holdout_excluded": True,
            "holdout_start_day": int(backtest_config["holdout"]["start_day"]),
        },
        "scope": {
            "store_id": store_id,
            "series": int(len(sales)),
            "items": int(series["item_id"].nunique()),
            "departments": int(series["dept_id"].nunique()),
            "categories": int(series["cat_id"].nunique()),
        },
        "cells": {
            "count": total_cells,
            "zero_count": zero_cells,
            "zero_share": float(zero_cells / total_cells),
            "positive_count": int(positive_cells.size),
            "mean": cell_mean,
            "std_sample": cell_std,
            "max": float(cells.max()),
            "positive_mean": float(positive_cells.mean()),
            "quantiles_including_zeros": cell_quantiles,
        },
        "series": {
            "zero_share_mean": float(series_zero_share.mean()),
            "zero_share_median": float(np.median(series_zero_share)),
            "zero_share_q10": float(np.quantile(series_zero_share, 0.10)),
            "zero_share_q90": float(np.quantile(series_zero_share, 0.90)),
            "series_with_ge_50pct_zero": int((series_zero_share >= 0.5).sum()),
            "series_with_ge_50pct_zero_share": float((series_zero_share >= 0.5).mean()),
            "series_all_zero": int((series_total == 0).sum()),
            "pareto": pareto,
        },
        "weekday": weekday_summary,
        "month": records_for_json(month_frame),
        "annual": records_for_json(annual_frame),
        "events_and_snap_observational": event_summary,
        "category": records_for_json(category_frame),
        "department": records_for_json(department_frame),
        "segments": records_for_json(segment_frame),
        "prices": price_summary,
        "figures": [],
    }

    # Figure 1: daily total units with 28-day rolling mean.
    rolling = pd.Series(day_frame["units"].to_numpy()).rolling(28, min_periods=1).mean().to_numpy()
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.plot(
        dates,
        day_frame["units"].to_numpy(),
        color="#4C78A8",
        linewidth=0.5,
        alpha=0.45,
        label="Daily units",
    )
    ax.plot(dates, rolling, color="#E45756", linewidth=1.6, label="28-day trailing mean")
    ax.set_title(f"M5 {store_id}: daily units in labelled history before holdout")
    ax.set_xlabel("Date")
    ax.set_ylabel("Units sold across 3,049 series")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.25)
    fig.autofmt_xdate()
    _save(fig, figures_dir / "eda_daily_units.png")
    summary["figures"].append("eda_daily_units.png")

    # Figure 2: distribution of daily sales per series.
    fig, ax = plt.subplots(figsize=(8, 4.2))
    histogram_bins = [float(value) for value in range(31)]
    ax.hist(
        cells.reshape(-1),
        bins=histogram_bins,
        color="#4C78A8",
        edgecolor="white",
    )
    ax.set_yscale("log")
    ax.set_title(
        f"Daily sales per series: {zero_cells / total_cells:.1%} are zero (log frequency axis)"
    )
    ax.set_xlabel("Units sold in one series-day (display clipped near 30)")
    ax.set_ylabel("Cell count (log scale)")
    ax.grid(axis="y", alpha=0.25)
    _save(fig, figures_dir / "eda_sales_distribution.png")
    summary["figures"].append("eda_sales_distribution.png")

    # Figure 3: weekday profile.
    fig, ax = plt.subplots(figsize=(9, 4.2))
    bars = ax.bar(
        weekday_frame["weekday"],
        weekday_frame["mean_total_units_per_day"],
        color=[
            "#4C78A8" if value >= weekday_frame["mean_total_units_per_day"].median() else "#A0CBE8"
            for value in weekday_frame["mean_total_units_per_day"]
        ],
    )
    ax.set_title(f"M5 {store_id}: mean daily units by weekday (d_1-d_{analysis_end})")
    ax.set_xlabel("Weekday")
    ax.set_ylabel("Mean units per day")
    ax.grid(axis="y", alpha=0.25)
    ax.bar_label(
        bars,
        fmt="%.0f",
        labels=[f"{v:.0f}" for v in weekday_frame["mean_total_units_per_day"]],
        fontsize=8,
        padding=2,
    )
    _save(fig, figures_dir / "eda_weekday_profile.png")
    summary["figures"].append("eda_weekday_profile.png")

    # Figure 4: monthly seasonality.
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.bar(month_frame["month"], month_frame["mean_total_units_per_day"], color="#54A24B")
    ax.set_title(f"M5 {store_id}: mean daily units by calendar month, pooled years")
    ax.set_xlabel("Calendar month")
    ax.set_ylabel("Mean units per day")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.25)
    _save(fig, figures_dir / "eda_monthly_seasonality.png")
    summary["figures"].append("eda_monthly_seasonality.png")

    # Figure 5: zero share by pre-validation volume tier and intermittency.
    fig, ax = plt.subplots(figsize=(9, 4.2))
    zero_by_tier = (
        series_observation.groupby("volume_tier", sort=False)["zero_share"]
        .mean()
        .reindex(["high", "medium", "low"])
    )
    ax.bar(zero_by_tier.index, zero_by_tier.to_numpy(), color=["#4C78A8", "#72B7B2", "#F58518"])
    ax.set_ylim(0, 1)
    ax.set_title(f"M5 {store_id}: mean series zero-share by pre-validation volume tier")
    ax.set_xlabel("Volume tier (fixed using d_1-d_{cutoff_day})")
    ax.set_ylabel("Mean share of zero sales days (d_1-d_1913)")
    for index, value in enumerate(zero_by_tier.to_numpy()):
        ax.text(index, value + 0.02, f"{value:.1%}", ha="center", fontsize=9)
    ax.grid(axis="y", alpha=0.25)
    _save(fig, figures_dir / "eda_zero_share_by_volume_tier.png")
    summary["figures"].append("eda_zero_share_by_volume_tier.png")

    # Figure 6: per-series zero-share distribution.
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.hist(series_zero_share, bins=30, color="#B279A2", edgecolor="white")
    ax.axvline(0.5, color="#E45756", linestyle="--", linewidth=1.2, label="50% zero threshold")
    ax.set_title(f"M5 {store_id}: distribution of per-series zero-sales share")
    ax.set_xlabel("Share of days with zero sales (d_1-d_1913)")
    ax.set_ylabel("Number of series")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.25)
    _save(fig, figures_dir / "eda_series_zero_distribution.png")
    summary["figures"].append("eda_series_zero_distribution.png")

    # Figure 7: category mix.
    fig, ax = plt.subplots(figsize=(8, 4.2))
    cat_sorted = category_frame.sort_values("total_units", ascending=False)
    bars = ax.bar(cat_sorted["cat_id"], cat_sorted["total_units"] / 1_000_000, color="#4C78A8")
    ax.set_title(f"M5 {store_id}: unit share by category")
    ax.set_xlabel("Category")
    ax.set_ylabel("Total units (millions)")
    ax.bar_label(
        bars, labels=[f"{value:.1%}" for value in cat_sorted["unit_share"]], fontsize=9, padding=2
    )
    ax.grid(axis="y", alpha=0.25)
    _save(fig, figures_dir / "eda_category_mix.png")
    summary["figures"].append("eda_category_mix.png")

    # Figure 8: week-over-week observed price changes.
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    categories = ["decreased", "unchanged", "increased"]
    shares = [
        price_summary["decrease_pair_share"] or 0.0,
        price_summary["unchanged_pair_share"] or 0.0,
        price_summary["increase_pair_share"] or 0.0,
    ]
    bars = ax.bar(categories, shares, color=["#E45756", "#BAB0AC", "#54A24B"])
    ax.set_ylim(0, 1.05)
    ax.set_title("M5 CA_1 observed week-to-week prices: share of comparable week pairs")
    ax.set_ylabel("Share of consecutive week pairs")
    ax.bar_label(bars, labels=[f"{share:.1%}" for share in shares], fontsize=9, padding=2)
    ax.grid(axis="y", alpha=0.25)
    _save(fig, figures_dir / "eda_price_changes.png")
    summary["figures"].append("eda_price_changes.png")

    summary["metrics_file"] = "reports/metrics/eda_summary.json"
    write_json(paths["metrics"] / "eda_summary.json", summary)
    return summary


if __name__ == "__main__":
    report = run_eda()
    print(
        f"series={report['scope']['series']} days={report['analysis_window']['days']} "
        f"zero_share={report['cells']['zero_share']:.4f} figures={len(report['figures'])}"
    )
