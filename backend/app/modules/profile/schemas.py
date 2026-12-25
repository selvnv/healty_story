from datetime import date, datetime, timezone
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator

Gender = Literal["female", "male", "other", "prefer_not_to_say"]


class ProfileUpdate(BaseModel):
    gender: Gender | None = None
    birth_date: date | None = None
    health_conditions: str | None = Field(default=None, max_length=5000)
    timezone: str = Field(min_length=1, max_length=64)

    @field_validator("birth_date")
    @classmethod
    def birth_date_must_not_be_in_future(cls, value: date | None) -> date | None:
        if value is not None and value > datetime.now(timezone.utc).date():
            raise ValueError("Дата рождения не может быть в будущем")
        return value

    @field_validator("health_conditions")
    @classmethod
    def normalize_health_conditions(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError("Укажи существующий часовой пояс IANA, например Europe/Helsinki") from exc
        return value


class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    gender: Gender | None
    birth_date: date | None
    health_conditions: str | None
    timezone: str
    updated_at: datetime
