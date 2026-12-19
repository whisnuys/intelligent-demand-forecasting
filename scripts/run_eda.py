"""Run EDA-001 reproducibly and write figures and summaries."""

from demand_forecasting.eda import run_eda

if __name__ == "__main__":
    result = run_eda()
    print(
        f"series={result['scope']['series']} days={result['analysis_window']['days']} "
        f"figures={len(result['figures'])} zero_share={result['cells']['zero_share']:.4f}"
    )
