"""
Celery application configuration and setup.
"""
import os
import signal
import sys
from typing import Any, Dict, Optional
from celery import Celery, Task
from celery.signals import (
    task_prerun, task_postrun, task_failure, task_success,
    worker_ready, worker_shutdown, setup_logging
)
from app.core.config import get_settings
from app.core.logging import get_logger, bind_context, clear_context
from app.middleware.monitoring import record_celery_task_result

logger = get_logger(__name__)

# Get settings
settings = get_settings()


class CallbackTask(Task):
    """Custom Celery task class with logging and metrics integration."""
    
    def on_success(self, retval: Any, task_id: str, args: tuple, kwargs: dict) -> None:
        """Called when task completes successfully."""
        record_celery_task_result(
            queue=self.queue or 'default',
            task_name=self.name,
            success=True
        )
        logger.info(
            "Celery task completed successfully",
            task_id=task_id,
            task_name=self.name,
            queue=self.queue,
            result=str(retval)[:100] if retval else None
        )
    
    def on_failure(self, exc: Exception, task_id: str, args: tuple, kwargs: dict, einfo: Any) -> None:
        """Called when task fails."""
        record_celery_task_result(
            queue=self.queue or 'default',
            task_name=self.name,
            success=False
        )
        logger.error(
            "Celery task failed",
            task_id=task_id,
            task_name=self.name,
            queue=self.queue,
            error=str(exc),
            traceback=str(einfo),
            exc_info=True
        )
    
    def on_retry(self, exc: Exception, task_id: str, args: tuple, kwargs: dict, einfo: Any) -> None:
        """Called when task is retried."""
        logger.warning(
            "Celery task retrying",
            task_id=task_id,
            task_name=self.name,
            queue=self.queue,
            error=str(exc),
            retry_count=self.request.retries
        )


def create_celery_app() -> Celery:
    """Create and configure Celery application."""
    
    # Initialize Celery app
    celery_app = Celery(
        settings.PROJECT_NAME,
        task_cls=CallbackTask
    )
    
    # Configure Celery
    celery_config = {
        # Broker settings
        'broker_url': settings.CELERY_BROKER_URL,
        'result_backend': settings.CELERY_RESULT_BACKEND,
        
        # Serialization settings
        'task_serializer': settings.CELERY_TASK_SERIALIZER,
        'result_serializer': settings.CELERY_RESULT_SERIALIZER,
        'accept_content': settings.CELERY_ACCEPT_CONTENT,
        
        # Timezone settings
        'timezone': settings.CELERY_TIMEZONE,
        'enable_utc': settings.CELERY_ENABLE_UTC,
        
        # Task execution settings
        'task_track_started': settings.CELERY_TASK_TRACK_STARTED,
        'task_time_limit': settings.CELERY_TASK_TIME_LIMIT,
        'task_soft_time_limit': settings.CELERY_TASK_SOFT_TIME_LIMIT,
        
        # Worker settings
        'worker_prefetch_multiplier': settings.CELERY_WORKER_PREFETCH_MULTIPLIER,
        'worker_max_tasks_per_child': settings.CELERY_WORKER_MAX_TASKS_PER_CHILD,
        
        # Task routing
        'task_routes': {
            'app.tasks.video.*': {'queue': 'video_processing'},
            'app.tasks.embeddings.*': {'queue': 'embeddings'},
            'app.tasks.batch.*': {'queue': 'batch_processing'},
            'app.tasks.general.*': {'queue': 'general'},
        },
        
        # Result backend settings
        'result_expires': 3600,  # 1 hour
        'result_persistent': True,
        
        # Task result settings
        'task_ignore_result': False,
        'task_store_errors_even_if_ignored': True,
        
        # Worker settings
        'worker_disable_rate_limits': True,
        'worker_send_task_events': True,
        'task_send_sent_event': True,
        
        # Beat settings (for periodic tasks)
        'beat_schedule': {
            # Example: cleanup old results every hour
            'cleanup-results': {
                'task': 'app.tasks.general.cleanup_old_results',
                'schedule': 3600.0,  # Run every hour
            },
            # Example: update metrics every 5 minutes
            'update-metrics': {
                'task': 'app.tasks.general.update_system_metrics',
                'schedule': 300.0,  # Run every 5 minutes
            },
        },
        
        # Security settings
        'worker_hijack_root_logger': False,
        'worker_log_color': False,
    }
    
    celery_app.config_from_object(celery_config)
    
    # Auto-discover tasks
    celery_app.autodiscover_tasks([
        'app.tasks.video',
        'app.tasks.embeddings', 
        'app.tasks.batch',
        'app.tasks.general'
    ])
    
    return celery_app


# Create the Celery app instance
celery_app = create_celery_app()


# Celery signal handlers
@setup_logging.connect
def config_loggers(*args, **kwargs):
    """Configure logging for Celery workers."""
    from app.core.logging import setup_logging
    setup_logging(settings.LOG_LEVEL)
    logger.info("Celery logging configured")


@task_prerun.connect
def task_prerun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, **kwds):
    """Handle task pre-run setup."""
    bind_context(
        task_id=task_id,
        task_name=task.name if task else 'unknown',
        worker_id=os.getpid()
    )
    
    logger.info(
        "Celery task starting",
        task_id=task_id,
        task_name=task.name if task else 'unknown',
        args_count=len(args) if args else 0,
        kwargs_keys=list(kwargs.keys()) if kwargs else []
    )


@task_postrun.connect  
def task_postrun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, retval=None, state=None, **kwds):
    """Handle task post-run cleanup."""
    logger.info(
        "Celery task finished",
        task_id=task_id,
        task_name=task.name if task else 'unknown',
        state=state
    )
    
    # Clear logging context
    clear_context()


@worker_ready.connect
def worker_ready_handler(sender=None, **kwargs):
    """Handle worker ready signal."""
    logger.info(
        "Celery worker ready",
        worker_pid=os.getpid(),
        worker_hostname=sender.hostname if sender else 'unknown'
    )


@worker_shutdown.connect
def worker_shutdown_handler(sender=None, **kwargs):
    """Handle worker shutdown signal."""
    logger.info(
        "Celery worker shutting down",
        worker_pid=os.getpid(),
        worker_hostname=sender.hostname if sender else 'unknown'
    )


def setup_signal_handlers() -> None:
    """Setup graceful shutdown signal handlers."""
    
    def signal_handler(signum: int, frame) -> None:
        """Handle shutdown signals gracefully."""
        signal_name = signal.Signals(signum).name
        logger.info(f"Received {signal_name} signal, initiating graceful shutdown...")
        
        # Perform cleanup
        try:
            # Stop accepting new tasks
            celery_app.control.cancel_consumer('default')
            
            # Wait for current tasks to complete (with timeout)
            celery_app.control.shutdown(timeout=60)
            
            logger.info("Celery worker shutdown completed")
            
        except Exception as exc:
            logger.error(f"Error during Celery shutdown: {exc}", exc_info=True)
        
        finally:
            sys.exit(0)
    
    # Register signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)


def get_celery_app() -> Celery:
    """Get the configured Celery application instance."""
    return celery_app


def check_celery_health() -> Dict[str, Any]:
    """Check Celery health status."""
    try:
        # Check if broker is accessible
        inspector = celery_app.control.inspect()
        
        # Get worker stats
        stats = inspector.stats()
        active_tasks = inspector.active()
        scheduled_tasks = inspector.scheduled()
        
        # Count total tasks
        total_active = sum(len(tasks) for tasks in (active_tasks or {}).values())
        total_scheduled = sum(len(tasks) for tasks in (scheduled_tasks or {}).values())
        
        health_status = {
            'status': 'healthy' if stats else 'unhealthy',
            'broker_connected': bool(stats),
            'workers_online': len(stats) if stats else 0,
            'active_tasks': total_active,
            'scheduled_tasks': total_scheduled,
            'queues': list(celery_app.conf.task_routes.values()) if hasattr(celery_app.conf, 'task_routes') else []
        }
        
        logger.debug("Celery health check completed", **health_status)
        return health_status
        
    except Exception as exc:
        logger.error("Celery health check failed", error=str(exc), exc_info=True)
        return {
            'status': 'unhealthy',
            'error': str(exc),
            'broker_connected': False,
            'workers_online': 0,
            'active_tasks': 0,
            'scheduled_tasks': 0
        }


if __name__ == "__main__":
    # Setup signal handlers for graceful shutdown
    setup_signal_handlers()
    
    # Start worker
    logger.info("Starting Celery worker...")
    celery_app.start()
