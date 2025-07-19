"""
Tasks for batch processing operations.
"""
from typing import Any, List, Dict
from celery import shared_task
from app.services.batch_service import BatchService
from app.core.logging import get_logger

logger = get_logger(__name__)


@shared_task(bind=True, acks_late=True, max_retries=3)
def process_batch_items(self, items: List[Dict[str, Any]], operation: str) -> Dict[str, Any]:
    """Process a batch of items with the specified operation.
    
    Args:
        items: List of items to process
        operation: Type of operation to perform
        
    Returns:
        dict: Batch processing results
    """
    logger.info(
        "Starting batch processing task",
        task_id=self.request.id,
        item_count=len(items),
        operation=operation
    )
    
    try:
        service = BatchService()
        
        # Process items in batch
        results = await service.process_batch(items, operation)
        
        success_count = sum(1 for r in results if r.get('status') == 'success')
        failed_count = len(results) - success_count
        
        logger.info(
            "Batch processing completed",
            task_id=self.request.id,
            total_items=len(items),
            success_count=success_count,
            failed_count=failed_count
        )
        
        return {
            'status': 'success',
            'operation': operation,
            'total_items': len(items),
            'success_count': success_count,
            'failed_count': failed_count,
            'results': results,
            'task_id': self.request.id
        }
        
    except Exception as exc:
        logger.error(
            "Batch processing failed",
            task_id=self.request.id,
            operation=operation,
            error=str(exc),
            exc_info=True
        )
        
        # Retry with exponential backoff
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
        
        return {
            'status': 'error',
            'operation': operation,
            'error': str(exc),
            'task_id': self.request.id
        }


@shared_task(bind=True, acks_late=True)
def bulk_import_data(self, data_source: str, import_config: Dict[str, Any]) -> Dict[str, Any]:
    """Import data from external sources in bulk.
    
    Args:
        data_source: Source of data to import
        import_config: Configuration for the import operation
        
    Returns:
        dict: Import operation results
    """
    logger.info(
        "Starting bulk data import",
        task_id=self.request.id,
        data_source=data_source,
        config=import_config
    )
    
    try:
        service = BatchService()
        
        # Perform bulk import
        import_results = await service.bulk_import(data_source, import_config)
        
        logger.info(
            "Bulk import completed",
            task_id=self.request.id,
            data_source=data_source,
            imported_count=import_results.get('imported_count', 0),
            failed_count=import_results.get('failed_count', 0)
        )
        
        return {
            'status': 'success',
            'data_source': data_source,
            'import_config': import_config,
            'results': import_results,
            'task_id': self.request.id
        }
        
    except Exception as exc:
        logger.error(
            "Bulk import failed",
            task_id=self.request.id,
            data_source=data_source,
            error=str(exc),
            exc_info=True
        )
        
        return {
            'status': 'error',
            'data_source': data_source,
            'error': str(exc),
            'task_id': self.request.id
        }


@shared_task(bind=True, acks_late=True)
def export_data(self, query_params: Dict[str, Any], export_format: str, destination: str) -> Dict[str, Any]:
    """Export data based on query parameters.
    
    Args:
        query_params: Parameters to filter data for export
        export_format: Format for export (json, csv, etc.)
        destination: Destination path or URL for exported data
        
    Returns:
        dict: Export operation results
    """
    logger.info(
        "Starting data export",
        task_id=self.request.id,
        export_format=export_format,
        destination=destination
    )
    
    try:
        service = BatchService()
        
        # Perform data export
        export_results = await service.export_data(query_params, export_format, destination)
        
        logger.info(
            "Data export completed",
            task_id=self.request.id,
            export_format=export_format,
            destination=destination,
            record_count=export_results.get('record_count', 0)
        )
        
        return {
            'status': 'success',
            'export_format': export_format,
            'destination': destination,
            'results': export_results,
            'task_id': self.request.id
        }
        
    except Exception as exc:
        logger.error(
            "Data export failed",
            task_id=self.request.id,
            export_format=export_format,
            destination=destination,
            error=str(exc),
            exc_info=True
        )
        
        return {
            'status': 'error',
            'export_format': export_format,
            'destination': destination,
            'error': str(exc),
            'task_id': self.request.id
        }


@shared_task(bind=True, acks_late=True)
def data_transformation(self, input_data: List[Dict[str, Any]], transformation_rules: Dict[str, Any]) -> Dict[str, Any]:
    """Apply transformation rules to input data.
    
    Args:
        input_data: Data to transform
        transformation_rules: Rules defining how to transform the data
        
    Returns:
        dict: Transformation results
    """
    logger.info(
        "Starting data transformation",
        task_id=self.request.id,
        input_count=len(input_data),
        transformation_rules=list(transformation_rules.keys())
    )
    
    try:
        service = BatchService()
        
        # Apply transformations
        transformed_data = await service.transform_data(input_data, transformation_rules)
        
        logger.info(
            "Data transformation completed",
            task_id=self.request.id,
            input_count=len(input_data),
            output_count=len(transformed_data)
        )
        
        return {
            'status': 'success',
            'input_count': len(input_data),
            'output_count': len(transformed_data),
            'transformed_data': transformed_data,
            'task_id': self.request.id
        }
        
    except Exception as exc:
        logger.error(
            "Data transformation failed",
            task_id=self.request.id,
            error=str(exc),
            exc_info=True
        )
        
        return {
            'status': 'error',
            'input_count': len(input_data),
            'error': str(exc),
            'task_id': self.request.id
        }
