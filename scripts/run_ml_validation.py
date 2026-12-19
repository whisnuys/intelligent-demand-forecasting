"""Run ML-002 validation experiments without loading holdout labels."""

from demand_forecasting.training.ml_experiment import run_validation_experiment

if __name__ == "__main__":
    result = run_validation_experiment()
    print("timings", result["timings_seconds"])
    for row in result["overall"]:
        if int(row["horizon"]) == 28:
            print(str(row["model"]), f"wape={float(row['wape']):.4f}")
