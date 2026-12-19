"""Freeze the selected model and its code/config fingerprint before holdout scoring."""

from demand_forecasting.training.freeze import freeze_model

if __name__ == "__main__":
    print(freeze_model())
