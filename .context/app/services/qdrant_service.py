"""
Enhanced Qdrant Service

Improved version with type hints, granular exceptions, retry logic and better error handling.
"""

import asyncio
import logging
import time
from functools import lru_cache, wraps
from typing import Any, Dict, List, Optional, Tuple, Union
from uuid import UUID

from qdrant_client import QdrantClient, models
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse
from app.core.config import get_settings
from app.core.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class QdrantServiceError(Exception):
    """Base exception for QdrantService."""
    pass


class ConnectionError(QdrantServiceError):
    """Exception raised when connection to Qdrant fails."""
    pass


class CollectionNotFoundError(QdrantServiceError):
    """Exception raised when specified collection does not exist."""
    pass


class PointNotFoundError(QdrantServiceError):
    """Exception raised when specified point/entry does not exist."""
    pass


class InvalidVectorError(QdrantServiceError):
    """Exception raised when vector data is invalid."""
    pass


class ConfigurationError(QdrantServiceError):
    """Exception raised when service is misconfigured."""
    pass


class RetryExhaustedError(QdrantServiceError):
    """Exception raised when retry attempts are exhausted."""
    pass


def with_retry(max_retries: int = 3, delay: float = 1.0, backoff: float = 2.0):
    """Decorator for retrying operations with exponential backoff."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except (ConnectionError, ResponseHandlingException, UnexpectedResponse) as e:
                    last_exception = e
                    if attempt == max_retries:
                        break
                    
                    logger.warning(f"Attempt {attempt + 1} failed for {func.__name__}: {e}. "
                                 f"Retrying in {current_delay}s...")
                    time.sleep(current_delay)
                    current_delay *= backoff
                except Exception as e:
                    # Don't retry for non-connection errors
                    raise
            
            raise RetryExhaustedError(f"Max retries ({max_retries}) exhausted for {func.__name__}: {last_exception}")
        return wrapper
    return decorator


class QdrantService:
    """Enhanced Qdrant service with robust error handling and retry logic."""
    
    def __init__(self, 
                 url: Optional[str] = None, 
                 api_key: Optional[str] = None,
                 timeout: float = 120.0,
                 prefer_grpc: bool = False):
        """Initialize Qdrant service.
        
        Args:
            url: Qdrant server URL (defaults to settings.QDRANT_URL)
            api_key: Qdrant API key (defaults to settings.QDRANT_KEY)
            timeout: Request timeout in seconds
            prefer_grpc: Whether to prefer gRPC over HTTP
        """
        self.url = url or settings.QDRANT_URL
        self.api_key = api_key or settings.QDRANT_KEY
        self.timeout = timeout
        
        # Auto-detect protocol and disable gRPC for HTTPS URLs
        if self.url and self.url.startswith('https://'):
            self.prefer_grpc = False
            logger.info("Detected HTTPS URL, disabling gRPC and using HTTP REST API")
        else:
            self.prefer_grpc = prefer_grpc
        
        if not self.url or not self.api_key:
            raise ConfigurationError("QDRANT_URL and QDRANT_KEY must be provided")
        
        self._client = None
        logger.info("QdrantService initialized")
    
    @property
    def client(self) -> QdrantClient:
        """Get or create Qdrant client instance."""
        if self._client is None:
            try:
                # Force HTTP for HTTPS URLs to avoid gRPC issues
                if self.url.startswith('https://'):
                    self._client = QdrantClient(
                        url=self.url.rstrip("/"),
                        api_key=self.api_key,
                        prefer_grpc=False,
                        timeout=self.timeout,
                        # Explicitly disable gRPC for HTTPS
                        port=None,
                        grpc_port=None
                    )
                else:
                    self._client = QdrantClient(
                        url=self.url.rstrip("/"),
                        api_key=self.api_key,
                        prefer_grpc=self.prefer_grpc,
                        timeout=self.timeout
                    )
                logger.debug("Qdrant client created successfully")
            except Exception as e:
                logger.error(f"Failed to create Qdrant client: {e}")
                raise ConnectionError(f"Failed to connect to Qdrant: {e}")
        return self._client
    
    @with_retry(max_retries=3)
    def search(self, 
               vector: List[float], 
               collection_name: str,
               limit: int = 5,
               score_threshold: Optional[float] = None,
               filter_conditions: Optional[models.Filter] = None,
               with_payload: bool = True,
               with_vectors: bool = False) -> List[models.ScoredPoint]:
        """Search for similar vectors in a collection.
        
        Args:
            vector: Query vector
            collection_name: Name of the collection to search in
            limit: Maximum number of results to return
            score_threshold: Minimum score threshold for results
            filter_conditions: Optional filter conditions
            with_payload: Whether to include payload in results
            with_vectors: Whether to include vectors in results
            
        Returns:
            List of scored points
            
        Raises:
            InvalidVectorError: If vector is invalid
            CollectionNotFoundError: If collection doesn't exist
            ConnectionError: If connection fails
        """
        if not vector or not isinstance(vector, list):
            raise InvalidVectorError("Vector must be a non-empty list")
        
        try:
            logger.debug(f"Searching in collection '{collection_name}' with vector of size {len(vector)}")
            
            search_params = {
                "collection_name": collection_name,
                "query_vector": vector,
                "limit": limit,
                "with_payload": with_payload,
                "with_vectors": with_vectors,
            }
            
            if score_threshold is not None:
                search_params["score_threshold"] = score_threshold
                
            if filter_conditions is not None:
                search_params["query_filter"] = filter_conditions
            
            results = self.client.search(**search_params)
            
            logger.info(f"Search completed: found {len(results)} results in '{collection_name}'")
            return results
            
        except Exception as e:
            if "not found" in str(e).lower():
                raise CollectionNotFoundError(f"Collection '{collection_name}' not found")
            logger.error(f"Search failed: {e}")
            raise ConnectionError(f"Search operation failed: {e}")
    
    @with_retry(max_retries=3)
    def retrieve_point(self, 
                      collection_name: str,
                      point_id: Union[str, UUID, int],
                      with_payload: bool = True,
                      with_vectors: bool = True) -> Tuple[List[float], Optional[Dict[str, Any]]]:
        """Retrieve a specific point by ID.
        
        Args:
            collection_name: Name of the collection
            point_id: ID of the point to retrieve
            with_payload: Whether to include payload
            with_vectors: Whether to include vector
            
        Returns:
            Tuple of (vector, payload)
            
        Raises:
            PointNotFoundError: If point doesn't exist
            CollectionNotFoundError: If collection doesn't exist
        """
        try:
            logger.debug(f"Retrieving point '{point_id}' from collection '{collection_name}'")
            
            points = self.client.retrieve(
                collection_name=collection_name,
                ids=[point_id],
                with_payload=with_payload,
                with_vectors=with_vectors
            )
            
            if not points:
                raise PointNotFoundError(f"Point '{point_id}' not found in collection '{collection_name}'")
            
            point = points[0]
            logger.debug(f"Successfully retrieved point '{point_id}'")
            
            return point.vector, point.payload
            
        except PointNotFoundError:
            raise
        except Exception as e:
            if "not found" in str(e).lower():
                if "collection" in str(e).lower():
                    raise CollectionNotFoundError(f"Collection '{collection_name}' not found")
                else:
                    raise PointNotFoundError(f"Point '{point_id}' not found")
            logger.error(f"Point retrieval failed: {e}")
            raise ConnectionError(f"Retrieve operation failed: {e}")
    
    @with_retry(max_retries=3)
    def scroll_collection(self, 
                         collection_name: str,
                         filter_conditions: Optional[models.Filter] = None,
                         limit: int = 100,
                         offset: Optional[Union[str, UUID, int]] = None,
                         with_payload: bool = True,
                         with_vectors: bool = True) -> Tuple[List[models.Record], Optional[Union[str, int]]]:
        """Scroll through collection points with optional filtering.
        
        Args:
            collection_name: Name of the collection
            filter_conditions: Optional filter conditions
            limit: Maximum number of points to return
            offset: Offset for pagination
            with_payload: Whether to include payload
            with_vectors: Whether to include vectors
            
        Returns:
            Tuple of (points, next_offset)
            
        Raises:
            CollectionNotFoundError: If collection doesn't exist
        """
        try:
            logger.debug(f"Scrolling collection '{collection_name}' with limit {limit}")
            
            scroll_params = {
                "collection_name": collection_name,
                "limit": limit,
                "with_payload": with_payload,
                "with_vectors": with_vectors
            }
            
            if filter_conditions:
                scroll_params["scroll_filter"] = filter_conditions
                
            if offset:
                scroll_params["offset"] = offset
            
            points, next_offset = self.client.scroll(**scroll_params)
            
            logger.info(f"Scrolled {len(points)} points from collection '{collection_name}'")
            return points, next_offset
            
        except Exception as e:
            if "not found" in str(e).lower():
                raise CollectionNotFoundError(f"Collection '{collection_name}' not found")
            logger.error(f"Scroll operation failed: {e}")
            raise ConnectionError(f"Scroll operation failed: {e}")
    
    @with_retry(max_retries=3)
    def upsert_points(self, 
                     collection_name: str,
                     points: List[models.PointStruct],
                     wait: bool = True) -> models.UpdateResult:
        """Insert or update points in a collection.
        
        Args:
            collection_name: Name of the collection
            points: List of points to upsert
            wait: Whether to wait for operation to complete
            
        Returns:
            Update result
            
        Raises:
            CollectionNotFoundError: If collection doesn't exist
            InvalidVectorError: If point data is invalid
        """
        if not points:
            raise InvalidVectorError("Points list cannot be empty")
        
        try:
            logger.debug(f"Upserting {len(points)} points to collection '{collection_name}'")
            
            result = self.client.upsert(
                collection_name=collection_name,
                points=points,
                wait=wait
            )
            
            logger.info(f"Successfully upserted {len(points)} points to '{collection_name}'")
            return result
            
        except Exception as e:
            if "not found" in str(e).lower():
                raise CollectionNotFoundError(f"Collection '{collection_name}' not found")
            logger.error(f"Upsert operation failed: {e}")
            raise ConnectionError(f"Upsert operation failed: {e}")
    
    @with_retry(max_retries=3)
    def delete_points(self, 
                     collection_name: str,
                     point_ids: List[Union[str, UUID, int]],
                     wait: bool = True) -> models.UpdateResult:
        """Delete points from a collection.
        
        Args:
            collection_name: Name of the collection
            point_ids: List of point IDs to delete
            wait: Whether to wait for operation to complete
            
        Returns:
            Update result
            
        Raises:
            CollectionNotFoundError: If collection doesn't exist
        """
        if not point_ids:
            raise ValueError("Point IDs list cannot be empty")
        
        try:
            logger.debug(f"Deleting {len(point_ids)} points from collection '{collection_name}'")
            
            result = self.client.delete(
                collection_name=collection_name,
                points_selector=point_ids,
                wait=wait
            )
            
            logger.info(f"Successfully deleted {len(point_ids)} points from '{collection_name}'")
            return result
            
        except Exception as e:
            if "not found" in str(e).lower():
                raise CollectionNotFoundError(f"Collection '{collection_name}' not found")
            logger.error(f"Delete operation failed: {e}")
            raise ConnectionError(f"Delete operation failed: {e}")
    
    def health_check(self) -> Dict[str, Any]:
        """Perform a health check of the Qdrant service.
        
        Returns:
            Health status information
        """
        try:
            # Test connection by getting server info
            info = self.client.get_cluster_info()
            
            return {
                "status": "healthy",
                "connected": True,
                "cluster_info": info,
                "url": self.url,
                "prefer_grpc": self.prefer_grpc
            }
        except Exception as e:
            logger.error(f"Qdrant health check failed: {e}")
            return {
                "status": "unhealthy",
                "connected": False,
                "error": str(e),
                "url": self.url
            }
    
    def close(self):
        """Close the Qdrant client connection."""
        if self._client:
            try:
                self._client.close()
                logger.info("Qdrant client connection closed")
            except Exception as e:
                logger.warning(f"Error closing Qdrant client: {e}")
            finally:
                self._client = None


# Singleton instance
_qdrant_service_instance: Optional[QdrantService] = None


def get_qdrant_service() -> QdrantService:
    """Get or create a singleton QdrantService instance."""
    global _qdrant_service_instance
    
    if _qdrant_service_instance is None:
        _qdrant_service_instance = QdrantService()
    
    return _qdrant_service_instance
