from datetime import UTC, datetime
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user, require_csrf
from app.modules.auth.models import User
from app.modules.weight.models import WeightRecord
from app.modules.weight.schemas import WeightCreate, WeightRead

router = APIRouter(tags=["weight"])


@router.get("", response_model=list[WeightRead])
def list_weight_records(
    response: Response,
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[WeightRecord]:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return list(
        db.scalars(
            select(WeightRecord)
            .where(WeightRecord.user_id == user.id)
            .order_by(WeightRecord.measured_at.desc(), WeightRecord.id.desc())
            .limit(limit)
        ).all()
    )


@router.post("", response_model=WeightRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_weight_record(
    payload: WeightCreate,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> WeightRecord:
    record = WeightRecord(
        user_id=user.id,
        weight_kg=payload.weight_kg,
        measured_at=payload.measured_at or datetime.now(UTC),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    response.headers["Cache-Control"] = "no-store"
    return record


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def delete_weight_record(
    record_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    record = db.scalar(
        select(WeightRecord).where(WeightRecord.id == record_id, WeightRecord.user_id == user.id)
    )
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Измерение не найдено")
    db.delete(record)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT, headers={"Cache-Control": "no-store"})
