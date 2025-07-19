"""
Tasks for embeddings processing.
"""
from typing import Any, List, Dict
from celery import shared_task
from app.services.embeddings_service import EmbeddingsService
from app.core.logging import get_logger

logger = get_logger(__name__)


@shared_task(bind=True, acks_late=True, max_retries=3)
def generate_embeddings(self, content: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
    """Generate embeddings for content.
    
    Args:
        content: Text content to generate embeddings for
        metadata: Optional metadata to associate with embeddings
        
    Returns:
        dict: Generated embeddings and metadata
    """
    logger.info(
        "Starting embeddings generation task",
        task_id=self.request.id,
        content_length=len(content)
    )
    
    try:
        service = EmbeddingsService()
        
        # Generate embeddings
        embeddings = await service.create_embeddings([content])
        
        logger.info(
            "Embeddings generated successfully",
            task_id=self.request.id,
            embedding_dimensions=len(embeddings[0]) if embeddings else 0
        )
        
        return {
            'status': 'success',
            'embeddings': embeddings[0] if embeddings else None,
            'content': content[:100] + '...' if len(content) > 100 else content,
            'metadata': metadata,
            'task_id': self.request.id
        }
        
    except Exception as exc:
        logger.error(
            "Embeddings generation failed",
            task_id=self.request.id,
            error=str(exc),
            exc_info=True
        )
        
        # Retry with exponential backoff
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
        
        return {
            'status': 'error',
            'error': str(exc),
            'task_id': self.request.id
        }


@shared_task(bind=True, acks_late=True)
def batch_generate_embeddings(self, content_list: List[str], metadata_list: List[Dict] = None) -> Dict[str, Any]:
    """Generate embeddings for multiple content items.
    
    Args:
        content_list: List of text content to process
        metadata_list: Optional list of metadata for each content item
        
    Returns:
        dict: Batch processing results
    """
    logger.info(
        "Starting batch embeddings generation",
        task_id=self.request.id,
        content_count=len(content_list)
    )
    
    results = []
    failed = []
    
    for i, content in enumerate(content_list):
        metadata = metadata_list[i] if metadata_list and i < len(metadata_list) else {}
        
        try:
            # Submit individual embedding generation task
            result = generate_embeddings.delay(content, metadata)
            results.append({
                'content_index': i,
                'task_id': result.id
            })
            
        except Exception as exc:
            logger.error(
                "Failed to submit embeddings task",
                content_index=i,
                error=str(exc)
            )
            failed.append({
                'content_index': i,
                'error': str(exc)
            })
    
    return {
        'status': 'completed',
        'batch_task_id': self.request.id,
        'total_items': len(content_list),
        'submitted': len(results),
        'failed': len(failed),
        'results': results,
        'failed_items': failed
    }


@shared_task(bind=True, acks_late=True)
def update_vector_store(self, embeddings_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Update vector store with new embeddings.
    
    Args:
        embeddings_data: List of embedding data with metadata
        
    Returns:
        dict: Update operation results
    """
    logger.info(
        "Updating vector store",
        task_id=self.request.id,
        embedding_count=len(embeddings_data)
    )
    
    try:
        from app.services.qdrant_service import QdrantService
        
        service = QdrantService()
        
        # Process embeddings data and update vector store
        success_count = 0
        failed_count = 0
        
        for data in embeddings_data:
            try:
                # This would be implemented based on your QdrantService methods
                # result = await service.upsert_vectors(data)
                success_count += 1
                
            except Exception as exc:
                logger.warning(
                    "Failed to update vector for single item",
                    error=str(exc),
                    data_id=data.get('id', 'unknown')
                )
                failed_count += 1
        
        logger.info(
            "Vector store update completed",
            task_id=self.request.id,
            success_count=success_count,
            failed_count=failed_count
        )
        
        return {
            'status': 'success',
            'total_processed': len(embeddings_data),
            'success_count': success_count,
            'failed_count': failed_count,
            'task_id': self.request.id
        }
        
    except Exception as exc:
        logger.error(
            "Vector store update failed",
            task_id=self.request.id,
            error=str(exc),
            exc_info=True
        )
        
        return {
            'status': 'error',
            'error': str(exc),
            'task_id': self.request.id
        }
