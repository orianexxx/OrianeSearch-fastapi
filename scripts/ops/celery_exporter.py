#!/usr/bin/env python3
"""
Celery Task Metrics Exporter for OrianeSearch

This script provides Prometheus metrics for Celery tasks, including:
- Task queue lengths
- Task execution times
- Task success/failure rates
- Worker status

Usage: python3 celery_exporter.py [--port 9540] [--interval 30]
"""

import argparse
import time
import logging
from typing import Dict, List, Any
from datetime import datetime
import json

# Prometheus client for metrics
try:
    from prometheus_client import start_http_server, Gauge, Counter, Histogram, Info
    from prometheus_client.core import CollectorRegistry
except ImportError:
    print("prometheus_client is required. Install with: pip install prometheus-client")
    exit(1)

# Celery for task monitoring
try:
    from celery import Celery
    from celery.events.state import State
    from celery.events import EventReceiver
except ImportError:
    print("celery is required. Install with: pip install celery")
    exit(1)

# Redis for broker stats
try:
    import redis
except ImportError:
    print("redis is required. Install with: pip install redis")
    exit(1)

# Configuration
DEFAULT_PORT = 9540
DEFAULT_INTERVAL = 30

# Prometheus metrics
registry = CollectorRegistry()

# Celery queue metrics
celery_queue_length = Gauge(
    'celery_queue_length',
    'Number of tasks in Celery queues',
    ['queue'],
    registry=registry
)

celery_active_tasks = Gauge(
    'celery_active_tasks',
    'Number of active Celery tasks',
    ['worker', 'queue'],
    registry=registry
)

celery_task_duration = Histogram(
    'celery_task_duration_seconds',
    'Duration of Celery task execution',
    ['task', 'queue', 'status'],
    registry=registry
)

celery_task_total = Counter(
    'celery_task_total',
    'Total number of Celery tasks processed',
    ['task', 'queue', 'status'],
    registry=registry
)

celery_worker_online = Gauge(
    'celery_worker_online',
    'Number of online Celery workers',
    ['worker'],
    registry=registry
)

celery_worker_load = Gauge(
    'celery_worker_load',
    'Current load of Celery workers',
    ['worker'],
    registry=registry
)

celery_broker_info = Info(
    'celery_broker_info',
    'Information about Celery broker',
    registry=registry
)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CeleryMetricsExporter:
    """Exporter for Celery metrics to Prometheus."""
    
    def __init__(self, broker_url: str, result_backend: str = None):
        """Initialize the Celery metrics exporter.
        
        Args:
            broker_url: Celery broker URL
            result_backend: Celery result backend URL (optional)
        """
        self.broker_url = broker_url
        self.result_backend = result_backend
        
        # Initialize Celery app for monitoring
        self.celery_app = Celery('metrics_exporter')
        self.celery_app.conf.update(
            broker_url=broker_url,
            result_backend=result_backend,
            task_serializer='json',
            accept_content=['json'],
            result_serializer='json',
            timezone='UTC',
            enable_utc=True,
        )
        
        # Initialize Redis client for broker stats
        try:
            self.redis_client = redis.from_url(broker_url)
            self.redis_available = True
        except Exception as e:
            logger.warning(f"Redis client initialization failed: {e}")
            self.redis_available = False
        
        # Task state tracking
        self.state = State()
        self.task_stats = {}
        
        logger.info("Celery metrics exporter initialized")
    
    def collect_queue_metrics(self):
        """Collect metrics about Celery queues."""
        if not self.redis_available:
            return
        
        try:
            # Get queue lengths
            inspect = self.celery_app.control.inspect()
            
            # Get active queues
            active_queues = inspect.active_queues()
            if active_queues:
                for worker, queues in active_queues.items():
                    for queue_info in queues:
                        queue_name = queue_info['name']
                        
                        # Get queue length from Redis
                        queue_key = f"celery:{queue_name}"
                        try:
                            queue_length = self.redis_client.llen(queue_key)
                            celery_queue_length.labels(queue=queue_name).set(queue_length)
                        except Exception as e:
                            logger.warning(f"Failed to get queue length for {queue_name}: {e}")
            
            # Get active tasks
            active_tasks = inspect.active()
            if active_tasks:
                # Reset active tasks gauge
                celery_active_tasks._metrics.clear()
                
                for worker, tasks in active_tasks.items():
                    worker_name = worker.split('@')[1] if '@' in worker else worker
                    
                    # Count tasks by queue
                    queue_counts = {}
                    for task in tasks:
                        queue_name = task.get('delivery_info', {}).get('routing_key', 'default')
                        queue_counts[queue_name] = queue_counts.get(queue_name, 0) + 1
                    
                    for queue_name, count in queue_counts.items():
                        celery_active_tasks.labels(worker=worker_name, queue=queue_name).set(count)
            
            logger.debug("Queue metrics collected successfully")
            
        except Exception as e:
            logger.error(f"Failed to collect queue metrics: {e}")
    
    def collect_worker_metrics(self):
        """Collect metrics about Celery workers."""
        try:
            inspect = self.celery_app.control.inspect()
            
            # Get worker stats
            stats = inspect.stats()
            if stats:
                for worker, worker_stats in stats.items():
                    worker_name = worker.split('@')[1] if '@' in worker else worker
                    
                    # Worker online status
                    celery_worker_online.labels(worker=worker_name).set(1)
                    
                    # Worker load (based on active tasks)
                    pool = worker_stats.get('pool', {})
                    max_concurrency = pool.get('max-concurrency', 1)
                    processes = pool.get('processes', [])
                    active_processes = len([p for p in processes if p])
                    
                    load = active_processes / max_concurrency if max_concurrency > 0 else 0
                    celery_worker_load.labels(worker=worker_name).set(load)
            
            # Mark offline workers
            active_workers = inspect.active()
            registered_workers = inspect.registered()
            
            if registered_workers and active_workers:
                for worker in registered_workers:
                    worker_name = worker.split('@')[1] if '@' in worker else worker
                    if worker not in active_workers:
                        celery_worker_online.labels(worker=worker_name).set(0)
            
            logger.debug("Worker metrics collected successfully")
            
        except Exception as e:
            logger.error(f"Failed to collect worker metrics: {e}")
    
    def collect_broker_info(self):
        """Collect information about the Celery broker."""
        try:
            broker_info = {
                'broker_url': self.broker_url.split('://')[0] if '://' in self.broker_url else 'unknown',
                'result_backend': self.result_backend.split('://')[0] if self.result_backend and '://' in self.result_backend else 'none',
                'exporter_version': '1.0.0',
                'last_updated': datetime.utcnow().isoformat()
            }
            
            # Add Redis-specific info
            if self.redis_available:
                try:
                    info = self.redis_client.info()
                    broker_info.update({
                        'redis_version': info.get('redis_version', 'unknown'),
                        'redis_mode': info.get('redis_mode', 'standalone'),
                        'redis_memory_usage': str(info.get('used_memory', 0)),
                        'redis_connected_clients': str(info.get('connected_clients', 0))
                    })
                except Exception as e:
                    logger.warning(f"Failed to get Redis info: {e}")
            
            celery_broker_info.info(broker_info)
            logger.debug("Broker info collected successfully")
            
        except Exception as e:
            logger.error(f"Failed to collect broker info: {e}")
    
    def process_task_events(self):
        """Process Celery task events for metrics."""
        try:
            # This would typically be run in a separate thread
            # to continuously process events
            with self.celery_app.connection() as connection:
                receiver = EventReceiver(connection, handlers={
                    'task-sent': self._on_task_sent,
                    'task-received': self._on_task_received,
                    'task-started': self._on_task_started,
                    'task-succeeded': self._on_task_succeeded,
                    'task-failed': self._on_task_failed,
                    'task-rejected': self._on_task_rejected,
                    'task-revoked': self._on_task_revoked,
                })
                
                # Capture events for a short time
                receiver.capture(limit=None, timeout=1.0, wakeup=True)
                
        except Exception as e:
            logger.error(f"Failed to process task events: {e}")
    
    def _on_task_sent(self, event):
        """Handle task sent event."""
        task_id = event['uuid']
        task_name = event['name']
        queue = event.get('routing_key', 'default')
        
        self.task_stats[task_id] = {
            'name': task_name,
            'queue': queue,
            'sent_time': event['timestamp'],
            'status': 'sent'
        }
    
    def _on_task_received(self, event):
        """Handle task received event."""
        task_id = event['uuid']
        if task_id in self.task_stats:
            self.task_stats[task_id]['received_time'] = event['timestamp']
            self.task_stats[task_id]['status'] = 'received'
    
    def _on_task_started(self, event):
        """Handle task started event."""
        task_id = event['uuid']
        if task_id in self.task_stats:
            self.task_stats[task_id]['started_time'] = event['timestamp']
            self.task_stats[task_id]['status'] = 'started'
    
    def _on_task_succeeded(self, event):
        """Handle task succeeded event."""
        task_id = event['uuid']
        if task_id in self.task_stats:
            task_info = self.task_stats[task_id]
            task_name = task_info['name']
            queue = task_info['queue']
            
            # Calculate duration
            if 'started_time' in task_info:
                duration = event['timestamp'] - task_info['started_time']
                celery_task_duration.labels(
                    task=task_name, queue=queue, status='success'
                ).observe(duration)
            
            # Increment success counter
            celery_task_total.labels(
                task=task_name, queue=queue, status='success'
            ).inc()
            
            # Clean up
            del self.task_stats[task_id]
    
    def _on_task_failed(self, event):
        """Handle task failed event."""
        task_id = event['uuid']
        if task_id in self.task_stats:
            task_info = self.task_stats[task_id]
            task_name = task_info['name']
            queue = task_info['queue']
            
            # Calculate duration if available
            if 'started_time' in task_info:
                duration = event['timestamp'] - task_info['started_time']
                celery_task_duration.labels(
                    task=task_name, queue=queue, status='failed'
                ).observe(duration)
            
            # Increment failure counter
            celery_task_total.labels(
                task=task_name, queue=queue, status='failed'
            ).inc()
            
            # Clean up
            del self.task_stats[task_id]
    
    def _on_task_rejected(self, event):
        """Handle task rejected event."""
        task_id = event['uuid']
        if task_id in self.task_stats:
            task_info = self.task_stats[task_id]
            task_name = task_info['name']
            queue = task_info['queue']
            
            # Increment rejection counter
            celery_task_total.labels(
                task=task_name, queue=queue, status='rejected'
            ).inc()
            
            # Clean up
            del self.task_stats[task_id]
    
    def _on_task_revoked(self, event):
        """Handle task revoked event."""
        task_id = event['uuid']
        if task_id in self.task_stats:
            task_info = self.task_stats[task_id]
            task_name = task_info['name']
            queue = task_info['queue']
            
            # Increment revocation counter
            celery_task_total.labels(
                task=task_name, queue=queue, status='revoked'
            ).inc()
            
            # Clean up
            del self.task_stats[task_id]
    
    def collect_all_metrics(self):
        """Collect all available metrics."""
        logger.info("Collecting Celery metrics...")
        
        self.collect_queue_metrics()
        self.collect_worker_metrics()
        self.collect_broker_info()
        self.process_task_events()
        
        logger.info("Metrics collection completed")
    
    def run(self, port: int, interval: int):
        """Run the metrics exporter.
        
        Args:
            port: Port to serve metrics on
            interval: Collection interval in seconds
        """
        logger.info(f"Starting Celery metrics exporter on port {port}")
        logger.info(f"Metrics collection interval: {interval} seconds")
        
        # Start Prometheus HTTP server
        start_http_server(port, registry=registry)
        
        # Initial collection
        self.collect_all_metrics()
        
        # Continuous collection
        try:
            while True:
                time.sleep(interval)
                self.collect_all_metrics()
        except KeyboardInterrupt:
            logger.info("Shutting down metrics exporter...")
        except Exception as e:
            logger.error(f"Metrics exporter error: {e}")
            raise


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Celery Metrics Exporter for Prometheus'
    )
    parser.add_argument(
        '--port', type=int, default=DEFAULT_PORT,
        help=f'Port to serve metrics on (default: {DEFAULT_PORT})'
    )
    parser.add_argument(
        '--interval', type=int, default=DEFAULT_INTERVAL,
        help=f'Collection interval in seconds (default: {DEFAULT_INTERVAL})'
    )
    parser.add_argument(
        '--broker-url', required=True,
        help='Celery broker URL (e.g., redis://localhost:6379/0)'
    )
    parser.add_argument(
        '--result-backend',
        help='Celery result backend URL (optional)'
    )
    parser.add_argument(
        '--log-level', default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Log level (default: INFO)'
    )
    
    args = parser.parse_args()
    
    # Configure logging
    logging.getLogger().setLevel(getattr(logging, args.log_level))
    
    # Create and run exporter
    exporter = CeleryMetricsExporter(
        broker_url=args.broker_url,
        result_backend=args.result_backend
    )
    
    try:
        exporter.run(port=args.port, interval=args.interval)
    except Exception as e:
        logger.error(f"Exporter failed: {e}")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
