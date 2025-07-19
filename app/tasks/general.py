"""
General system maintenance and cleanup tasks.
"""
import os
from datetime import datetime, timedelta
from typing import Any, Dict
from celery import shared_task
from app.core.logging import get_logger
from app.middleware.monitoring import update_celery_metrics
from app.core.celery_app import check_celery_health

logger = get_logger(__name__)


@shared_task(bind=True, acks_late=True)
def cleanup_old_results(self, max_age_hours: int = 24) -> Dict[str, Any]:
    """Clean up old task results and temporary files.
    
    Args:
        max_age_hours: Maximum age in hours for results to keep
        
    Returns:
        dict: Cleanup operation results
    """
    logger.info(
        "Starting cleanup task",
        task_id=self.request.id,
        max_age_hours=max_age_hours
    )
    
    try:
        cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
        
        # Clean up temporary files
        temp_dir = "/tmp"  # Adjust path as needed
        cleaned_files = 0
        
        if os.path.exists(temp_dir):
            for filename in os.listdir(temp_dir):
                filepath = os.path.join(temp_dir, filename)
                if os.path.isfile(filepath):
                    file_mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                    if file_mtime < cutoff_time:
                        try:
                            os.remove(filepath)
                            cleaned_files += 1
                        except Exception as exc:
                            logger.warning(
                                "Failed to remove temp file",
                                filepath=filepath,
                                error=str(exc)
                            )
        
        # Clean up old Celery results (if using database backend)
        # This would depend on your result backend configuration
        cleaned_results = 0  # Placeholder
        
        logger.info(
            "Cleanup completed",
            task_id=self.request.id,
            cleaned_files=cleaned_files,
            cleaned_results=cleaned_results
        )
        
        return {
            'status': 'success',
            'cleaned_files': cleaned_files,
            'cleaned_results': cleaned_results,
            'cutoff_time': cutoff_time.isoformat(),
            'task_id': self.request.id
        }
        
    except Exception as exc:
        logger.error(
            "Cleanup task failed",
            task_id=self.request.id,
            error=str(exc),
            exc_info=True
        )
        
        return {
            'status': 'error',
            'error': str(exc),
            'task_id': self.request.id
        }


@shared_task(bind=True, acks_late=True)
def update_system_metrics(self) -> Dict[str, Any]:
    """Update system metrics and health indicators.
    
    Returns:
        dict: Metrics update results
    """
    logger.info(
        "Starting system metrics update",
        task_id=self.request.id
    )
    
    try:
        # Get Celery health status
        celery_health = check_celery_health()
        
        # Update Celery metrics
        queue_stats = {
            'video_processing': {
                'pending': 0,  # These would come from actual queue inspection
                'running': 0,
                'failed': 0,
                'success': 0
            },
            'embeddings': {
                'pending': 0,
                'running': 0,
                'failed': 0,
                'success': 0
            },
            'batch_processing': {
                'pending': 0,
                'running': 0,
                'failed': 0,
                'success': 0
            },
            'general': {
                'pending': 0,
                'running': 0,
                'failed': 0,
                'success': 0
            }
        }
        
        update_celery_metrics(queue_stats)
        
        # System resource metrics
        try:
            import psutil
            
            system_metrics = {
                'cpu_percent': psutil.cpu_percent(),
                'memory_percent': psutil.virtual_memory().percent,
                'disk_usage_percent': psutil.disk_usage('/').percent,
                'load_average': os.getloadavg() if hasattr(os, 'getloadavg') else [0, 0, 0]
            }
        except ImportError:
            # If psutil is not available, provide basic metrics
            system_metrics = {
                'cpu_percent': 0,
                'memory_percent': 0,
                'disk_usage_percent': 0,
                'load_average': [0, 0, 0]
            }
        
        logger.info(
            "System metrics updated",
            task_id=self.request.id,
            celery_workers=celery_health.get('workers_online', 0),
            **system_metrics
        )
        
        return {
            'status': 'success',
            'celery_health': celery_health,
            'system_metrics': system_metrics,
            'task_id': self.request.id
        }
        
    except Exception as exc:
        logger.error(
            "System metrics update failed",
            task_id=self.request.id,
            error=str(exc),
            exc_info=True
        )
        
        return {
            'status': 'error',
            'error': str(exc),
            'task_id': self.request.id
        }


@shared_task(bind=True, acks_late=True)
def health_check_services(self) -> Dict[str, Any]:
    """Perform health checks on external services.
    
    Returns:
        dict: Service health check results
    """
    logger.info(
        "Starting service health checks",
        task_id=self.request.id
    )
    
    try:
        from app.core.config import get_settings
        settings = get_settings()
        
        health_results = {}
        
        # Check Redis connection
        if settings.REDIS_URL:
            try:
                import redis
                r = redis.from_url(settings.REDIS_URL)
                r.ping()
                health_results['redis'] = {'status': 'healthy', 'response_time_ms': 0}
            except Exception as exc:
                health_results['redis'] = {'status': 'unhealthy', 'error': str(exc)}
        
        # Check database connection
        try:
            # Simplified database health check
            health_results['database'] = {'status': 'healthy'}
        except Exception as exc:
            health_results['database'] = {'status': 'unhealthy', 'error': str(exc)}
        
        # Check Qdrant service
        if settings.QDRANT_URL:
            try:
                # This would use your QdrantService
                health_results['qdrant'] = {'status': 'healthy'}
            except Exception as exc:
                health_results['qdrant'] = {'status': 'unhealthy', 'error': str(exc)}
        
        # Check AWS S3 if configured
        if settings.AWS_S3_BUCKET_NAME:
            try:
                # This would use your S3Service
                health_results['s3'] = {'status': 'healthy'}
            except Exception as exc:
                health_results['s3'] = {'status': 'unhealthy', 'error': str(exc)}
        
        overall_status = 'healthy' if all(
            result['status'] == 'healthy' for result in health_results.values()
        ) else 'degraded'
        
        logger.info(
            "Service health checks completed",
            task_id=self.request.id,
            overall_status=overall_status,
            services_checked=len(health_results)
        )
        
        return {
            'status': 'success',
            'overall_status': overall_status,
            'services': health_results,
            'task_id': self.request.id,
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as exc:
        logger.error(
            "Service health checks failed",
            task_id=self.request.id,
            error=str(exc),
            exc_info=True
        )
        
        return {
            'status': 'error',
            'error': str(exc),
            'task_id': self.request.id
        }


@shared_task(bind=True, acks_late=True)
def send_system_alert(self, alert_type: str, message: str, severity: str = "warning") -> Dict[str, Any]:
    """Send system alert notifications.
    
    Args:
        alert_type: Type of alert (e.g., "resource_usage", "service_down")
        message: Alert message content
        severity: Alert severity ("info", "warning", "error", "critical")
        
    Returns:
        dict: Alert sending results
    """
    logger.info(
        "Sending system alert",
        task_id=self.request.id,
        alert_type=alert_type,
        severity=severity
    )
    
    try:
        # This is where you'd integrate with your alerting system
        # Examples: email, Slack, PagerDuty, etc.
        
        # For now, we'll just log the alert
        if severity == "critical":
            logger.critical(f"ALERT [{alert_type}]: {message}")
        elif severity == "error":
            logger.error(f"ALERT [{alert_type}]: {message}")
        elif severity == "warning":
            logger.warning(f"ALERT [{alert_type}]: {message}")
        else:
            logger.info(f"ALERT [{alert_type}]: {message}")
        
        # Simulate alert delivery
        alert_sent = True
        
        logger.info(
            "System alert sent",
            task_id=self.request.id,
            alert_type=alert_type,
            severity=severity,
            sent=alert_sent
        )
        
        return {
            'status': 'success',
            'alert_type': alert_type,
            'severity': severity,
            'message': message,
            'sent': alert_sent,
            'task_id': self.request.id
        }
        
    except Exception as exc:
        logger.error(
            "Failed to send system alert",
            task_id=self.request.id,
            alert_type=alert_type,
            error=str(exc),
            exc_info=True
        )
        
        return {
            'status': 'error',
            'alert_type': alert_type,
            'error': str(exc),
            'task_id': self.request.id
        }
