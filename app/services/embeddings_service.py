"""
Embeddings Service

Provides async functionality for generating embeddings using Oriane Extraction SDK.
"""

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.async_helpers import generate_embeddings

# Defer settings loading to avoid issues during testing
def _get_settings():
    return get_settings()

logger = get_logger(__name__)


class EmbeddingsServiceError(Exception):
    """Base exception for EmbeddingsService."""
    pass


class ProcessingError(EmbeddingsServiceError):
    """Exception raised when embedding processing fails."""
    pass


class ConfigurationError(EmbeddingsServiceError):
    """Exception raised when service is misconfigured."""
    pass


class EmbeddingsService:
    """Service for handling embedding processing with sync and async support."""
    
    def __init__(self):
        """Initialize the embeddings service."""
        logger.info("EmbeddingsService initialized successfully")
    
    async def generate_frame_embeddings_async(
        self, 
        sdk, 
        frames_dir: Union[str, Path]
    ) -> List[List[float]]:
        """Generate embeddings for frames asynchronously using the SDK.
        
        Args:
            sdk: AsyncOrianeExtractionSDK instance.
            frames_dir: Directory containing frame images.
            
        Returns:
            List of embeddings for each frame.
            
        Raises:
            ProcessingError: If embedding generation fails.
        """
        try:
            logger.info(f"Generating embeddings for frames in {frames_dir}")
            embeddings = await generate_embeddings(sdk, frames_dir)
            logger.info(f"Generated {len(embeddings)} embeddings")
            return embeddings
        except Exception as e:
            logger.error(f"Failed to generate embeddings: {e}")
            raise ProcessingError(f"Embedding generation failed: {e}")
    
    def health_check(self) -> Dict[str, Any]:
        """Perform a health check of the embedding service.

        Returns:
            Health status information
        """
        return {
            "status": "healthy",
            "service": "EmbeddingsService using AsyncOrianeExtractionSDK"
        }
    
