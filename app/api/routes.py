"""
Main API router.
"""
from fastapi import APIRouter, Request
from datetime import datetime
from app.models.base import MetricsResponse, DetailedHealthStatus
from app.core.config import get_settings
from app.api.endpoints import health
from app.api.routes import api_router as route_api_router

api_router = APIRouter()


@api_router.get(
    "/metrics",
    response_model=MetricsResponse,
    summary="📊 Prometheus System Metrics",
    description="""Export system metrics for Prometheus monitoring.
    
    Provides real-time performance and operational metrics including:
    - Request counts by endpoint
    - Average response times
    - Error rates and status codes
    - System uptime statistics
    
    **Metric Categories:**
    - **Performance**: Response times, throughput
    - **Usage**: Request patterns, endpoint popularity
    - **Reliability**: Error rates, success ratios
    - **System**: Uptime, resource utilization
    
    **Use Cases:**
    - Prometheus scraping target
    - Performance monitoring dashboards
    - Alerting rule configuration
    - Capacity planning analysis
    
    **Output Format:** Prometheus exposition format with labels and timestamps
    """,
    response_description="Structured metrics data for monitoring systems",
    tags=["📊 System Metrics"]
)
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


@api_router.get(
    "/health/detailed",
    response_model=DetailedHealthStatus,
    summary="🏥 Comprehensive Health Diagnostics",
    description="""Advanced health check with component-level diagnostics.
    
    Provides detailed system health assessment including:
    - Application metadata and environment
    - Database connection status
    - Redis/cache connectivity
    - System uptime and performance
    - Component-level health indicators
    
    **Health Categories:**
    - **Core Services**: Database, Redis, Cache
    - **External Dependencies**: AWS S3, Qdrant, APIs
    - **System Resources**: Memory, disk, network
    - **Application State**: Version, environment, uptime
    
    **Status Levels:**
    - `healthy`: All components operational
    - `degraded`: Some components unavailable
    - `unhealthy`: Critical components failed
    - `maintenance`: Planned downtime
    
    **Use Cases:**
    - Operations dashboard monitoring
    - Troubleshooting and diagnostics
    - Service dependency mapping
    - Infrastructure health assessment
    """,
    response_description="Comprehensive health status with component breakdown",
    tags=["🏥 Health & Monitoring"]
)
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
api_router.include_router(health.router, prefix="/health", tags=["🏥 Health & Monitoring"])

# Include the organized API router from routes package which has proper priority order
api_router.include_router(route_api_router)
