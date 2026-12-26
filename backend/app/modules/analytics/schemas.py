from datetime import date

from pydantic import BaseModel, Field


class RatingDistributionItem(BaseModel):
    rating: int = Field(ge=1, le=4)
    label: str
    count: int = Field(ge=0)


class AnalyticsPoint(BaseModel):
    entry_date: date
    mood: int = Field(ge=1, le=4)
    physical_state: int = Field(ge=1, le=4)


class AnalyticsSummaryRead(BaseModel):
    period_start: date
    period_end: date
    timezone: str
    entries_count: int = Field(ge=0)
    mood_average: float | None = None
    physical_state_average: float | None = None
    mood_distribution: list[RatingDistributionItem]
    physical_state_distribution: list[RatingDistributionItem]
    points: list[AnalyticsPoint]
