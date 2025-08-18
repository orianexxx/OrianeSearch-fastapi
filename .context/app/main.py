"""
Main FastAPI application entry point with comprehensive logging, monitoring, and background tasks.
"""
import logging
import signal
import sys
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, Depends, Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.openapi.utils import get_openapi
from app.models.base import ValidationErrorResponse, ErrorResponse
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging import setup_logging, get_logger
from app.api.routes import api_router
from app.middleware.security import SecurityHeadersMiddleware, RateLimitMiddleware
from app.middleware.monitoring import PrometheusMiddleware, setup_prometheus_instrumentator
from app.core.celery_app import get_celery_app, check_celery_health

# Import the AsyncOrianeExtractionSDK
try:
    from oriane_extraction_sdk import AsyncOrianeExtractionSDK
except ImportError:
    # Placeholder for the SDK if not yet available
    class AsyncOrianeExtractionSDK:
        def __init__(self, config=None, env_file=None):
            self.config = config
            self.env_file = env_file
            
        def start_background_initialization(self):
            pass
            
        async def wait_for_ready(self, timeout=None):
            return True
            
        def cleanup_temp_files(self):
            pass


def create_sdk():
    # Initialize the SDK instance
    settings = get_settings()
    return AsyncOrianeExtractionSDK()


def setup_signal_handlers(app: FastAPI) -> None:
    """Setup graceful shutdown signal handlers."""
    logger = get_logger(__name__)
    
    def signal_handler(signum: int, frame) -> None:
        """Handle shutdown signals gracefully."""
        signal_name = signal.Signals(signum).name
        logger.info(f"Received {signal_name} signal, initiating graceful shutdown...")
        
        # Set shutdown event if available
        if hasattr(app.state, 'shutdown_event'):
            app.state.shutdown_event.set()
        
        # Note: In a real application, you might want to:
        # 1. Stop accepting new requests
        # 2. Wait for existing requests to complete
        # 3. Clean up resources
        
        logger.info("Signal handler completed")
    
    # Register signal handlers (only in main process, not in workers)
    if not getattr(sys, '_called_from_test', False):
        try:
            signal.signal(signal.SIGTERM, signal_handler)
            signal.signal(signal.SIGINT, signal_handler)
            logger.info("Signal handlers registered for graceful shutdown")
        except Exception as exc:
            logger.warning("Failed to register signal handlers", error=str(exc))

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger = get_logger(__name__)
    settings = get_settings()
    
    app.state.start_time = datetime.utcnow()
    app.state.shutdown_event = asyncio.Event()
    
    logger.info(
        "Application starting up",
        project_name=settings.PROJECT_NAME,
        version=settings.VERSION,
        environment=settings.ENVIRONMENT
    )
    
    try:
        # Initialize SDK
        app.state.sdk = create_sdk()
        logger.info("AsyncOrianeExtractionSDK created, starting background initialization...")
        
        # Define progress callback for better logging
        def progress_callback(status, progress):
            if status.value == "loading_model":
                logger.info(f"🔄 SDK initialization progress: {progress:.1%}")
            elif status.value == "ready":
                logger.info("✅ SDK initialization completed successfully")
            elif status.value == "error":
                logger.error("❌ SDK initialization failed")
        
        # Start background initialization with progress callback
        app.state.sdk.start_background_initialization(progress_callback)
        
        # Wait for initialization to complete (with generous timeout for model loading)
        ready = await app.state.sdk.wait_for_ready(timeout=180)  # 3 minutes timeout
        if ready:
            logger.info("🎉 AsyncOrianeExtractionSDK is ready for requests!")
        else:
            logger.warning("⚠️ AsyncOrianeExtractionSDK initialization timeout, will continue in background")
            # Continue without waiting - the SDK will finish loading in background
            
    except Exception as e:
        logger.error("❌ Failed to initialize AsyncOrianeExtractionSDK", error=str(e), exc_info=True)
        # Create a dummy SDK for graceful degradation
        app.state.sdk = None
    
    # Initialize Celery app reference
    try:
        app.state.celery_app = get_celery_app()
        celery_health = check_celery_health()
        logger.info(
            "Celery integration initialized",
            broker_connected=celery_health.get('broker_connected', False),
            workers_online=celery_health.get('workers_online', 0)
        )
    except Exception as e:
        logger.warning("Celery integration failed", error=str(e))
        app.state.celery_app = None
    
    # Setup signal handlers for graceful shutdown
    setup_signal_handlers(app)
    
    logger.info("Application startup completed successfully")
    
    yield
    
    # Shutdown
    logger.info("Application shutting down...")
    
    # Set shutdown event
    app.state.shutdown_event.set()
    
    # Cleanup SDK
    if hasattr(app.state, 'sdk') and app.state.sdk:
        try:
            if hasattr(app.state.sdk, 'cleanup_temp_files'):
                app.state.sdk.cleanup_temp_files()
            logger.info("✅ AsyncOrianeExtractionSDK cleaned up")
        except Exception as e:
            logger.error("Error during SDK cleanup", error=str(e), exc_info=True)
    
    # Cleanup Celery connections if needed
    if hasattr(app.state, 'celery_app') and app.state.celery_app:
        try:
            # Close Celery connections gracefully
            logger.info("Closing Celery connections...")
            app.state.celery_app.close()
            logger.info("✅ Celery connections closed")
        except Exception as e:
            logger.error("Error during Celery cleanup", error=str(e), exc_info=True)
    
    logger.info("Application shutdown completed")

def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()
    
    # Setup logging
    setup_logging(settings.LOG_LEVEL)
    logger = get_logger(__name__)
    
    # Create FastAPI app
    app = FastAPI(
        title=settings.PROJECT_NAME,
        description=settings.PROJECT_DESCRIPTION,
        version=settings.VERSION,
        debug=settings.DEBUG,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        docs_url=f"{settings.API_V1_STR}/docs",
        redoc_url=f"{settings.API_V1_STR}/redoc",
        lifespan=lifespan,  # Adding lifespan event handler here
    )
    
    # Add monitoring middleware (before other middleware)
    if settings.ENABLE_METRICS:
        app.add_middleware(PrometheusMiddleware)
        # Setup Prometheus instrumentator
        setup_prometheus_instrumentator(app)
    
    # Add security middleware
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware)
    
    # Configure CORS
    if settings.BACKEND_CORS_ORIGINS:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    
    # Custom exception handlers
    def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        error_response = ValidationErrorResponse(
            message="Validation error",
            validation_errors=exc.errors(),
        )
        # Convert datetime to string for JSON serialization
        response_data = error_response.dict()
        if 'timestamp' in response_data:
            response_data['timestamp'] = response_data['timestamp'].isoformat()
        
        return JSONResponse(
            status_code=422,
            content=response_data,
        )

    def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        error_response = ErrorResponse(
            success=False,
            error_code="HTTP_EXCEPTION",
            message=str(exc.detail),
        )
        # Convert datetime to string for JSON serialization
        response_data = error_response.dict()
        if 'timestamp' in response_data:
            response_data['timestamp'] = response_data['timestamp'].isoformat()
        
        return JSONResponse(
            status_code=exc.status_code,
            content=response_data,
        )

    def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        error_response = ErrorResponse(
            success=False,
            error_code="INTERNAL_SERVER_ERROR",
            message="An unexpected error occurred.",
        )
        # Convert datetime to string for JSON serialization
        response_data = error_response.dict()
        if 'timestamp' in response_data:
            response_data['timestamp'] = response_data['timestamp'].isoformat()
        
        return JSONResponse(
            status_code=500,
            content=response_data,
        )

    # Add exception handlers
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    # Custom OpenAPI schema to include API key authentication
    def custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema
        openapi_schema = get_openapi(
            title=settings.PROJECT_NAME,
            version=settings.VERSION,
            description=settings.PROJECT_DESCRIPTION,
            routes=app.routes,
        )
        openapi_schema["components"]["securitySchemes"] = {
            "ApiKeyAuth": {
                "type": "apiKey",
                "in": "header",
                "name": "X-API-Key"
            }
        }
        # Apply security to all routes except health endpoints
        for path, path_item in openapi_schema["paths"].items():
            if not path.startswith(("/health", "/ready")):
                for method, operation in path_item.items():
                    if method in ["get", "post", "put", "delete", "patch"]:
                        operation["security"] = [{"ApiKeyAuth": []}]
        
        app.openapi_schema = openapi_schema
        return app.openapi_schema

    app.openapi = custom_openapi
    
    # Include API routes
    app.include_router(api_router, prefix=settings.API_V1_STR)
    
    # Enhanced health check endpoint
    @app.get(
        "/health",
        summary="🏥 Basic System Health Check",
        description="""Comprehensive health status check for the OrianeSearch API system.
        
        Returns the current operational status of the application including:
        - Application version and environment information
        - System uptime and timestamp
        - Core dependency status (SDK, Celery)
        - Service health indicators
        
        **Status Values:**
        - `healthy`: All systems operational
        - `shutting_down`: Graceful shutdown in progress
        - `degraded`: Some services unavailable but core functionality working
        
        **Use Cases:**
        - Load balancer health checks
        - Monitoring system integration
        - Service discovery validation
        - Deployment verification
        """,
        response_description="Detailed health status information with component diagnostics",
        tags=["🏥 System Health"]
    )
    async def health_check(request: Request):
        """Comprehensive health check endpoint for system monitoring."""
        logger = get_logger(__name__)
        
        # Basic application info
        health_status = {
            "status": "healthy",
            "service": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "environment": settings.ENVIRONMENT,
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        # Add uptime if available
        if hasattr(request.app.state, 'start_time'):
            uptime_seconds = (datetime.utcnow() - request.app.state.start_time).total_seconds()
            health_status["uptime_seconds"] = uptime_seconds
        
        # Check SDK status
        if hasattr(request.app.state, 'sdk') and request.app.state.sdk:
            health_status["sdk"] = {"status": "initialized"}
        else:
            health_status["sdk"] = {"status": "not_available"}
        
        # Check Celery status
        if hasattr(request.app.state, 'celery_app') and request.app.state.celery_app:
            try:
                celery_health = check_celery_health()
                health_status["celery"] = celery_health
            except Exception as exc:
                logger.warning("Failed to check Celery health", error=str(exc))
                health_status["celery"] = {"status": "error", "error": str(exc)}
        else:
            health_status["celery"] = {"status": "not_configured"}
        
        # Check if we're in shutdown state
        if hasattr(request.app.state, 'shutdown_event') and request.app.state.shutdown_event.is_set():
            health_status["status"] = "shutting_down"
        
        return health_status
    
    # Readiness probe endpoint (for Kubernetes)
    @app.get(
        "/ready",
        summary="🔄 API Readiness Check",
        description="""Kubernetes readiness probe for OrianeSearch API.
        
        Verifies system readiness by assessing critical dependencies and shutdown state.
        
        **Readiness Criteria:**
        - SDK is initialized
        - Not in shutdown state
        
        **Use Cases:**
        - Kubernetes readiness checks
        - Auto-scaling readiness verification
        - Deployment readiness assessment
        
        **Response Codes:**
        - `200`: Ready
        - `503`: Not ready (maintenance/shutdown or dependency issue)
        """,
        response_description="Readiness status with explanation if not ready",
        tags=["🏥 System Health"]
    )
    async def readiness_check(request: Request):
        """Readiness probe for deployment monitoring."""
        ready = True
        
        # Check if shutting down
        if hasattr(request.app.state, 'shutdown_event') and request.app.state.shutdown_event.is_set():
            ready = False
        
        # Check critical dependencies
        if not (hasattr(request.app.state, 'sdk') and request.app.state.sdk):
            ready = False
        
        status_code = 200 if ready else 503
        return JSONResponse(
            status_code=status_code,
            content={"ready": ready, "service": settings.PROJECT_NAME}
        )
    
    logger.info(f"Application {settings.PROJECT_NAME} initialized successfully")

    # Redirect /docs and /api/docs to /api/v1/docs
    @app.get('/docs', include_in_schema=False)
    async def redirect_docs():
        return RedirectResponse(url=f"{settings.API_V1_STR}/docs", status_code=307)

    @app.get('/api/docs', include_in_schema=False)
    async def redirect_api_docs():
        return RedirectResponse(url=f"{settings.API_V1_STR}/docs", status_code=307)
    
    return app




# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    settings = get_settings()
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
