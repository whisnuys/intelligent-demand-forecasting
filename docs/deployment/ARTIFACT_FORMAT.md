# Forecast bundle

The batch pipeline exports a versioned serving snapshot to `artifacts/mvp/bundle.json`.
The service loads that snapshot at startup and returns its predictions for supported series.
The batch pipeline owns training, model selection, and forecast generation. The dashboard uses
the historical prediction date shown as the forecast origin.

| Field | Meaning |
|---|---|
| `schema_version` | Integer 1. A consumer may reject unsupported revisions. |
| `model` | Selected model name, unique version, forecast origin date, and timezone-aware generation timestamp. |
| `metrics` | One validation WAPE fraction per model and horizon. Null means the denominator was zero. |
| `series` | One entry per store and product pair, with recorded history and future forecast points. |
| `history` | 56 dated daily unit counts ending at the origin. |
| `forecast` | 28 dated non-negative point predictions starting the day after the origin. |

Dates use ISO calendar dates. The model origin is a date in the dataset and is distinct from the
generation timestamp. A version identifies one immutable snapshot. The checksum file
`bundle.sha256` contains the hexadecimal SHA-256 digest of the exact JSON bytes.

The API verifies the checksum, JSON schema, unique series, dates, non-negative unit values, and
unique model and horizon scores. Produce and verify a bundle before changing the configured
path. Restart the service to activate it. A rollback switches the path to the previous verified
bundle and restarts the service.

Native model and training metadata are separate local artifacts. Keep every generated snapshot,
the trained model, and its source data in Git-ignored local storage.
