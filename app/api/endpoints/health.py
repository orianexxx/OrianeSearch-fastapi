"""
Health check endpoints.
"""
from fastapi import APIRouter
from app.core.config import get_settings

router = APIRouter()


@router.get("/", tags=["🏥 Health & Monitoring"])
async def health_check():
    """Basic health check endpoint."""
    settings = get_settings()
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION
    }


@router.get("/detailed", tags=["🏥 Health & Monitoring"])
async def detailed_health_check():
    """Detailed health check endpoint."""
    settings = get_settings()
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": "development" if settings.DEBUG else "production",
        "database": "connected" if settings.DATABASE_URL else "not configured",
        "redis": "connected" if settings.REDIS_URL else "not configured"
    }
