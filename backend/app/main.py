from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse
from app.api.v1.router import api_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version="0.11.0",
    summary="Personal health and mood journal API",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

@app.exception_handler(RequestValidationError)
async def safe_validation_error(request: Request, exc: RequestValidationError):
    if request.url.path.startswith(f"{settings.api_v1_prefix}/auth/"):
        return JSONResponse(
            status_code=422,
            content={"detail": [{"loc": error["loc"], "msg": error["msg"], "type": error["type"]} for error in exc.errors()]},
            headers={"Cache-Control": "no-store"},
        )
    return await request_validation_exception_handler(request, exc)


app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "version": app.version,
        "docs": "/api/docs",
        "health": f"{settings.api_v1_prefix}/health/live",
    }
