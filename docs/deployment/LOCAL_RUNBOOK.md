# Local MVP runbook

The demo runs with the repository as its working directory. The batch model is already fitted and exported in the implementation workspace. The API binds to port 8000 and the dashboard to port 3000, both on loopback.

## Start and verify

1. Restore Python and dashboard dependencies with the commands in the [README](../../README.md#environment-setup).
2. Check the forecast export: `(cd artifacts/mvp && sed 's/$/  bundle.json/' bundle.sha256 | shasum -a 256 -c)`. The API also validates the digest, schema and date boundaries at startup.
3. Start both processes using the [demo instructions](../../README.md#run-the-local-demo).
4. Request `http://127.0.0.1:8000/health` and check that the response is `{"status":"ready"}`. The endpoint reports the readiness of the loaded bundle.
5. Open the dashboard, choose a product and change the horizon. The history ends on 22 May 2016 and the forecast starts on 23 May. The full horizon ends on 19 June.

API clients can check the supported catalogue and request forecasts using the [API reference](API_CONTRACT.md). Stop each foreground process with Control-C. If the service reports an unavailable forecast, verify the bundle and its sidecar, then restart the API. Keep the working directory at the repository root.

## Rebuild from M5

Use an isolated workspace with the five verified M5 CSV files under `data/raw/m5/`. See [data provenance](../data/M5_PROVENANCE.md) for file names and checksums. Keep that directory read-only. From the repository root, after dependency restore:

```sh
.venv/bin/python scripts/run_data_pipeline.py
.venv/bin/python scripts/run_eda.py
.venv/bin/python scripts/run_baselines.py
.venv/bin/python scripts/run_ml_validation.py
.venv/bin/python scripts/select_model.py
.venv/bin/python scripts/analyze_results.py
```

For the first run in a fresh workspace, run the freeze and final evaluation in that order. A completed workspace already has a freeze and a recorded holdout. Preserve that record and use an isolated copy for a reproduction audit.

```sh
.venv/bin/python scripts/freeze_model.py
.venv/bin/python scripts/run_final_evaluation.py
.venv/bin/python scripts/export_bundle.py
```

The export refits after evaluation through the final labeled date using the frozen model. Regenerating the bundle changes its generation timestamp and checksum. Restart the API to activate the new bundle. The [artifact format](ARTIFACT_FORMAT.md) describes the files to keep together.

## Recovery and release limits

For local rollback, stop the API, select the previous verified bundle and matching checksum with `FORECAST_BUNDLE`, restart, then check readiness, the model version, and a 28-day request. The dashboard proxies those requests to the API on loopback.

The model trains on historical unit sales from one store. M5 offers no labels for the dashboard's forecast dates. Assess realized error only when matching actuals are available. Local forecast exports and data remain outside release artifacts. Public hosting, CI activation, and release of M5-derived files are separate gated work.
