from dataclasses import dataclass
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import AwareDatetime, BaseModel, Field, StringConstraints, model_validator

type Horizon = Literal[7, 14, 28]
type SeriesId = Annotated[
    str, StringConstraints(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_\-]+$")
]
type Label = Annotated[str, StringConstraints(min_length=1, max_length=128)]
type Units = Annotated[float, Field(ge=0, allow_inf_nan=False, strict=True)]


class ModelInfo(BaseModel):
    name: Label
    version: Label
    origin: date
    generated_at: AwareDatetime


class ValidationScore(BaseModel):
    model: Label
    horizon: Horizon
    wape: Units | None


class HistoryPoint(BaseModel):
    date: date
    units: Annotated[int, Field(ge=0, strict=True)]


class ForecastPoint(BaseModel):
    date: date
    units: Units


class Series(BaseModel):
    store_id: SeriesId
    item_id: SeriesId
    history: Annotated[list[HistoryPoint], Field(min_length=56, max_length=56)]
    forecast: Annotated[list[ForecastPoint], Field(min_length=28, max_length=28)]


class Bundle(BaseModel):
    schema_version: Literal[1]
    model: ModelInfo
    metrics: list[ValidationScore]
    series: Annotated[list[Series], Field(min_length=1)]

    @model_validator(mode="after")
    def check_series(self) -> Self:
        pairs = {(series.store_id, series.item_id) for series in self.series}
        if len(pairs) != len(self.series):
            raise ValueError("Duplicate store and item")
        origin = self.model.origin
        history_days = [origin + timedelta(days=offset) for offset in range(-55, 1)]
        forecast_days = [origin + timedelta(days=offset) for offset in range(1, 29)]
        for series in self.series:
            if [point.date for point in series.history] != history_days:
                raise ValueError("History must cover 56 consecutive days through the origin")
            if [point.date for point in series.forecast] != forecast_days:
                raise ValueError("Forecast must cover 28 consecutive days after the origin")
        score_keys = {(score.model, score.horizon) for score in self.metrics}
        if len(score_keys) != len(self.metrics):
            raise ValueError("Duplicate validation score for model and horizon")
        return self


@dataclass(frozen=True)
class ForecastIndex:
    bundle: Bundle
    stores: dict[str, dict[str, Series]]

    @classmethod
    def load(cls, path: Path) -> Self:
        data = path.read_bytes()
        checksum = path.with_suffix(".sha256").read_text(encoding="ascii").strip()
        if sha256(data).hexdigest() != checksum.lower():
            raise ValueError("Forecast bundle checksum mismatch")
        bundle = Bundle.model_validate_json(data)
        stores: dict[str, dict[str, Series]] = {}
        for series in bundle.series:
            stores.setdefault(series.store_id, {})[series.item_id] = series
        return cls(bundle, stores)
