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
from fastapi.responses import JSONResponse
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
        # 3. Close database connections
        # 4. Clean up resources
        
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
        
        # Start background initialization
        app.state.sdk.start_background_initialization()
        
        # Wait for initialization to complete (with timeout)
        ready = await app.state.sdk.wait_for_ready(timeout=300)  # 5 minutes timeout
        if ready:
            logger.info("✅ AsyncOrianeExtractionSDK fully initialized and ready")
        else:
            logger.warning("⚠️ AsyncOrianeExtractionSDK initialization timeout, will continue in background")
            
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
        openapi_url=f"{settings.API_V1_STR}/openapi.json" if settings.DEBUG else None,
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
        return JSONResponse(
            status_code=422,
            content=ValidationErrorResponse(
                message="Validation error",
                validation_errors=exc.errors(),
            ).dict(),
        )

    def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                success=False,
                error_code="HTTP_EXCEPTION",
                message=str(exc.detail),
            ).dict(),
        )

    def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                success=False,
                error_code="INTERNAL_SERVER_ERROR",
                message="An unexpected error occurred.",
            ).dict(),
        )

    # Add exception handlers
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    # Include API routes
    app.include_router(api_router, prefix=settings.API_V1_STR)
    
    # Enhanced health check endpoint
    @app.get("/health")
    async def health_check(request: Request):
        """Comprehensive health check endpoint."""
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
    @app.get("/ready")
    async def readiness_check(request: Request):
        """Readiness probe endpoint."""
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
    
    return app


# Dependency to get the SDK instance
def get_sdk(request: Request) -> AsyncOrianeExtractionSDK:
    return request.app.state.sdk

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
