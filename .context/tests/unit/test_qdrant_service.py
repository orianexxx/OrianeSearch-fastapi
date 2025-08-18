import pytest
import time
from unittest.mock import patch, MagicMock
from uuid import uuid4

from qdrant_client import models
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse

from app.services.qdrant_service import (
    QdrantService,
    QdrantServiceError,
    ConnectionError,
    CollectionNotFoundError,
    PointNotFoundError,
    InvalidVectorError,
    ConfigurationError,
    RetryExhaustedError,
    with_retry
)


class TestQdrantService:
    """Test suite for QdrantService."""
    
    @pytest.fixture
    def mock_settings(self):
        """Mock settings for QdrantService."""
        with patch('app.services.qdrant_service.settings') as mock:
            mock.QDRANT_URL = "http://test-qdrant:6333"
            mock.QDRANT_KEY = "test-api-key"
            yield mock
    
    @pytest.fixture
    def mock_client(self):
        """Mock Qdrant client."""
        with patch('app.services.qdrant_service.QdrantClient') as mock:
            mock_instance = MagicMock()
            mock.return_value = mock_instance
            yield mock_instance
    
    @pytest.fixture
    def qdrant_service(self, mock_settings, mock_client):
        """Create QdrantService instance with mocked dependencies."""
        service = QdrantService()
        service._client = mock_client
        return service
    
    def test_qdrant_service_initialization_success(self, mock_settings):
        """Test successful QdrantService initialization."""
        service = QdrantService()
        
        assert service.url == "http://test-qdrant:6333"
        assert service.api_key == "test-api-key"
        assert service.timeout == 30.0
        assert service.prefer_grpc is True
    
    def test_qdrant_service_initialization_with_params(self):
        """Test QdrantService initialization with custom parameters."""
        service = QdrantService(
            url="http://custom:6333",
            api_key="custom-key",
            timeout=60.0,
            prefer_grpc=False
        )
        
        assert service.url == "http://custom:6333"
        assert service.api_key == "custom-key"
        assert service.timeout == 60.0
        assert service.prefer_grpc is False
    
    def test_qdrant_service_initialization_missing_config(self):
        """Test QdrantService initialization failure with missing config."""
        with patch('app.services.qdrant_service.settings') as mock:
            mock.QDRANT_URL = None
            mock.QDRANT_KEY = None
            
            with pytest.raises(ConfigurationError, match="QDRANT_URL and QDRANT_KEY must be provided"):
                QdrantService()
    
    def test_client_property_lazy_initialization(self, mock_settings):
        """Test lazy initialization of Qdrant client."""
        with patch('app.services.qdrant_service.QdrantClient') as mock_client_class:
            mock_instance = MagicMock()
            mock_client_class.return_value = mock_instance
            
            service = QdrantService()
            
            # Client should be None initially
            assert service._client is None
            
            # Accessing client should initialize it
            client = service.client
            
            assert client == mock_instance
            mock_client_class.assert_called_once_with(
                url="http://test-qdrant:6333",
                api_key="test-api-key",
                prefer_grpc=True,
                timeout=30.0
            )
    
    def test_client_property_initialization_failure(self, mock_settings):
        """Test client property with initialization failure."""
        with patch('app.services.qdrant_service.QdrantClient') as mock_client_class:
            mock_client_class.side_effect = Exception("Connection failed")
            
            service = QdrantService()
            
            with pytest.raises(ConnectionError, match="Failed to connect to Qdrant"):
                _ = service.client
    
    def test_search_success(self, qdrant_service, mock_client):
        """Test successful vector search."""
        # Mock search result
        mock_point = MagicMock()
        mock_point.id = "test-id"
        mock_point.score = 0.95
        mock_point.payload = {"key": "value"}
        mock_client.search.return_value = [mock_point]
        
        vector = [0.1, 0.2, 0.3]
        results = qdrant_service.search(vector, "test_collection")
        
        assert len(results) == 1
        assert results[0] == mock_point
        mock_client.search.assert_called_once_with(
            collection_name="test_collection",
            query_vector=vector,
            limit=5,
            with_payload=True,
            with_vectors=False
        )
    
    def test_search_with_parameters(self, qdrant_service, mock_client):
        """Test search with custom parameters."""
        mock_client.search.return_value = []
        filter_conditions = models.Filter()
        
        vector = [0.1, 0.2, 0.3]
        qdrant_service.search(
            vector=vector,
            collection_name="test_collection",
            limit=10,
            score_threshold=0.8,
            filter_conditions=filter_conditions,
            with_payload=False,
            with_vectors=True
        )
        
        mock_client.search.assert_called_once_with(
            collection_name="test_collection",
            query_vector=vector,
            limit=10,
            with_payload=False,
            with_vectors=True,
            score_threshold=0.8,
            query_filter=filter_conditions
        )
    
    def test_search_invalid_vector(self, qdrant_service):
        """Test search with invalid vector."""
        with pytest.raises(InvalidVectorError, match="Vector must be a non-empty list"):
            qdrant_service.search([], "test_collection")
            
        with pytest.raises(InvalidVectorError, match="Vector must be a non-empty list"):
            qdrant_service.search(None, "test_collection")
    
    def test_search_collection_not_found(self, qdrant_service, mock_client):
        """Test search with non-existent collection."""
        mock_client.search.side_effect = Exception("Collection not found")
        
        with pytest.raises(CollectionNotFoundError, match="Collection 'test_collection' not found"):
            qdrant_service.search([0.1, 0.2, 0.3], "test_collection")
    
    def test_search_connection_error(self, qdrant_service, mock_client):
        """Test search with connection error."""
        mock_client.search.side_effect = Exception("Connection timeout")
        
        with pytest.raises(ConnectionError, match="Search operation failed"):
            qdrant_service.search([0.1, 0.2, 0.3], "test_collection")
    
    def test_retrieve_point_success(self, qdrant_service, mock_client):
        """Test successful point retrieval."""
        mock_point = MagicMock()
        mock_point.vector = [0.1, 0.2, 0.3]
        mock_point.payload = {"key": "value"}
        mock_client.retrieve.return_value = [mock_point]
        
        vector, payload = qdrant_service.retrieve_point("test_collection", "test-id")
        
        assert vector == [0.1, 0.2, 0.3]
        assert payload == {"key": "value"}
        mock_client.retrieve.assert_called_once_with(
            collection_name="test_collection",
            ids=["test-id"],
            with_payload=True,
            with_vectors=True
        )
    
    def test_retrieve_point_not_found(self, qdrant_service, mock_client):
        """Test point retrieval when point doesn't exist."""
        mock_client.retrieve.return_value = []
        
        with pytest.raises(PointNotFoundError, match="Point 'test-id' not found"):
            qdrant_service.retrieve_point("test_collection", "test-id")
    
    def test_retrieve_point_collection_not_found(self, qdrant_service, mock_client):
        """Test point retrieval with non-existent collection."""
        mock_client.retrieve.side_effect = Exception("Collection not found")
        
        with pytest.raises(CollectionNotFoundError, match="Collection 'test_collection' not found"):
            qdrant_service.retrieve_point("test_collection", "test-id")
    
    def test_scroll_collection_success(self, qdrant_service, mock_client):
        """Test successful collection scrolling."""
        mock_points = [MagicMock(), MagicMock()]
        next_offset = "next-offset"
        mock_client.scroll.return_value = (mock_points, next_offset)
        
        points, offset = qdrant_service.scroll_collection("test_collection")
        
        assert points == mock_points
        assert offset == next_offset
        mock_client.scroll.assert_called_once_with(
            collection_name="test_collection",
            limit=100,
            with_payload=True,
            with_vectors=True
        )
    
    def test_scroll_collection_with_filter(self, qdrant_service, mock_client):
        """Test collection scrolling with filter."""
        mock_client.scroll.return_value = ([], None)
        filter_conditions = models.Filter()
        
        qdrant_service.scroll_collection(
            "test_collection",
            filter_conditions=filter_conditions,
            limit=50,
            offset="start-offset"
        )
        
        mock_client.scroll.assert_called_once_with(
            collection_name="test_collection",
            limit=50,
            with_payload=True,
            with_vectors=True,
            scroll_filter=filter_conditions,
            offset="start-offset"
        )
    
    def test_upsert_points_success(self, qdrant_service, mock_client):
        """Test successful points upsert."""
        mock_result = MagicMock()
        mock_client.upsert.return_value = mock_result
        
        points = [
            models.PointStruct(id="1", vector=[0.1, 0.2], payload={"key": "value1"}),
            models.PointStruct(id="2", vector=[0.3, 0.4], payload={"key": "value2"})
        ]
        
        result = qdrant_service.upsert_points("test_collection", points)
        
        assert result == mock_result
        mock_client.upsert.assert_called_once_with(
            collection_name="test_collection",
            points=points,
            wait=True
        )
    
    def test_upsert_points_empty_list(self, qdrant_service):
        """Test upsert with empty points list."""
        with pytest.raises(InvalidVectorError, match="Points list cannot be empty"):
            qdrant_service.upsert_points("test_collection", [])
    
    def test_upsert_points_collection_not_found(self, qdrant_service, mock_client):
        """Test upsert with non-existent collection."""
        mock_client.upsert.side_effect = Exception("Collection not found")
        points = [models.PointStruct(id="1", vector=[0.1, 0.2], payload={})]
        
        with pytest.raises(CollectionNotFoundError, match="Collection 'test_collection' not found"):
            qdrant_service.upsert_points("test_collection", points)
    
    def test_delete_points_success(self, qdrant_service, mock_client):
        """Test successful points deletion."""
        mock_result = MagicMock()
        mock_client.delete.return_value = mock_result
        point_ids = ["id1", "id2", "id3"]
        
        result = qdrant_service.delete_points("test_collection", point_ids)
        
        assert result == mock_result
        mock_client.delete.assert_called_once_with(
            collection_name="test_collection",
            points_selector=point_ids,
            wait=True
        )
    
    def test_delete_points_empty_list(self, qdrant_service):
        """Test delete with empty point IDs list."""
        with pytest.raises(ValueError, match="Point IDs list cannot be empty"):
            qdrant_service.delete_points("test_collection", [])
    
    def test_health_check_success(self, qdrant_service, mock_client):
        """Test successful health check."""
        mock_info = {"status": "ok", "version": "1.0.0"}
        mock_client.get_cluster_info.return_value = mock_info
        
        result = qdrant_service.health_check()
        
        assert result["status"] == "healthy"
        assert result["connected"] is True
        assert result["cluster_info"] == mock_info
        assert result["url"] == qdrant_service.url
        assert result["prefer_grpc"] == qdrant_service.prefer_grpc
    
    def test_health_check_failure(self, qdrant_service, mock_client):
        """Test health check with failure."""
        mock_client.get_cluster_info.side_effect = Exception("Connection failed")
        
        result = qdrant_service.health_check()
        
        assert result["status"] == "unhealthy"
        assert result["connected"] is False
        assert "error" in result
        assert result["url"] == qdrant_service.url
    
    def test_close(self, qdrant_service, mock_client):
        """Test closing service connection."""
        qdrant_service.close()
        
        mock_client.close.assert_called_once()
        assert qdrant_service._client is None
    
    def test_close_with_error(self, qdrant_service, mock_client):
        """Test closing service connection with error."""
        mock_client.close.side_effect = Exception("Close error")
        
        # Should not raise exception
        qdrant_service.close()
        assert qdrant_service._client is None
    
    def test_close_when_no_client(self, qdrant_service):
        """Test closing when no client exists."""
        qdrant_service._client = None
        
        # Should not raise exception
        qdrant_service.close()


class TestRetryDecorator:
    """Test suite for retry decorator."""
    
    def test_with_retry_success_first_attempt(self):
        """Test successful execution on first attempt."""
        @with_retry(max_retries=3, delay=0.1)
        def test_func():
            return "success"
        
        result = test_func()
        assert result == "success"
    
    def test_with_retry_success_after_retries(self):
        """Test successful execution after retries."""
        call_count = [0]
        
        @with_retry(max_retries=3, delay=0.1)
        def test_func():
            call_count[0] += 1
            if call_count[0] < 3:
                raise ConnectionError("Temporary failure")
            return "success"
        
        result = test_func()
        assert result == "success"
        assert call_count[0] == 3
    
    def test_with_retry_exhausted(self):
        """Test retry exhaustion."""
        @with_retry(max_retries=2, delay=0.1)
        def test_func():
            raise ConnectionError("Persistent failure")
        
        with pytest.raises(RetryExhaustedError, match="Max retries \(2\) exhausted"):
            test_func()
    
    def test_with_retry_non_retryable_error(self):
        """Test non-retryable error is not retried."""
        call_count = [0]
        
        @with_retry(max_retries=3, delay=0.1)
        def test_func():
            call_count[0] += 1
            raise ValueError("Non-retryable error")
        
        with pytest.raises(ValueError, match="Non-retryable error"):
            test_func()
        
        assert call_count[0] == 1  # Only called once, no retries
    
    def test_singleton_get_qdrant_service(self, mock_settings):
        """Test singleton QdrantService instance."""
        # Clear any existing instance
        import app.services.qdrant_service as qdrant_module
        qdrant_module._qdrant_service_instance = None
        
        from app.services.qdrant_service import get_qdrant_service
        
        service1 = get_qdrant_service()
        service2 = get_qdrant_service()
        
        assert service1 is service2  # Same instance

