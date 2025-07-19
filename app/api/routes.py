"""
Main API router.
"""
from fastapi import APIRouter, Request
from datetime import datetime
from app.models.base import MetricsResponse, DetailedHealthStatus
from app.core.config import get_settings
from app.api.endpoints import health, items
from app.api.routes import content_router, search_router, embeddings_router, user_content_router
from app.api.routes.auth import router as auth_router

api_router = APIRouter()


@api_router.get("/metrics", response_model=MetricsResponse, tags=["internal"])
async def get_metrics(request: Request):
    # Mockup metrics for example purposes
    metrics = MetricsResponse(
        requests_total=1000,
        requests_per_endpoint={"/health": 400, "/metrics": 200, "/items": 400},
        avg_response_time_ms=5.5,
        error_rate=0.01,
        uptime_seconds=(datetime.utcnow() - request.app.state.start_time).total_seconds(),
    )
    return metrics


@api_router.get("/health/detailed", response_model=DetailedHealthStatus, tags=["health"])
async def detailed_health(request: Request):
    settings = get_settings()
    detailed_status = DetailedHealthStatus(
        status="healthy",
        service=settings.PROJECT_NAME,
        version=settings.VERSION,
        environment="development" if settings.DEBUG else "production",
        components={
            "database": {"status": "connected" if settings.DATABASE_URL else "not configured"},
            "redis": {"status": "connected" if settings.REDIS_URL else "not configured"},
        },
        uptime_seconds=(datetime.utcnow() - request.app.state.start_time).total_seconds(),
    )
    return detailed_status

# Include endpoint routers
api_router.include_router(auth_router, prefix="/auth", tags=["authentication"])
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(items.router, prefix="/items", tags=["items"])
api_router.include_router(content_router, tags=["content"])
api_router.include_router(search_router, tags=["search"])
api_router.include_router(embeddings_router, tags=["embeddings"])
api_router.include_router(user_content_router, tags=["user_content"])
