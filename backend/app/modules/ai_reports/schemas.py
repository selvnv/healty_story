import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ReportGenerateRequest(BaseModel):
    preset: Literal["7d", "30d", "90d", "all", "custom"] = "30d"
    date_from: date | None = None
    date_to: date | None = None
    consent: bool = False


class ReportObservation(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=700)


class ReportContent(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    overall_summary: str = Field(min_length=1, max_length=2200)
    observations: list[ReportObservation] = Field(default_factory=list, max_length=6)
    watch_points: list[str] = Field(default_factory=list, max_length=6)
    specialist_discussion: list[str] = Field(default_factory=list, max_length=4)
    limitations: str = Field(min_length=1, max_length=1400)

    @field_validator("watch_points", "specialist_discussion")
    @classmethod
    def limit_list_item_lengths(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]
        if any(not value or len(value) > 700 for value in cleaned):
            raise ValueError("Report list items must contain 1–700 characters")
        return cleaned


class AIStatusRead(BaseModel):
    configured: bool
    model: str | None = None
    prompt_version: str


class AIReportListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    period_start: date
    period_end: date
    entries_count: int
    model: str
    created_at: datetime


class AIReportRead(AIReportListItem):
    content: ReportContent
    prompt_version: str

