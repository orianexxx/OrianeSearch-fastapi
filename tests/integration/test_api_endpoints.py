import pytest
import io
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.s3_service import S3Service
from app.services.qdrant_service import QdrantService


class TestHealthEndpoints:
    """Test health and readiness endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        app = create_app()
        return TestClient(app)
    
    def test_health_endpoint(self, client):
        """Test /health endpoint."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "status" in data
        assert "service" in data
        assert "version" in data
        assert "timestamp" in data
    
    def test_ready_endpoint(self, client):
        """Test /ready endpoint."""
        response = client.get("/ready")
        
        # Status code could be 200 or 503 depending on SDK state
        assert response.status_code in [200, 503]
        data = response.json()
        
        assert "ready" in data
        assert "service" in data


class TestSearchEndpoints:
    """Test search API endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client with mocked services."""
        with patch('app.api.routes.search.embeddings_service'), \
             patch('app.api.routes.search.qdrant_service'):
            app = create_app()
            return TestClient(app)
    
    @patch('app.api.routes.search.embeddings_service')
    @patch('app.api.routes.search.qdrant_service')
    def test_search_by_text(self, mock_qdrant, mock_embeddings, client):
        """Test text search endpoint."""
        # Mock embeddings service
        mock_embeddings.get_text_embedding.return_value = [0.1, 0.2, 0.3]
        
        # Mock qdrant search results
        mock_hit = MagicMock()
        mock_hit.id = "test-id"
        mock_hit.score = 0.95
        mock_hit.payload = {"key": "value"}
        mock_qdrant.search.return_value = [mock_hit]
        
        response = client.post(
            "/api/v1/search/text",
            json={"query": "test search query", "limit": 5}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert len(data) == 1
        assert data[0]["id"] == "test-id"
        assert data[0]["score"] == 0.95
        assert data[0]["content_type"] == "text"
        
        mock_embeddings.get_text_embedding.assert_called_once_with("test search query")
        mock_qdrant.search.assert_called_once()
    
    def test_search_by_text_empty_query(self, client):
        """Test text search with empty query."""
        response = client.post(
            "/api/v1/search/text",
            json={"query": "", "limit": 5}
        )
        
        assert response.status_code == 400
        assert "empty" in response.json()["detail"].lower()
    
    @patch('app.api.routes.search.embeddings_service')
    @patch('app.api.routes.search.qdrant_service')
    def test_search_by_image(self, mock_qdrant, mock_embeddings, client):
        """Test image search endpoint."""
        # Mock embeddings service
        mock_embeddings.get_image_embedding.return_value = [0.1, 0.2, 0.3]
        
        # Mock qdrant search results
        mock_hit = MagicMock()
        mock_hit.id = "test-id"
        mock_hit.score = 0.88
        mock_hit.payload = {"type": "image"}
        mock_qdrant.search.return_value = [mock_hit]
        
        # Create a simple test image
        image_bytes = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x00\x01\x00\x00\x00\x00IEND\xaeB`\x82'
        
        response = client.post(
            "/api/v1/search/image",
            files={"file": ("test.png", io.BytesIO(image_bytes), "image/png")},
            params={"limit": 5}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert len(data) == 1
        assert data[0]["id"] == "test-id"
        assert data[0]["score"] == 0.88
        assert data[0]["content_type"] == "image"
    
    def test_search_by_image_invalid_file(self, client):
        """Test image search with invalid file."""
        response = client.post(
            "/api/v1/search/image",
            files={"file": ("test.txt", io.BytesIO(b"not an image"), "text/plain")},
            params={"limit": 5}
        )
        
        assert response.status_code == 400
        assert "image" in response.json()["detail"].lower()


class TestContentEndpoints:
    """Test content upload API endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client with mocked services."""
        with patch('app.api.routes.content.upload_to_s3_service'), \
             patch('app.api.routes.content.embeddings_service'), \
             patch('app.api.routes.content.qdrant_service'):
            app = create_app()
            return TestClient(app)
    
    @patch('app.api.routes.content.upload_to_s3_service')
    @patch('app.api.routes.content.embeddings_service')
    @patch('app.api.routes.content.qdrant_service')
    def test_upload_image(self, mock_qdrant, mock_embeddings, mock_s3, client):
        """Test single image upload."""
        # Mock services
        mock_s3.upload_file_to_s3.return_value = True
        mock_embeddings.get_image_embedding.return_value = [0.1, 0.2, 0.3]
        
        mock_qdrant_client = MagicMock()
        mock_qdrant._client.return_value = mock_qdrant_client
        
        # Create a simple test image
        image_bytes = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x00\x01\x00\x00\x00\x00IEND\xaeB`\x82'
        
        user_id = "test-user-123"
        response = client.post(
            f"/api/v1/image/{user_id}",
            files={"file": ("test.png", io.BytesIO(image_bytes), "image/png")}
        )
        
        assert response.status_code == 201
        data = response.json()
        
        assert data["message"]
        assert data["image_id"]
        assert data["image_url"]
        assert data["status"] == "stored"
        
        mock_s3.upload_file_to_s3.assert_called_once()
        mock_embeddings.get_image_embedding.assert_called_once()
        mock_qdrant_client.upsert.assert_called_once()
    
    @patch('app.api.routes.content.upload_to_s3_service')
    @patch('app.api.routes.content.embeddings_service')
    @patch('app.api.routes.content.qdrant_service')
    def test_upload_images_batch(self, mock_qdrant, mock_embeddings, mock_s3, client):
        """Test batch image upload."""
        # Mock services
        mock_s3.upload_file_to_s3.return_value = True
        mock_embeddings.get_image_embedding.return_value = [0.1, 0.2, 0.3]
        
        mock_qdrant_client = MagicMock()
        mock_qdrant._client.return_value = mock_qdrant_client
        
        # Create test images
        image_bytes = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x00\x01\x00\x00\x00\x00IEND\xaeB`\x82'
        
        files = [
            ("files", ("test1.png", io.BytesIO(image_bytes), "image/png")),
            ("files", ("test2.png", io.BytesIO(image_bytes), "image/png"))
        ]
        
        user_id = "test-user-123"
        response = client.post(
            f"/api/v1/images/batch/{user_id}",
            files=files
        )
        
        assert response.status_code == 201
        data = response.json()
        
        assert "successful_uploads" in data
        assert "failed_uploads" in data
        assert data["total_processed"] == 2
        assert len(data["successful_uploads"]) == 2
        assert len(data["failed_uploads"]) == 0
    
    def test_upload_image_invalid_user_id(self, client):
        """Test image upload with invalid user ID format."""
        image_bytes = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x00\x01\x00\x00\x00\x00IEND\xaeB`\x82'
        
        response = client.post(
            "/api/v1/image/invalid-user-id",
            files={"file": ("test.png", io.BytesIO(image_bytes), "image/png")}
        )
        
        # This might be a 400 or 422 depending on validation
        assert response.status_code in [400, 422]
    
    def test_upload_non_image_file(self, client):
        """Test uploading non-image file to image endpoint."""
        response = client.post(
            "/api/v1/image/test-user-123",
            files={"file": ("test.txt", io.BytesIO(b"not an image"), "text/plain")}
        )
        
        assert response.status_code == 400
        assert "image" in response.json()["detail"].lower()


class TestMiddleware:
    """Test middleware functionality."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        app = create_app()
        return TestClient(app)
    
    def test_cors_headers(self, client):
        """Test CORS headers are properly set."""
        response = client.options("/health")
        
        # CORS headers should be present
        assert "access-control-allow-origin" in response.headers
    
    def test_security_headers(self, client):
        """Test security headers middleware."""
        response = client.get("/health")
        
        # Security headers should be present
        headers = response.headers
        assert "x-content-type-options" in headers
        assert "x-frame-options" in headers
        assert "x-xss-protection" in headers
