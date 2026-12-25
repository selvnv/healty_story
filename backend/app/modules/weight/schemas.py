from datetime import datetime
from decimal import Decimal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


class WeightCreate(BaseModel):
    weight_kg: Decimal = Field(gt=0, le=500, max_digits=5, decimal_places=2)
    measured_at: datetime | None = None

    @field_validator("measured_at")
    @classmethod
    def measured_at_must_include_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.utcoffset() is None:
            raise ValueError("Дата и время измерения должны содержать часовой пояс")
        return value


class WeightRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    weight_kg: Decimal
    measured_at: datetime
