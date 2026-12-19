# Local forecast API

The FastAPI service binds to loopback on port 8000. The Next.js dashboard forwards only its model
and forecast requests to that local port. The service uses the validated
[forecast bundle](ARTIFACT_FORMAT.md). Restart the service after generating or replacing a bundle.

```sh
.venv/bin/python -m uvicorn demand_forecasting.serving.app:app --host 127.0.0.1 --port 8000
```

The default bundle is `artifacts/mvp/bundle.json` relative to the repository root.
Set `FORECAST_BUNDLE` in the server process to select a different verified bundle.

| Request | Success response |
|---|---|
| `GET /health` | `status` is `ready` or `unavailable`. Use this field for readiness checks. |
| `GET /model` | Model information, supported stores and products, and validation WAPE by method and horizon. |
| `POST /forecast` | Model information and dated history and forecasts for every selected product, in request order. |

The JSON request has `store_id`, `item_ids` (1–100 distinct product IDs), and `horizon` (7, 14, or
28). Choose IDs from `GET /model`. The response includes `store_id`, `horizon`, `model`, and
`series`. Each series has `item_id`, 56 `history` points, and exactly the requested number of
`forecast` points. Both point types have `date` and `units`. Forecast units can be fractional.

Invalid inputs return 422. Unknown stores or products return 404 with `unknown_store` or
`unknown_items` in `detail.code`. A missing, corrupt, or invalid bundle returns 503
`forecast_unavailable` from data endpoints. Local runtime documentation is at `/docs`.
