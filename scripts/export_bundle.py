"""Run API-001 final refit and atomic MVP bundle export."""

from demand_forecasting.training.artifacts import export_mvp_bundle

if __name__ == "__main__":
    result = export_mvp_bundle()
    print(result["bundle_sha256"], result["bundle_bytes"])
