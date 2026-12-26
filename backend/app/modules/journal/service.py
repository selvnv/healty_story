from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.auth.models import User
from app.modules.journal.models import DailyEntry
from app.modules.journal.schemas import JournalEntryUpsert


def local_date_for_user(user: User, now: datetime | None = None) -> date:
    """Return the calendar date in the user's configured IANA timezone."""
    instant = now or datetime.now(UTC)
    if instant.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    return instant.astimezone(ZoneInfo(user.timezone)).date()


def get_entry(db: Session, user: User, entry_date: date) -> DailyEntry | None:
    return db.scalar(
        select(DailyEntry).where(
            DailyEntry.user_id == user.id,
            DailyEntry.entry_date == entry_date,
        )
    )


def list_entries(
    db: Session,
    user: User,
    *,
    date_from: date | None,
    date_to: date | None,
    limit: int,
) -> list[DailyEntry]:
    statement = select(DailyEntry).where(DailyEntry.user_id == user.id)
    if date_from is not None:
        statement = statement.where(DailyEntry.entry_date >= date_from)
    if date_to is not None:
        statement = statement.where(DailyEntry.entry_date <= date_to)
    statement = statement.order_by(DailyEntry.entry_date.desc()).limit(limit)
    return list(db.scalars(statement).all())


def save_entry(
    db: Session,
    user: User,
    entry_date: date,
    payload: JournalEntryUpsert,
) -> DailyEntry:
    entry = get_entry(db, user, entry_date)
    if entry is None:
        entry = DailyEntry(
            user_id=user.id,
            entry_date=entry_date,
            mood=payload.mood,
            physical_state=payload.physical_state,
            comment=payload.comment,
        )
        db.add(entry)
        try:
            db.commit()
            db.refresh(entry)
            return entry
        except IntegrityError:
            # Two tabs may save the same date concurrently. The unique constraint
            # guarantees one row; re-read it and apply the last submitted values.
            db.rollback()
            entry = get_entry(db, user, entry_date)
            if entry is None:
                raise

    entry.mood = payload.mood
    entry.physical_state = payload.physical_state
    entry.comment = payload.comment
    db.commit()
    db.refresh(entry)
    return entry
