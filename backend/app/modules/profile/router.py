from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user, require_csrf
from app.modules.auth.models import User
from app.modules.profile.schemas import ProfileRead, ProfileUpdate
from app.modules.profile.service import get_or_create_profile

router = APIRouter(tags=["profile"])


@router.get("", response_model=ProfileRead)
def read_profile(
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProfileRead:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    profile = get_or_create_profile(db, user)
    return ProfileRead(
        gender=profile.gender,
        birth_date=profile.birth_date,
        health_conditions=profile.health_conditions,
        timezone=user.timezone,
        updated_at=profile.updated_at,
    )


@router.put("", response_model=ProfileRead, dependencies=[Depends(require_csrf)])
def update_profile(
    payload: ProfileUpdate,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProfileRead:
    profile = get_or_create_profile(db, user)
    profile.gender = payload.gender
    profile.birth_date = payload.birth_date
    profile.health_conditions = payload.health_conditions
    user.timezone = payload.timezone
    db.commit()
    db.refresh(profile)
    db.refresh(user)
    response.headers["Cache-Control"] = "no-store"
    return ProfileRead(
        gender=profile.gender,
        birth_date=profile.birth_date,
        health_conditions=profile.health_conditions,
        timezone=user.timezone,
        updated_at=profile.updated_at,
    )
