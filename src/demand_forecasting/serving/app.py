import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from demand_forecasting.serving.bundle import (
    ForecastIndex,
    ForecastPoint,
    HistoryPoint,
    Horizon,
    ModelInfo,
    SeriesId,
    ValidationScore,
)

logger = logging.getLogger(__name__)


class ForecastRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    store_id: SeriesId
    item_ids: Annotated[list[SeriesId], Field(min_length=1, max_length=100)]
    horizon: Horizon


class Health(BaseModel):
    status: Literal["ready", "unavailable"]


class Store(BaseModel):
    store_id: SeriesId
    item_ids: list[SeriesId]


class Catalogue(BaseModel):
    model: ModelInfo
    stores: list[Store]
    metrics: list[ValidationScore]


class ItemForecast(BaseModel):
    item_id: SeriesId
    history: list[HistoryPoint]
    forecast: list[ForecastPoint]


class ForecastResponse(BaseModel):
    store_id: SeriesId
    horizon: Horizon
    model: ModelInfo
    series: list[ItemForecast]


def create_app(bundle_path: Path | None = None) -> FastAPI:
    path = bundle_path or Path(os.environ.get("FORECAST_BUNDLE", "artifacts/mvp/bundle.json"))
    index: ForecastIndex | None = None

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        nonlocal index
        try:
            index = ForecastIndex.load(path)
        except (OSError, ValueError) as exc:
            logger.warning("Forecast bundle unavailable (%s)", type(exc).__name__)
        try:
            yield
        finally:
            index = None

    application = FastAPI(
        title="Intelligent Demand Forecasting",
        lifespan=lifespan,
        swagger_ui_parameters={"validatorUrl": None},
    )

    def require_index() -> ForecastIndex:
        if index is None:
            raise HTTPException(status_code=503, detail={"code": "forecast_unavailable"})
        return index

    @application.get("/health")
    def health() -> Health:
        return Health(status="unavailable" if index is None else "ready")

    @application.get("/model")
    def model() -> Catalogue:
        active = require_index()
        return Catalogue(
            model=active.bundle.model,
            stores=[
                Store(store_id=store_id, item_ids=sorted(items))
                for store_id, items in sorted(active.stores.items())
            ],
            metrics=active.bundle.metrics,
        )

    @application.post("/forecast")
    def forecast(query: ForecastRequest) -> ForecastResponse:
        active = require_index()
        items = active.stores.get(query.store_id)
        if items is None:
            raise HTTPException(status_code=404, detail={"code": "unknown_store"})
        if len(set(query.item_ids)) != len(query.item_ids):
            raise HTTPException(status_code=422, detail={"code": "duplicate_item_ids"})

        missing = [item_id for item_id in query.item_ids if item_id not in items]
        if missing:
            raise HTTPException(
                status_code=404, detail={"code": "unknown_items", "item_ids": missing}
            )
        return ForecastResponse(
            store_id=query.store_id,
            horizon=query.horizon,
            model=active.bundle.model,
            series=[
                ItemForecast(
                    item_id=item_id,
                    history=items[item_id].history,
                    forecast=items[item_id].forecast[: query.horizon],
                )
                for item_id in query.item_ids
            ],
        )

    return application


app = create_app()
