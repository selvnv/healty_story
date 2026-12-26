import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class JournalEntryUpsert(BaseModel):
    mood: int = Field(ge=1, le=4)
    physical_state: int = Field(ge=1, le=4)
    comment: str | None = Field(default=None, max_length=3000)

    @field_validator("comment")
    @classmethod
    def normalize_comment(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class JournalEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    entry_date: date
    mood: int
    physical_state: int
    comment: str | None
    created_at: datetime
    updated_at: datetime


class TodayEntryRead(BaseModel):
    entry_date: date
    entry: JournalEntryRead | None
