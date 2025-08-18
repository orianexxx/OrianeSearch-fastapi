"""
Global pytest configuration and fixtures.
"""
import pytest
import asyncio
import sys
import os
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Set test environment variables BEFORE any imports
import os
os.environ.update({
    'AWS_ACCESS_KEY_ID': 'test_access_key',
    'AWS_SECRET_ACCESS_KEY': 'test_secret_key',
    'AWS_REGION': 'us-east-1',
    'QDRANT_URL': 'http://localhost:6333',
    'QDRANT_KEY': 'test-qdrant-key',
    'SECRET_KEY': 'test-secret-key',
    'BACKEND_CORS_ORIGINS': 'http://localhost:3000,http://localhost:8080',
    'REDIS_URL': 'redis://localhost:6379/0',
    'CELERY_BROKER_URL': 'redis://localhost:6379/0',
    'CELERY_RESULT_BACKEND': 'redis://localhost:6379/0'
})

# Clear the settings cache and patch the config
from unittest.mock import patch, MagicMock
with patch('app.core.config.Settings.model_config', {}):
    pass

# Import all fixtures from fixtures directory
pytest_plugins = [
    "tests.fixtures.sdk_fixtures",
]

# Configure asyncio event loop for async tests
@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    if sys.platform.startswith("win"):
        # Windows specific event loop policy
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

# Import fixtures from fixtures directory
import tempfile
from unittest.mock import MagicMock, patch

# Create a test-specific Settings class that avoids .env file issues
from app.core.config import Settings as BaseSettings
from pydantic_settings import SettingsConfigDict
from pydantic import validator
from typing import List, Optional

class TestSettings(BaseSettings):
    """Test-specific settings that bypasses .env file loading."""
    
    model_config = SettingsConfigDict(
        # No env_file for tests
        case_sensitive=True,
    )

# Mock the get_settings function to use test settings
from unittest.mock import patch
test_settings_instance = None

def get_test_settings():
    global test_settings_instance
    if test_settings_instance is None:
        test_settings_instance = TestSettings()
    return test_settings_instance


@pytest.fixture
def test_settings():
    """Test settings for mocking configuration."""
    return TestSettings(
        # Database
        DATABASE_URL="sqlite:///./test.db",
        
        # AWS
        AWS_ACCESS_KEY_ID="test_access_key",
        AWS_SECRET_ACCESS_KEY="test_secret_key",
        AWS_REGION="us-east-1",
        
        # Qdrant
        QDRANT_URL="http://localhost:6333",
        QDRANT_KEY="test-qdrant-key",
        
        # General
        SECRET_KEY="test-secret-key-for-testing-only",
        PROJECT_NAME="OrianeSearch-Test",
        DEBUG=True,
        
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
        'DATABASE_URL': 'sqlite:///./test.db',
        'BACKEND_CORS_ORIGINS': 'http://localhost:3000,http://localhost:8080',
        'REDIS_URL': 'redis://localhost:6379/0',
        'CELERY_BROKER_URL': 'redis://localhost:6379/0',
        'CELERY_RESULT_BACKEND': 'redis://localhost:6379/0'
    }
    
    with patch.dict(os.environ, env_vars):
        yield


@pytest.fixture
def mock_logger():
    """Mock logger for testing."""
    return MagicMock()


# Patch the get_settings function globally
@pytest.fixture(scope="session", autouse=True)
def patch_settings():
    """Patch the get_settings function to use test settings."""
    with patch('app.core.config.get_settings', get_test_settings):
        yield

# Add test markers
def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "unit: mark test as a unit test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as an integration test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
    config.addinivalue_line(
        "markers", "async_test: mark test as async"
    )
