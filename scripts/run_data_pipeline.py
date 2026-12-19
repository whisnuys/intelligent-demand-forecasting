"""Run DATA-002 validation and Parquet preprocessing."""

from demand_forecasting.data.preprocess import run_data_pipeline

if __name__ == "__main__":
    report = run_data_pipeline()
    print(
        f"store={report['store_id']} checks={report['check_counts']} "
        f"peak_mib={report['peak_memory_mib']} elapsed_s={report['timings_seconds']['total']}"
    )
