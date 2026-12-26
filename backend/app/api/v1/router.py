from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.modules.auth.router import router as auth_router
from app.modules.profile.router import router as profile_router
from app.modules.weight.router import router as weight_router
from app.modules.journal.router import router as journal_router
from app.modules.analytics.router import router as analytics_router
from app.modules.ai_reports.router import router as ai_reports_router

api_router = APIRouter()
api_router.include_router(health_router, prefix="/health")
api_router.include_router(auth_router, prefix="/auth")
api_router.include_router(profile_router, prefix="/profile")
api_router.include_router(weight_router, prefix="/weight")
api_router.include_router(journal_router, prefix="/journal")
api_router.include_router(analytics_router, prefix="/analytics")
api_router.include_router(ai_reports_router, prefix="/reports")
