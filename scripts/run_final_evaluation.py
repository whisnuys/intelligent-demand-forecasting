"""Run EVAL-002 once on the preserved final holdout."""

from demand_forecasting.training.final_evaluation import run_final_evaluation

if __name__ == "__main__":
    result = run_final_evaluation()
    print(result["model"]["name"], result["model"]["version"])
    for row in result["overall_horizon_28"]:
        print(str(row["model"]), f"wape={float(row['wape']):.4f}")
