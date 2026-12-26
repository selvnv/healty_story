import uuid
from collections import defaultdict
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.ai_reports.models import AIReport
from app.modules.ai_reports.schemas import ReportContent
from app.modules.analytics.service import get_entries_in_period
from app.modules.auth.models import User
from app.modules.journal.models import DailyEntry


MAX_FULL_DETAIL_ENTRIES = 90
MAX_SAMPLED_COMMENTS = 60


def _entry_payload(entry: DailyEntry) -> dict[str, Any]:
    comment = entry.comment or ""
    max_chars = settings.ai_max_comment_chars
    return {
        "date": entry.entry_date.isoformat(),
        "mood": entry.mood,
        "physical_state": entry.physical_state,
        "comment": comment[:max_chars] if comment else None,
        "comment_truncated": len(comment) > max_chars,
    }


def _monthly_summary(entries: list[DailyEntry]) -> list[dict[str, Any]]:
    groups: dict[str, list[DailyEntry]] = defaultdict(list)
    for entry in entries:
        groups[entry.entry_date.strftime("%Y-%m")].append(entry)

    result: list[dict[str, Any]] = []
    for month in sorted(groups):
        month_entries = groups[month]
        mood_counts = [sum(item.mood == rating for item in month_entries) for rating in range(1, 5)]
        physical_counts = [
            sum(item.physical_state == rating for item in month_entries) for rating in range(1, 5)
        ]
        result.append(
            {
                "month": month,
                "entries_count": len(month_entries),
                "mood_average": round(sum(item.mood for item in month_entries) / len(month_entries), 2),
                "physical_state_average": round(
                    sum(item.physical_state for item in month_entries) / len(month_entries), 2
                ),
                "mood_distribution_1_to_4": mood_counts,
                "physical_state_distribution_1_to_4": physical_counts,
            }
        )
    return result


def _sample_comments(entries: list[DailyEntry]) -> list[dict[str, Any]]:
    commented = [entry for entry in entries if entry.comment and entry.comment.strip()]
    if len(commented) <= MAX_SAMPLED_COMMENTS:
        selected = commented
    else:
        # Evenly distribute samples across the whole period instead of taking only recent notes.
        last_index = len(commented) - 1
        indexes = sorted(
            {round(index * last_index / (MAX_SAMPLED_COMMENTS - 1)) for index in range(MAX_SAMPLED_COMMENTS)}
        )
        selected = [commented[index] for index in indexes]
    return [_entry_payload(entry) for entry in selected]


def build_ai_input(
    entries: list[DailyEntry], *, period_start: date, period_end: date
) -> dict[str, Any]:
    if not entries:
        raise ValueError("За выбранный период нет сохранённых записей")

    mood_average = round(sum(item.mood for item in entries) / len(entries), 2)
    physical_average = round(sum(item.physical_state for item in entries) / len(entries), 2)
    base: dict[str, Any] = {
        "period": {
            "from": period_start.isoformat(),
            "to": period_end.isoformat(),
            "date_basis": "локальная календарная дата пользователя",
        },
        "rating_scale": {
            "mood": {"1": "Очень плохо", "2": "Скорее плохо", "3": "Хорошо", "4": "Отлично"},
            "physical_state": {"1": "Очень плохо", "2": "Скорее плохо", "3": "Хорошо", "4": "Отлично"},
        },
        "entries_count": len(entries),
        "overall": {
            "mood_average": mood_average,
            "physical_state_average": physical_average,
            "mood_distribution_1_to_4": [
                sum(item.mood == rating for item in entries) for rating in range(1, 5)
            ],
            "physical_state_distribution_1_to_4": [
                sum(item.physical_state == rating for item in entries) for rating in range(1, 5)
            ],
        },
    }

    if len(entries) <= MAX_FULL_DETAIL_ENTRIES:
        base["detail_level"] = "daily_entries"
        base["daily_entries"] = [_entry_payload(entry) for entry in entries]
        base["notes_sampling"] = "Все записи периода; длинные комментарии могут быть сокращены."
    else:
        base["detail_level"] = "monthly_aggregates_and_sampled_comments"
        base["monthly_summary"] = _monthly_summary(entries)
        base["sampled_comments"] = _sample_comments(entries)
        base["notes_sampling"] = (
            "Из-за большого объёма истории переданы помесячные агрегаты по всем записям "
            "и равномерная выборка комментариев по всему периоду. Выборка комментариев "
            "не является полным набором заметок."
        )
    return base


def create_report(
    db: Session,
    user_id: uuid.UUID,
    *,
    period_start: date,
    period_end: date,
    entries: list[DailyEntry],
    content: ReportContent,
    model: str,
    prompt_version: str,
) -> AIReport:
    report = AIReport(
        user_id=user_id,
        period_start=period_start,
        period_end=period_end,
        entries_count=len(entries),
        model=model,
        prompt_version=prompt_version,
        content=content.model_dump(mode="json"),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def list_reports(db: Session, user: User, *, limit: int = 20) -> list[AIReport]:
    statement = (
        select(AIReport)
        .where(AIReport.user_id == user.id)
        .order_by(AIReport.created_at.desc())
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def get_report(db: Session, user: User, report_id: uuid.UUID) -> AIReport | None:
    return db.scalar(
        select(AIReport).where(AIReport.id == report_id, AIReport.user_id == user.id)
    )


def delete_report(db: Session, report: AIReport) -> None:
    db.delete(report)
    db.commit()
