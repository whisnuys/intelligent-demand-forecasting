"""Apply ML-003 selection criteria using validation metrics only."""

from demand_forecasting.training.model_selection import select_model

if __name__ == "__main__":
    result = select_model()
    print(result["selected"]["model"], result["selected"]["version"])
    print("qualifying", result["qualifying_candidates"])
