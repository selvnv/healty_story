import uuid
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.modules.ai_reports import client as ai_client
from app.modules.ai_reports.prompts import PROMPT_VERSION
from app.modules.ai_reports.models import AIReport
from app.modules.ai_reports.schemas import (
    AIReportListItem,
    AIReportRead,
    AIStatusRead,
    ReportGenerateRequest,
)
from app.modules.ai_reports.service import (
    build_ai_input,
    create_report,
    delete_report,
    get_report,
    list_reports,
)
from app.modules.analytics.service import get_entries_in_period, resolve_summary_period
from app.modules.auth.dependencies import get_current_user, require_csrf
from app.modules.auth.models import User

router = APIRouter(tags=["ai-reports"])


def prevent_cache(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


def _resolve_period(
    db: Session,
    user: User,
    *,
    preset: Literal["7d", "30d", "90d", "all", "custom"],
    date_from: date | None,
    date_to: date | None,
) -> tuple[date, date]:
    try:
        return resolve_summary_period(
            db,
            user,
            preset=preset,
            date_from=date_from,
            date_to=date_to,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/status", response_model=AIStatusRead, summary="Check AI report configuration")
def get_ai_status(
    response: Response,
    user: User = Depends(get_current_user),
) -> dict:
    prevent_cache(response)
    return {
        "configured": ai_client.is_ai_configured(),
        "model": settings.ai_model.strip() if ai_client.is_ai_configured() else None,
        "prompt_version": PROMPT_VERSION,
    }


@router.get("", response_model=list[AIReportListItem], summary="List saved AI reports")
def get_reports(
    response: Response,
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list:
    prevent_cache(response)
    return list_reports(db, user, limit=limit)


@router.post(
    "",
    response_model=AIReportRead,
    status_code=status.HTTP_201_CREATED,
    summary="Generate an AI report for a selected period",
)
def generate_ai_report(
    payload: ReportGenerateRequest,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _: None = Depends(require_csrf),
) -> AIReport:
    prevent_cache(response)
    if not payload.consent:
        raise HTTPException(
            status_code=400,
            detail="Подтверди передачу записей выбранного периода во внешний AI API",
        )
    if not ai_client.is_ai_configured():
        raise HTTPException(
            status_code=503,
            detail="AI API не настроен. Добавь AI_API_KEY и AI_MODEL в конфигурацию сервера.",
        )

    period_start, period_end = _resolve_period(
        db,
        user,
        preset=payload.preset,
        date_from=payload.date_from,
        date_to=payload.date_to,
    )
    entries = get_entries_in_period(
        db, user, date_from=period_start, date_to=period_end
    )
    if not entries:
        raise HTTPException(status_code=422, detail="За выбранный период нет сохранённых записей")

    input_payload = build_ai_input(entries, period_start=period_start, period_end=period_end)
    report_user_id = user.id
    # Release the DB transaction/connection while waiting for the external provider.
    # The prepared payload and entry count are already in memory.
    db.rollback()
    try:
        content = ai_client.generate_report(input_payload)
    except ai_client.AIConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ai_client.AITimeoutError as exc:
        raise HTTPException(status_code=504, detail=str(exc)) from exc
    except ai_client.AIProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ai_client.AIResponseError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    report = create_report(
        db,
        report_user_id,
        period_start=period_start,
        period_end=period_end,
        entries=entries,
        content=content,
        model=settings.ai_model.strip(),
        prompt_version=PROMPT_VERSION,
    )
    return report


@router.get("/{report_id}", response_model=AIReportRead, summary="Get a saved AI report")
def get_saved_report(
    report_id: uuid.UUID,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AIReport:
    prevent_cache(response)
    report = get_report(db, user, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Отчёт не найден")
    return report


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a saved AI report")
def remove_saved_report(
    report_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _: None = Depends(require_csrf),
) -> Response:
    report = get_report(db, user, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Отчёт не найден")
    delete_report(db, report)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
