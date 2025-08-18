import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path

from app.services.embeddings_service import (
    EmbeddingsService,
    EmbeddingsServiceError,
    ProcessingError,
    ConfigurationError
)


class TestEmbeddingsService:
    """Test suite for EmbeddingsService."""
    
    @pytest.fixture
    def embeddings_service(self):
        """Create EmbeddingsService instance."""
        return EmbeddingsService()
    
    @pytest.fixture
    def mock_sdk(self):
        """Mock AsyncOrianeExtractionSDK."""
        mock = MagicMock()
        mock.generate_embeddings = AsyncMock()
        return mock
    
    def test_embeddings_service_initialization(self, embeddings_service):
        """Test EmbeddingsService initialization."""
        assert embeddings_service is not None
    
    @pytest.mark.asyncio
    async def test_generate_frame_embeddings_async_success(
        self, embeddings_service, mock_sdk
    ):
        """Test successful frame embeddings generation."""
        frames_dir = Path("/test/frames")
        expected_embeddings = [
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6],
            [0.7, 0.8, 0.9]
        ]
        
        with patch('app.services.embeddings_service.generate_embeddings') as mock_generate:
            mock_generate.return_value = expected_embeddings
            
            result = await embeddings_service.generate_frame_embeddings_async(
                mock_sdk, frames_dir
            )
            
            assert result == expected_embeddings
            mock_generate.assert_called_once_with(mock_sdk, frames_dir)
    
    @pytest.mark.asyncio
    async def test_generate_frame_embeddings_async_failure(
        self, embeddings_service, mock_sdk
    ):
        """Test frame embeddings generation failure."""
        frames_dir = Path("/test/frames")
        
        with patch('app.services.embeddings_service.generate_embeddings') as mock_generate:
            mock_generate.side_effect = Exception("SDK error")
            
            with pytest.raises(ProcessingError, match="Embedding generation failed"):
                await embeddings_service.generate_frame_embeddings_async(
                    mock_sdk, frames_dir
                )
    
    def test_health_check(self, embeddings_service):
        """Test health check method."""
        result = embeddings_service.health_check()
        
        assert result["status"] == "healthy"
        assert "service" in result
        assert "AsyncOrianeExtractionSDK" in result["service"]
