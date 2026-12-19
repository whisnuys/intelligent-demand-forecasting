"""Run BASE-001 and EVAL-001 validation baselines on the full store and ML subset."""

from demand_forecasting.training.baseline_experiment import run_baselines

if __name__ == "__main__":
    result = run_baselines()
    print(result["timings_seconds"])
    for row in result["ml_subset_overall"]:
        if int(row["horizon"]) == 28:
            print(str(row["model"]), f"wape={float(row['wape']):.4f}")
