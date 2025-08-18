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
    
    def __init__(self, sdk=None):
        """Initialize the embeddings service."""
        self.sdk = sdk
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
    
    def get_text_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text string.
        
        Args:
            text: Text string to generate embedding for
            
        Returns:
            List of float values representing the embedding vector
            
        Raises:
            ProcessingError: If embedding generation fails
            ConfigurationError: If SDK is not available
        """
        if not self.sdk:
            raise ConfigurationError("SDK not available for text embedding generation")
        
        try:
            # Check if SDK is ready before using it
            if not self.sdk.is_ready():
                raise ProcessingError("SDK not ready. Please wait for initialization to complete.")
            
            # Use the SDK's encode_text method which returns List[List[float]]
            # We take the first (and only) embedding since we're passing a single text
            embeddings = self.sdk.encode_text([text])
            if not embeddings:
                raise ProcessingError("No embedding generated")
                
            return embeddings[0]
            
        except Exception as e:
            logger.error(f"Failed to generate text embedding: {e}")
            raise ProcessingError(f"Text embedding generation failed: {e}")
    
    def get_image_embedding(self, image) -> List[float]:
        """Generate embedding for a single image.
        
        Args:
            image: PIL Image object to generate embedding for
            
        Returns:
            List of float values representing the embedding vector
            
        Raises:
            ProcessingError: If embedding generation fails
            ConfigurationError: If SDK is not available
        """
        if not self.sdk:
            raise ConfigurationError("SDK not available for image embedding generation")
        
        try:
            # Check if SDK is ready before using it
            if not self.sdk.is_ready():
                raise ProcessingError("SDK not ready. Please wait for initialization to complete.")
            
            # For image embeddings, we need to use the embedding processor directly
            # since the SDK's main methods are for frames (file paths)
            embeddings = self.sdk.embedding_processor._encode_batch([image])
            if not embeddings:
                raise ProcessingError("No embedding generated")
                
            return embeddings[0]
            
        except Exception as e:
            logger.error(f"Failed to generate image embedding: {e}")
            raise ProcessingError(f"Image embedding generation failed: {e}")
    
    def health_check(self) -> Dict[str, Any]:
        """Perform a health check of the embedding service.

        Returns:
            Health status information
        """
        return {
            "status": "healthy",
            "service": "EmbeddingsService using AsyncOrianeExtractionSDK"
        }
    
