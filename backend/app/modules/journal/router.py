from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user, require_csrf
from app.modules.auth.models import User
from app.modules.journal.schemas import JournalEntryRead, JournalEntryUpsert, TodayEntryRead
from app.modules.journal.service import get_entry, list_entries, local_date_for_user, save_entry

router = APIRouter(tags=["journal"])


def prevent_cache(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


@router.get("/today", response_model=TodayEntryRead, summary="Get today's journal entry")
def get_today_entry(
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> TodayEntryRead:
    prevent_cache(response)
    today = local_date_for_user(user)
    return TodayEntryRead(entry_date=today, entry=get_entry(db, user, today))


@router.get("", response_model=list[JournalEntryRead], summary="List journal entries")
def get_journal_entries(
    response: Response,
    date_from: date | None = Query(default=None, alias="from"),
    date_to: date | None = Query(default=None, alias="to"),
    limit: int = Query(default=60, ge=1, le=366),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[JournalEntryRead]:
    prevent_cache(response)
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="Начало периода позже его окончания")
    return list_entries(db, user, date_from=date_from, date_to=date_to, limit=limit)


@router.get("/{entry_date}", response_model=JournalEntryRead | None, summary="Get an entry for a date")
def get_journal_entry(
    entry_date: date,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> JournalEntryRead | None:
    prevent_cache(response)
    return get_entry(db, user, entry_date)


@router.put(
    "/{entry_date}",
    response_model=JournalEntryRead,
    dependencies=[Depends(require_csrf)],
    summary="Create or update an entry for a date",
)
def put_journal_entry(
    entry_date: date,
    payload: JournalEntryUpsert,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> JournalEntryRead:
    prevent_cache(response)
    if entry_date > local_date_for_user(user):
        raise HTTPException(
            status_code=422,
            detail="Нельзя создавать запись за будущую дату",
        )
    return save_entry(db, user, entry_date, payload)
