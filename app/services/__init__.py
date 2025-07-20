"""
Service layer for business logic.

This module provides enhanced service classes with improved error handling,
type hints, and async support for:
- Embeddings processing (sync/async)
- Video processing (scene frames & border cropping)
- Qdrant operations (with retry logic)
- S3 operations (with signed URLs)
- Batch operations (with concurrency control)
"""

from .embeddings_service import EmbeddingsService, EmbeddingsServiceError, ProcessingError as EmbeddingProcessingError, ConfigurationError as EmbeddingConfigurationError
from .video_processing_service import VideoProcessingService, VideoProcessingServiceError, ProcessingError as VideoProcessingError, ConfigurationError as VideoConfigurationError, InvalidInputError
from .qdrant_service import QdrantService, QdrantServiceError, ConnectionError as QdrantConnectionError, CollectionNotFoundError, PointNotFoundError, InvalidVectorError, RetryExhaustedError, get_qdrant_service
from .s3_service import S3Service, S3ServiceError, UploadError, URLGenerationError, ConfigurationError as S3ConfigurationError, get_s3_service
from .batch_service import BatchService, BatchServiceError, BatchOperationError, ConcurrencyLimitError, get_batch_service
# from .item_service import ItemService  # TODO: Create this service

__all__ = [
    # Embeddings Service
    "EmbeddingsService",
    "EmbeddingsServiceError",
    "EmbeddingProcessingError",
    "EmbeddingConfigurationError",
    
    # Video Processing Service
    "VideoProcessingService",
    "VideoProcessingServiceError",
    "VideoProcessingError",
    "VideoConfigurationError",
    "InvalidInputError",
    
    # Qdrant Service
    "QdrantService",
    "QdrantServiceError",
    "QdrantConnectionError",
    "CollectionNotFoundError",
    "PointNotFoundError",
    "InvalidVectorError",
    "RetryExhaustedError",
    "get_qdrant_service",
    
    # S3 Service
    "S3Service",
    "S3ServiceError",
    "UploadError",
    "URLGenerationError",
    "S3ConfigurationError",
    "get_s3_service",
    
    # Batch Service
    "BatchService",
    "BatchServiceError",
    "BatchOperationError",
    "ConcurrencyLimitError",
    "get_batch_service",
    
    # Item Service (TODO: implement)
    # "ItemService",
]
