import logging
from time import perf_counter
from uuid import uuid4

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import PlainTextResponse
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.middleware.base import BaseHTTPMiddleware
from app.db.database import get_db

from app.core.config import get_settings
from app.core.logging import configure_application_logging, request_id_context
from app.core.metrics import request_metrics
from app.api.documents import router as documents_router
from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.agents import router as agents_router
from app.api.admin import router as admin_router
from app.api.tasks import router as tasks_router
from app.api.reports import router as reports_router
from app.api.analytics import router as analytics_router
from app.api.automation import router as automation_router
from app.db.database import Base, engine, SessionLocal
from app.models.document import Document  # noqa: F401 - registers the table with SQLAlchemy
from app.models.auth import User, Role, Permission, UserSession, AuditLog  # noqa: F401 - registers auth tables
from app.models.operations import Task, Report  # noqa: F401 - registers operations tables
from app.models.automation import Workflow, WorkflowRun, ApiKey  # noqa: F401 - registers automation tables
from app.models.chat import ChatSession, ChatMessage  # noqa: F401 - registers chat tables
from app.db.seed import seed_roles_and_permissions


logger = logging.getLogger("nexusai")
configure_application_logging(logger)
settings = get_settings()


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach a request identifier, structured log event, and request metrics."""

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", "").strip()[:128] or str(uuid4())
        token = request_id_context.set(request_id)
        started = perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            duration_seconds = perf_counter() - started
            request_metrics.record(request.method, status_code, duration_seconds)
            logger.info(
                "request_completed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": status_code,
                    "duration_ms": round(duration_seconds * 1000, 2),
                },
            )
            request_id_context.reset(token)

@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create local persistence tables and seed data during startup."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_roles_and_permissions(db)
    yield


app = FastAPI(
    title=settings.app_name,
    description="Enterprise AI Operating System Core API Engine",
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key"],
)
app.add_middleware(RequestContextMiddleware)

if settings.is_production:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_host_list)

app.include_router(documents_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")
app.include_router(agents_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(tasks_router, prefix="/api/v1")
app.include_router(reports_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")
app.include_router(automation_router, prefix="/api/v1")


@app.get("/health", tags=["System"])
def health_check(
    db: Session = Depends(get_db)
) -> dict:
    """Check database connectivity and storage directory write access for system health monitoring."""
    logger.info("Health check endpoint hit")
    
    # 1. Check database connection
    db_status = "unhealthy"
    try:
        db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception as e:
        logger.error(f"Database health probe failed: {e}")
        
    # 2. Check storage path write access
    storage_status = "unhealthy"
    try:
        storage_path = settings.storage_path
        storage_path.mkdir(parents=True, exist_ok=True)
        temp_file = storage_path / ".healthcheck"
        temp_file.write_text("ok", encoding="utf-8")
        temp_file.unlink()
        storage_status = "healthy"
    except Exception as e:
        logger.error(f"Storage path health probe failed: {e}")
        
    # 3. Handle service failures
    if db_status != "healthy" or storage_status != "healthy":
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "database": db_status,
                "storage": storage_status,
                "service": settings.app_name,
                "version": settings.app_version
            }
        )
        
    return {
        "status": "healthy",
        "database": db_status,
        "storage": storage_status,
        "service": settings.app_name,
        "version": settings.app_version
    }


@app.get("/ready", tags=["System"])
def readiness_check(db: Session = Depends(get_db)) -> dict:
    """Confirm dependencies required to accept API traffic are available."""
    return health_check(db)


@app.get("/metrics", tags=["System"], response_class=PlainTextResponse)
def metrics(db: Session = Depends(get_db)) -> PlainTextResponse:
    """Expose low-cardinality Prometheus metrics for service monitoring."""
    user_count = db.query(User).count()
    document_count = db.query(Document).count()
    return PlainTextResponse(
        request_metrics.render(user_count=user_count, document_count=document_count),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )
