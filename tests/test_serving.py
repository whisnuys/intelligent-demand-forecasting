import json
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from demand_forecasting.serving.app import create_app


@pytest.fixture
def bundle_path(tmp_path: Path) -> Path:
    origin = date(2016, 5, 22)
    bundle = {
        "schema_version": 1,
        "model": {
            "name": "test_model",
            "version": "fixture-1",
            "origin": origin.isoformat(),
            "generated_at": "2026-12-19T00:00:00Z",
        },
        "metrics": [{"model": "test_model", "horizon": 7, "wape": 0.34}],
        "series": [
            {
                "store_id": "CA_1",
                "item_id": "FOODS_1_001",
                "history": [
                    {"date": (origin + timedelta(days=offset)).isoformat(), "units": 2}
                    for offset in range(-55, 1)
                ],
                "forecast": [
                    {"date": (origin + timedelta(days=offset)).isoformat(), "units": 0.5}
                    for offset in range(1, 29)
                ],
            },
        ],
    }
    data = json.dumps(bundle).encode()
    path = tmp_path / "bundle.json"
    path.write_bytes(data)
    path.with_suffix(".sha256").write_text(sha256(data).hexdigest() + "\n")
    return path


def test_catalogue_and_forecast_match_artifact(bundle_path: Path) -> None:
    with TestClient(create_app(bundle_path)) as client:
        assert client.get("/health").json() == {"status": "ready"}
        catalogue = client.get("/model").json()
        assert catalogue["stores"] == [{"store_id": "CA_1", "item_ids": ["FOODS_1_001"]}]
        assert catalogue["metrics"][0]["wape"] == 0.34

        for horizon in (7, 14, 28):
            response = client.post(
                "/forecast",
                json={"store_id": "CA_1", "item_ids": ["FOODS_1_001"], "horizon": horizon},
            )
            assert response.status_code == 200
            result = response.json()
            assert result["model"]["version"] == "fixture-1"
            expected = json.loads(bundle_path.read_bytes())["series"][0]
            assert result["series"][0]["forecast"] == expected["forecast"][:horizon]
            assert result["series"][0]["history"] == expected["history"]


@pytest.mark.parametrize(
    ("store", "items", "horizon", "status"),
    [
        ("CA_3", ["FOODS_1_001"], 7, 404),
        ("CA_1", ["FOODS_1_002"], 7, 404),
        ("CA_1", ["FOODS_1_001", "FOODS_1_001"], 7, 422),
        ("CA_1", ["FOODS_1_001"], 30, 422),
        ("CA_1", ["FOODS_1_001"], "7", 422),
        ("CA_1", [], 7, 422),
    ],
)
def test_rejects_invalid_requests(
    bundle_path: Path, store: str, items: list[str], horizon: int | str, status: int
) -> None:
    with TestClient(create_app(bundle_path)) as client:
        response = client.post(
            "/forecast", json={"store_id": store, "item_ids": items, "horizon": horizon}
        )
    assert response.status_code == status


def test_missing_and_corrupt_bundle_return_unavailable(bundle_path: Path) -> None:
    bundle_path.write_text("{}")
    for path in (bundle_path, bundle_path.with_name("missing.json")):
        with TestClient(create_app(path)) as client:
            assert client.get("/health").json() == {"status": "unavailable"}
            response = client.get("/model")
            assert response.status_code == 503
            assert response.json() == {"detail": {"code": "forecast_unavailable"}}


def test_rejects_checksummed_bundle_with_wrong_forecast_dates(bundle_path: Path) -> None:
    bundle = json.loads(bundle_path.read_bytes())
    bundle["series"][0]["forecast"][0]["date"] = bundle["model"]["origin"]
    data = json.dumps(bundle).encode()
    bundle_path.write_bytes(data)
    bundle_path.with_suffix(".sha256").write_text(sha256(data).hexdigest())
    with TestClient(create_app(bundle_path)) as client:
        assert client.get("/model").status_code == 503
