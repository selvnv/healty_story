from datetime import date, timedelta
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.auth.models import User
from app.modules.journal.models import DailyEntry
from app.modules.journal.service import local_date_for_user


RATING_LABELS: dict[int, str] = {
    1: "Очень плохо",
    2: "Скорее плохо",
    3: "Хорошо",
    4: "Отлично",
}


def get_entries_in_period(
    db: Session,
    user: User,
    *,
    date_from: date,
    date_to: date,
) -> list[DailyEntry]:
    statement = (
        select(DailyEntry)
        .where(
            DailyEntry.user_id == user.id,
            DailyEntry.entry_date >= date_from,
            DailyEntry.entry_date <= date_to,
        )
        .order_by(DailyEntry.entry_date.asc())
    )
    return list(db.scalars(statement).all())


def resolve_summary_period(
    db: Session,
    user: User,
    *,
    preset: str,
    date_from: date | None,
    date_to: date | None,
) -> tuple[date, date]:
    today = local_date_for_user(user)

    if preset == "custom":
        if date_from is None or date_to is None:
            raise ValueError("Для произвольного периода необходимо указать обе даты")
        start, end = date_from, date_to
    elif date_from is not None or date_to is not None:
        raise ValueError("Для фильтра по датам используйте preset=custom")
    elif preset == "all":
        earliest = db.scalar(
            select(func.min(DailyEntry.entry_date)).where(DailyEntry.user_id == user.id)
        )
        start, end = earliest or today, today
    else:
        days = {"7d": 7, "30d": 30, "90d": 90}[preset]
        start, end = today - timedelta(days=days - 1), today

    if start > end:
        raise ValueError("Начало периода позже его окончания")
    if end > today:
        raise ValueError("Конец периода не может быть в будущем")
    return start, end


def build_summary(
    entries: list[DailyEntry],
    *,
    date_from: date,
    date_to: date,
    timezone: str,
) -> dict:
    count = len(entries)

    mood_counts = {rating: 0 for rating in range(1, 5)}
    physical_counts = {rating: 0 for rating in range(1, 5)}
    for entry in entries:
        mood_counts[entry.mood] += 1
        physical_counts[entry.physical_state] += 1

    mood_average = round(sum(item.mood for item in entries) / count, 2) if count else None
    physical_average = (
        round(sum(item.physical_state for item in entries) / count, 2) if count else None
    )

    return {
        "period_start": date_from,
        "period_end": date_to,
        "timezone": timezone,
        "entries_count": count,
        "mood_average": mood_average,
        "physical_state_average": physical_average,
        "mood_distribution": [
            {"rating": rating, "label": RATING_LABELS[rating], "count": mood_counts[rating]}
            for rating in range(1, 5)
        ],
        "physical_state_distribution": [
            {"rating": rating, "label": RATING_LABELS[rating], "count": physical_counts[rating]}
            for rating in range(1, 5)
        ],
        "points": [
            {
                "entry_date": entry.entry_date,
                "mood": entry.mood,
                "physical_state": entry.physical_state,
            }
            for entry in entries
        ],
    }


def resolve_export_period(
    db: Session,
    user: User,
    *,
    date_from: date | None,
    date_to: date | None,
) -> tuple[date, date]:
    today = local_date_for_user(user)
    earliest = db.scalar(
        select(func.min(DailyEntry.entry_date)).where(DailyEntry.user_id == user.id)
    )
    start = date_from or earliest or today
    end = date_to or today
    if start > end:
        raise ValueError("Начало периода позже его окончания")
    if end > today:
        raise ValueError("Конец периода не может быть в будущем")
    return start, end
