"""
Batch Service

A service for handling bulk operations with asyncio semaphore for concurrency control.
"""

import asyncio
import logging
from typing import Any, Callable, List, Dict, Union, Optional, Awaitable
from concurrent.futures import ThreadPoolExecutor
import time

from app.core.config import get_settings
from app.core.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class BatchServiceError(Exception):
    """Base exception for BatchService."""
    pass


class BatchOperationError(BatchServiceError):
    """Exception raised if batch operation fails."""
    pass


class ConcurrencyLimitError(BatchServiceError):
    """Exception raised if concurrency limits are exceeded."""
    pass


class BatchService:
    """Service for handling bulk operations with concurrency control using asyncio semaphore."""

    def __init__(self, max_concurrency: int = 10):
        """Initialize Batch Service with specified concurrency limit.

        Args:
            max_concurrency: Maximum number of concurrent operations
        """
        if max_concurrency <= 0:
            raise ValueError("max_concurrency must be greater than 0")
            
        self.max_concurrency = max_concurrency
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self._executor = ThreadPoolExecutor(max_workers=max_concurrency, thread_name_prefix="batch")
        logger.info(f"BatchService initialized with max concurrency: {max_concurrency}")

    async def run_batch_async(self, 
                             async_fn: Callable[[Any], Awaitable[Any]], 
                             tasks: List[Any], 
                             *args, 
                             **kwargs) -> List[Any]:
        """Run multiple async tasks concurrently with a semaphore to limit concurrency.

        Args:
            async_fn: Async function to run for each task
            tasks: List of tasks to apply the function to
            *args: Additional positional arguments for the function
            **kwargs: Additional keyword arguments for the function

        Returns:
            List of results (may include exceptions if return_exceptions=True)

        Raises:
            BatchOperationError: If batch operation setup fails
        """
        if not tasks:
            logger.warning("Empty task list provided")
            return []
        
        logger.info(f"Starting async batch operation with {len(tasks)} tasks")
        start_time = time.time()

        async def semaphore_wrapped_task(task, task_index: int):
            async with self.semaphore:
                try:
                    logger.debug(f"Running async task {task_index} with function {async_fn.__name__}")
                    result = await async_fn(task, *args, **kwargs)
                    logger.debug(f"Completed async task {task_index}")
                    return result
                except Exception as e:
                    logger.warning(f"Async task {task_index} failed: {e}")
                    return e  # Return exception as result

        try:
            # Create tasks with index for better tracking
            coroutines = [semaphore_wrapped_task(task, idx) for idx, task in enumerate(tasks)]
            results = await asyncio.gather(*coroutines, return_exceptions=False)
            
            elapsed = time.time() - start_time
            logger.info(f"Async batch operation complete: {len(results)} tasks in {elapsed:.2f}s")
            return results
            
        except Exception as e:
            logger.error(f"Async batch operation failed: {e}")
            raise BatchOperationError(f"Async batch operation failed: {e}")

    async def run_batch_sync(self, 
                            sync_fn: Callable[[Any], Any], 
                            tasks: List[Any], 
                            *args, 
                            **kwargs) -> List[Any]:
        """Run multiple sync tasks concurrently using thread pool with semaphore.

        Args:
            sync_fn: Sync function to run for each task
            tasks: List of tasks to apply the function to
            *args: Additional positional arguments for the function
            **kwargs: Additional keyword arguments for the function

        Returns:
            List of results (may include exceptions if return_exceptions=True)

        Raises:
            BatchOperationError: If batch operation setup fails
        """
        if not tasks:
            logger.warning("Empty task list provided")
            return []
        
        logger.info(f"Starting sync batch operation with {len(tasks)} tasks")
        start_time = time.time()

        async def semaphore_wrapped_sync_task(task, task_index: int):
            async with self.semaphore:
                try:
                    logger.debug(f"Running sync task {task_index} with function {sync_fn.__name__}")
                    loop = asyncio.get_event_loop()
                    result = await loop.run_in_executor(
                        self._executor, 
                        lambda: sync_fn(task, *args, **kwargs)
                    )
                    logger.debug(f"Completed sync task {task_index}")
                    return result
                except Exception as e:
                    logger.warning(f"Sync task {task_index} failed: {e}")
                    return e  # Return exception as result

        try:
            # Create tasks with index for better tracking
            coroutines = [semaphore_wrapped_sync_task(task, idx) for idx, task in enumerate(tasks)]
            results = await asyncio.gather(*coroutines, return_exceptions=False)
            
            elapsed = time.time() - start_time
            logger.info(f"Sync batch operation complete: {len(results)} tasks in {elapsed:.2f}s")
            return results
            
        except Exception as e:
            logger.error(f"Sync batch operation failed: {e}")
            raise BatchOperationError(f"Sync batch operation failed: {e}")

    async def run_batch_mixed(self, 
                             operations: List[Dict[str, Any]]) -> List[Any]:
        """Run mixed batch operations (both sync and async functions).
        
        Args:
            operations: List of operation dictionaries with keys:
                       - 'function': The function to call (sync or async)
                       - 'data': The data to pass to the function
                       - 'args': Optional tuple of additional args
                       - 'kwargs': Optional dict of additional kwargs
                       - 'is_async': Boolean indicating if function is async
        
        Returns:
            List of results corresponding to the operations
            
        Raises:
            BatchOperationError: If batch operation setup fails
        """
        if not operations:
            logger.warning("Empty operations list provided")
            return []
        
        logger.info(f"Starting mixed batch operation with {len(operations)} operations")
        start_time = time.time()

        async def process_operation(op_dict: Dict[str, Any], op_index: int):
            async with self.semaphore:
                try:
                    func = op_dict['function']
                    data = op_dict['data']
                    args = op_dict.get('args', ())
                    kwargs = op_dict.get('kwargs', {})
                    is_async = op_dict.get('is_async', False)
                    
                    logger.debug(f"Processing {'async' if is_async else 'sync'} operation {op_index}")
                    
                    if is_async:
                        result = await func(data, *args, **kwargs)
                    else:
                        loop = asyncio.get_event_loop()
                        result = await loop.run_in_executor(
                            self._executor,
                            lambda: func(data, *args, **kwargs)
                        )
                    
                    logger.debug(f"Completed operation {op_index}")
                    return result
                    
                except Exception as e:
                    logger.warning(f"Operation {op_index} failed: {e}")
                    return e  # Return exception as result

        try:
            coroutines = [process_operation(op, idx) for idx, op in enumerate(operations)]
            results = await asyncio.gather(*coroutines, return_exceptions=False)
            
            elapsed = time.time() - start_time
            logger.info(f"Mixed batch operation complete: {len(results)} operations in {elapsed:.2f}s")
            return results
            
        except Exception as e:
            logger.error(f"Mixed batch operation failed: {e}")
            raise BatchOperationError(f"Mixed batch operation failed: {e}")

    def get_stats(self) -> Dict[str, Any]:
        """Get current statistics of the batch service.
        
        Returns:
            Dictionary with current statistics
        """
        return {
            "max_concurrency": self.max_concurrency,
            "available_permits": self.semaphore._value,
            "locked": self.semaphore.locked(),
            "active_tasks": self.max_concurrency - self.semaphore._value
        }

    def health_check(self) -> Dict[str, Any]:
        """Perform a health check of the batch service.

        Returns:
            Health status information
        """
        try:
            # Basic health check
            stats = self.get_stats()
            
            # Check if semaphore is functioning
            semaphore_healthy = self.semaphore is not None
            executor_healthy = self._executor is not None and not self._executor._shutdown
            
            overall_status = "healthy" if (semaphore_healthy and executor_healthy) else "unhealthy"
            
            return {
                "status": overall_status,
                "semaphore_healthy": semaphore_healthy,
                "executor_healthy": executor_healthy,
                **stats
            }
        except Exception as e:
            logger.error(f"BatchService health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    def close(self):
        """Clean up resources."""
        try:
            if self._executor:
                self._executor.shutdown(wait=False)
                logger.info("BatchService executor shut down")
        except Exception as e:
            logger.warning(f"Error closing BatchService: {e}")
    
    def __del__(self):
        """Cleanup on destruction."""
        self.close()


# Singleton instance
_batch_service_instance: Optional[BatchService] = None


def get_batch_service(max_concurrency: int = 10) -> BatchService:
    """Get or create a singleton BatchService instance.
    
    Args:
        max_concurrency: Max concurrency for new instance (ignored if instance exists)
        
    Returns:
        BatchService instance
    """
    global _batch_service_instance
    
    if _batch_service_instance is None:
        _batch_service_instance = BatchService(max_concurrency)
    
    return _batch_service_instance
