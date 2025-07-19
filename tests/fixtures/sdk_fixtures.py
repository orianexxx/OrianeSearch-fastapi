import pytest
from unittest.mock import MagicMock, AsyncMock
from pathlib import Path
import tempfile
import shutil
from typing import List, Dict, Any

from oriane_extraction_sdk import AsyncOrianeExtractionSDK, SDKConfig


@pytest.fixture
def mock_sdk():
    """Mock AsyncOrianeExtractionSDK for testing."""
    mock = MagicMock(spec=AsyncOrianeExtractionSDK)
    
    # Mock async methods
    mock.initialize_async = AsyncMock()
    mock.process_video_async = AsyncMock()
    mock.wait_for_ready = AsyncMock(return_value=True)
    mock.cleanup_temp_files = MagicMock()
    
    # Mock sync methods
    mock.start_background_initialization = MagicMock()
    mock.is_ready = MagicMock(return_value=True)
    
    return mock


@pytest.fixture
def sdk_config():
    """SDK configuration for testing."""
    return SDKConfig(
        device="cpu",
        batch_size=1,
        max_workers=1,
        enable_logging=False,
        temp_dir=tempfile.mkdtemp()
    )


@pytest.fixture
def temp_video_dir():
    """Create temporary directory for video test files."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


@pytest.fixture
def temp_frames_dir():
    """Create temporary directory for frame test files."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


@pytest.fixture
def sample_embeddings() -> List[List[float]]:
    """Sample embeddings data for testing."""
    return [
        [0.1, 0.2, 0.3, 0.4, 0.5],
        [0.6, 0.7, 0.8, 0.9, 1.0],
        [0.2, 0.4, 0.6, 0.8, 1.0],
        [0.1, 0.3, 0.5, 0.7, 0.9]
    ]


@pytest.fixture
def sample_video_metadata() -> Dict[str, Any]:
    """Sample video metadata for testing."""
    return {
        "duration": 120.5,
        "fps": 30.0,
        "width": 1920,
        "height": 1080,
        "total_frames": 3615,
        "codec": "h264",
        "format": "mp4"
    }


@pytest.fixture
def sample_frame_metadata() -> List[Dict[str, Any]]:
    """Sample frame metadata for testing."""
    return [
        {
            "frame_number": 0,
            "timestamp": 0.0,
            "width": 1920,
            "height": 1080,
            "scene_change": True
        },
        {
            "frame_number": 30,
            "timestamp": 1.0,
            "width": 1920,
            "height": 1080,
            "scene_change": False
        },
        {
            "frame_number": 60,
            "timestamp": 2.0,
            "width": 1920,
            "height": 1080,
            "scene_change": True
        }
    ]


@pytest.fixture
def mock_sdk_with_data(
    sample_embeddings, 
    sample_video_metadata, 
    sample_frame_metadata
):
    """Mock SDK that returns predefined data."""
    mock = MagicMock(spec=AsyncOrianeExtractionSDK)
    
    # Configure async methods
    mock.initialize_async = AsyncMock()
    mock.wait_for_ready = AsyncMock(return_value=True)
    mock.process_video_async = AsyncMock(return_value={
        "video_metadata": sample_video_metadata,
        "frames_extracted": len(sample_frame_metadata),
        "frames_metadata": sample_frame_metadata,
        "embeddings": sample_embeddings,
        "processing_time": 45.2
    })
    
    # Configure sync methods
    mock.start_background_initialization = MagicMock()
    mock.is_ready = MagicMock(return_value=True)
    mock.cleanup_temp_files = MagicMock()
    
    return mock
