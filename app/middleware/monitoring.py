"""
Monitoring Middleware

Provides Prometheus metrics collection and performance monitoring for the FastAPI application.
"""
import time
import uuid
from typing import Callable, Optional
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from prometheus_client import Counter, Histogram, Gauge, Info, CollectorRegistry
from prometheus_fastapi_instrumentator import Instrumentator, metrics
from app.core.config import get_settings
from app.core.logging import get_logger, with_correlation_id, clear_context

logger = get_logger(__name__)

# Custom Prometheus metrics
REQUEST_COUNT = Counter(
    'fastapi_requests_total', 
    'Total number of requests',
    ['method', 'endpoint', 'status_code']
)

REQUEST_DURATION = Histogram(
    'fastapi_request_duration_seconds',
    'Request duration in seconds',
    ['method', 'endpoint'],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
)

ACTIVE_CONNECTIONS = Gauge(
    'fastapi_active_connections',
    'Number of active connections'
)

BACKGROUND_TASKS = Gauge(
    'fastapi_background_tasks_active',
    'Number of active background tasks'
)

CELERY_TASKS_PENDING = Gauge(
    'celery_tasks_pending_total',
    'Number of pending Celery tasks',
    ['queue']
)

CELERY_TASKS_RUNNING = Gauge(
    'celery_tasks_running_total', 
    'Number of running Celery tasks',
    ['queue']
)

CELERY_TASKS_FAILED = Counter(
    'celery_tasks_failed_total',
    'Total number of failed Celery tasks',
    ['queue', 'task_name']
)

CELERY_TASKS_SUCCESS = Counter(
    'celery_tasks_success_total',
    'Total number of successful Celery tasks', 
    ['queue', 'task_name']
)

APPLICATION_INFO = Info(
    'fastapi_application_info',
    'Application information'
)


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Custom Prometheus monitoring middleware."""
    
    def __init__(self, app):
        super().__init__(app)
        self.settings = get_settings()
        
        # Set application info
        APPLICATION_INFO.info({
            'app_name': self.settings.PROJECT_NAME,
            'version': self.settings.VERSION,
            'environment': self.settings.ENVIRONMENT
        })
        
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate correlation ID for request tracing
        correlation_id = str(uuid.uuid4())
        with_correlation_id(correlation_id)
        
        # Add correlation ID to request headers for downstream services
        request.state.correlation_id = correlation_id
        
        # Track active connections
        ACTIVE_CONNECTIONS.inc()
        
        start_time = time.time()
        
        try:
            # Log request start
            logger.info(
                "Request started",
                method=request.method,
                url=str(request.url),
                client_ip=request.client.host if request.client else None,
                user_agent=request.headers.get("user-agent"),
                correlation_id=correlation_id
            )
            
            # Process request
            response = await call_next(request)
            
            # Calculate duration
            duration = time.time() - start_time
            
            # Get endpoint path for metrics (remove query parameters)
            endpoint = request.url.path
            
            # Record metrics
            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=endpoint,
                status_code=response.status_code
            ).inc()
            
            REQUEST_DURATION.labels(
                method=request.method,
                endpoint=endpoint
            ).observe(duration)
            
            # Log request completion
            logger.info(
                "Request completed",
                method=request.method,
                url=str(request.url),
                status_code=response.status_code,
                duration_seconds=duration,
                response_size=response.headers.get("content-length"),
                correlation_id=correlation_id
            )
            
            # Add correlation ID to response headers
            response.headers["X-Correlation-ID"] = correlation_id
            
            return response
            
        except Exception as exc:
            duration = time.time() - start_time
            
            # Record failed request metrics
            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=request.url.path,
                status_code=500
            ).inc()
            
            REQUEST_DURATION.labels(
                method=request.method,
                endpoint=request.url.path
            ).observe(duration)
            
            # Log request error
            logger.error(
                "Request failed",
                method=request.method,
                url=str(request.url),
                duration_seconds=duration,
                error=str(exc),
                correlation_id=correlation_id,
                exc_info=True
            )
            
            raise
            
        finally:
            # Clean up
            ACTIVE_CONNECTIONS.dec()
            clear_context()


def setup_prometheus_instrumentator(app) -> Optional[Instrumentator]:
    """Setup Prometheus instrumentator for FastAPI."""
    settings = get_settings()
    
    if not settings.ENABLE_METRICS:
        logger.info("Metrics collection is disabled")
        return None
    
    # Create instrumentator
    instrumentator = Instrumentator(
        should_group_status_codes=True,
        should_ignore_untemplated=True,
        should_respect_env_var=True,
        should_instrument_requests_inprogress=True,
        excluded_handlers=[settings.METRICS_PATH, "/health", "/docs", "/redoc"],
        env_var_name="ENABLE_METRICS",
        inprogress_name="fastapi_inprogress",
        inprogress_labels=True,
    )
    
    # Add default metrics
    instrumentator.add(metrics.default())
    instrumentator.add(metrics.combined_size())
    
    # Custom metric for response size distribution
    instrumentator.add(
        metrics.response_size(
            should_include_handler=True,
            should_include_method=True,
            should_include_status=True,
            metric_namespace="fastapi",
            metric_subsystem="responses",
        )
    )
    
    # Initialize with app
    instrumentator.instrument(app)
    
    # Expose metrics endpoint
    instrumentator.expose(
        app, 
        endpoint=settings.METRICS_PATH,
        include_in_schema=settings.METRICS_INCLUDE_IN_SCHEMA
    )
    
    logger.info(f"Prometheus metrics enabled at {settings.METRICS_PATH}")
    return instrumentator


def update_celery_metrics(queue_stats: dict) -> None:
    """Update Celery-related metrics from queue statistics.
    
    Args:
        queue_stats: Dictionary containing queue statistics
                    Expected format: {
                        'queue_name': {
                            'pending': int,
                            'running': int,
                            'failed': int,
                            'success': int
                        }
                    }
    """
    try:
        for queue_name, stats in queue_stats.items():
            # Update gauges for current state
            CELERY_TASKS_PENDING.labels(queue=queue_name).set(stats.get('pending', 0))
            CELERY_TASKS_RUNNING.labels(queue=queue_name).set(stats.get('running', 0))
            
            # Counters for failed/success tasks should be incremented, not set
            # This would typically be called from Celery task callbacks
            
        logger.debug("Updated Celery metrics", queue_count=len(queue_stats))
        
    except Exception as exc:
        logger.error("Failed to update Celery metrics", error=str(exc), exc_info=True)


def record_celery_task_result(queue: str, task_name: str, success: bool) -> None:
    """Record the result of a Celery task execution.
    
    Args:
        queue: Name of the Celery queue
        task_name: Name of the executed task
        success: Whether the task completed successfully
    """
    try:
        if success:
            CELERY_TASKS_SUCCESS.labels(queue=queue, task_name=task_name).inc()
            logger.debug("Recorded successful Celery task", queue=queue, task_name=task_name)
        else:
            CELERY_TASKS_FAILED.labels(queue=queue, task_name=task_name).inc()
            logger.debug("Recorded failed Celery task", queue=queue, task_name=task_name)
            
    except Exception as exc:
        logger.error(
            "Failed to record Celery task result",
            queue=queue,
            task_name=task_name,
            success=success,
            error=str(exc),
            exc_info=True
        )
