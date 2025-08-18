"""
Video Processing Service

Provides functionality for processing video files, extracting frames, and generating embeddings.
Utilizes the Oriane Extraction SDK async helpers for enhanced processing capabilities.
"""

import asyncio
import logging
from typing import Any, Dict, List, Optional, Union, Tuple
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.async_helpers import extract_frames

settings = get_settings()
logger = get_logger(__name__)


class VideoProcessingServiceError(Exception):
    """Base exception for VideoProcessingService."""
    pass


class ProcessingError(VideoProcessingServiceError):
    """Exception raised when video processing fails."""
    pass


class ConfigurationError(VideoProcessingServiceError):
    """Exception raised when service is misconfigured."""
    pass


class InvalidInputError(VideoProcessingServiceError):
    """Exception raised when input data is invalid."""
    pass


class VideoProcessingService:
    """Service for handling video processing using AsyncOrianeExtractionSDK."""
    
    def __init__(self):
        """Initialize the video processing service."""
        logger.info("VideoProcessingService initialized successfully")
    
    
    
    
    
    async def process_video_async(self, 
                                sdk, 
                                video_path: Union[str, Path],
                                output_dir: Union[str, Path]) -> Tuple[Any, List[Any]]:
        """Process video asynchronously using the SDK.
        
        Args:
            sdk: AsyncOrianeExtractionSDK instance.
            video_path: Path to the input video file.
            output_dir: Directory to save frames.

        Returns:
            ProcessingResult with processing results.
        """
        try:
            logger.info(f"Starting video processing for {video_path}")
            result = await extract_frames(sdk, video_path, output_dir)
            logger.info(f"Processed video: {video_path}, Frames extracted: {result.frames_extracted}")
            return result
        except Exception as e:
            logger.error(f"Failed to process video asynchronously: {e}")
            raise ProcessingError(f"Video processing failed: {e}")
    
    def _validate_video_input(self, video_data: Union[str, bytes, Path]) -> None:
        """Validate video input data.
        
        Args:
            video_data: Video data to validate
            
        Raises:
            InvalidInputError: If input data is invalid
        """
        if video_data is None:
            raise InvalidInputError("Video data cannot be None")
        
        if isinstance(video_data, (str, Path)):
            path = Path(video_data)
            if not path.exists():
                raise InvalidInputError(f"Video file does not exist: {path}")
            if path.stat().st_size == 0:
                raise InvalidInputError(f"Video file is empty: {path}")
        elif isinstance(video_data, bytes):
            if len(video_data) == 0:
                raise InvalidInputError("Video bytes data is empty")
        else:
            # Allow other types that might be supported by processors
            logger.debug(f"Video input validation passed for type: {type(video_data)}")
    
    def health_check(self) -> Dict[str, Any]:
        """Perform a health check of the video processing service.
        
        Returns:
            Health status information
        """
        return {
            "status": "healthy",
            "service": "VideoProcessingService using AsyncOrianeExtractionSDK"
        }
    
