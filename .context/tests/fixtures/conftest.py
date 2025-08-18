import pytest
import tempfile
import os
from unittest.mock import MagicMock, patch
from pathlib import Path

from app.core.config import Settings


@pytest.fixture
def test_settings():
    """Test settings for mocking configuration."""
    return Settings(
        # Database
        DATABASE_URL="sqlite:///./test.db",
        
        # AWS
        AWS_ACCESS_KEY_ID="test_access_key",
        AWS_SECRET_ACCESS_KEY="test_secret_key",
        AWS_REGION="us-east-1",
        S3_BUCKET="test-bucket",
        
        # Qdrant
        QDRANT_URL="http://localhost:6333",
        QDRANT_KEY="test-qdrant-key",
        
        # General
        SECRET_KEY="test-secret-key-for-testing-only",
        PROJECT_NAME="OrianeSearch-Test",
        DEBUG=True,
        TESTING=True,
        
        # Logging
        LOG_LEVEL="INFO",
        
        # CORS
        BACKEND_CORS_ORIGINS=["http://localhost:3000"],
    )


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdirname:
        yield Path(tmpdirname)


@pytest.fixture
def sample_image_bytes():
    """Sample image bytes for testing."""
    # Create a minimal PNG image (1x1 pixel, white)
    return b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x00\x01\x00\x00\x00\x00IEND\xaeB`\x82'


@pytest.fixture
def sample_video_bytes():
    """Sample video bytes for testing (minimal valid MP4)."""
    # This is a minimal MP4 file structure - not a real video but valid format
    return b'\x00\x00\x00\x20ftypmp41\x00\x00\x00\x00mp41isom\x00\x00\x00\x08free'


@pytest.fixture(autouse=True)
def mock_environment_variables():
    """Mock environment variables for all tests."""
    env_vars = {
        'AWS_ACCESS_KEY_ID': 'test_access_key',
        'AWS_SECRET_ACCESS_KEY': 'test_secret_key',
        'AWS_REGION': 'us-east-1',
        'QDRANT_URL': 'http://localhost:6333',
        'QDRANT_KEY': 'test-qdrant-key',
        'SECRET_KEY': 'test-secret-key',
        'DATABASE_URL': 'sqlite:///./test.db'
    }
    
    with patch.dict(os.environ, env_vars):
        yield


@pytest.fixture
def mock_logger():
    """Mock logger for testing."""
    return MagicMock()
