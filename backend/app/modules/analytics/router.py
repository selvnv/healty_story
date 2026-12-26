import csv
import io
import json
from datetime import UTC, date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.analytics.schemas import AnalyticsSummaryRead
from app.modules.analytics.service import (
    RATING_LABELS,
    build_summary,
    get_entries_in_period,
    resolve_export_period,
    resolve_summary_period,
)
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User

router = APIRouter(tags=["analytics"])


def prevent_cache(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


def validate_period(callable_, *args, **kwargs) -> tuple[date, date]:
    try:
        return callable_(*args, **kwargs)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def safe_csv_text(value: str | None) -> str:
    """Neutralize spreadsheet formula prefixes in untrusted free text."""
    if value is None:
        return ""
    if value.lstrip(" \t\r\n\ufeff").startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


@router.get("/summary", response_model=AnalyticsSummaryRead, summary="Get journal analytics")
def get_analytics_summary(
    response: Response,
    preset: Literal["7d", "30d", "90d", "all", "custom"] = Query(default="30d"),
    date_from: date | None = Query(default=None, alias="from"),
    date_to: date | None = Query(default=None, alias="to"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    prevent_cache(response)
    start, end = validate_period(
        resolve_summary_period,
        db,
        user,
        preset=preset,
        date_from=date_from,
        date_to=date_to,
    )
    entries = get_entries_in_period(db, user, date_from=start, date_to=end)
    return build_summary(entries, date_from=start, date_to=end, timezone=user.timezone)


@router.get("/export", summary="Export journal entries")
def export_journal_entries(
    response: Response,
    export_format: Literal["csv", "json"] = Query(default="csv", alias="format"),
    date_from: date | None = Query(default=None, alias="from"),
    date_to: date | None = Query(default=None, alias="to"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    prevent_cache(response)
    start, end = validate_period(
        resolve_export_period,
        db,
        user,
        date_from=date_from,
        date_to=date_to,
    )
    entries = get_entries_in_period(db, user, date_from=start, date_to=end)
    filename_base = f"health-tracker-{start.isoformat()}-to-{end.isoformat()}"

    if export_format == "csv":
        output = io.StringIO(newline="")
        writer = csv.writer(output, lineterminator="\r\n")
        writer.writerow(
            [
                "entry_date",
                "mood",
                "mood_label",
                "physical_state",
                "physical_state_label",
                "comment",
                "created_at",
                "updated_at",
            ]
        )
        for entry in entries:
            writer.writerow(
                [
                    entry.entry_date.isoformat(),
                    entry.mood,
                    RATING_LABELS[entry.mood],
                    entry.physical_state,
                    RATING_LABELS[entry.physical_state],
                    safe_csv_text(entry.comment),
                    entry.created_at.isoformat() if entry.created_at else "",
                    entry.updated_at.isoformat() if entry.updated_at else "",
                ]
            )
        content = "\ufeff" + output.getvalue()
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{filename_base}.csv"',
                "Cache-Control": "no-store",
                "Pragma": "no-cache",
            },
        )

    payload = {
        "schema_version": 1,
        "exported_at": datetime.now(UTC).isoformat(),
        "timezone": user.timezone,
        "period": {"from": start.isoformat(), "to": end.isoformat()},
        "entries_count": len(entries),
        "entries": [
            {
                "entry_date": entry.entry_date.isoformat(),
                "mood": entry.mood,
                "mood_label": RATING_LABELS[entry.mood],
                "physical_state": entry.physical_state,
                "physical_state_label": RATING_LABELS[entry.physical_state],
                "comment": entry.comment,
                "created_at": entry.created_at.isoformat() if entry.created_at else None,
                "updated_at": entry.updated_at.isoformat() if entry.updated_at else None,
            }
            for entry in entries
        ],
    }
    return Response(
        content=json.dumps(payload, ensure_ascii=False, indent=2),
        media_type="application/json; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename_base}.json"',
            "Cache-Control": "no-store",
            "Pragma": "no-cache",
        },
    )
