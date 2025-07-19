"""
Example Usage of AsyncOrianeExtractionSDK Integration

This file demonstrates how to use the integrated AsyncOrianeExtractionSDK
with FastAPI dependency injection for frame extraction and embedding generation.
"""

from fastapi import Depends, Request
from app.main import get_sdk
from app.services.video_processing_service import VideoProcessingService
from app.services.embeddings_service import EmbeddingsService
from pathlib import Path


async def example_video_processing(request: Request):
    """Example of how to process a video using the integrated SDK."""
    
    # Get the SDK instance from dependency injection
    sdk = get_sdk(request)
    
    # Check if SDK is ready
    if not sdk or not hasattr(sdk, 'is_ready') or not sdk.is_ready():
        return {"error": "SDK not ready"}
    
    # Initialize video processing service
    video_service = VideoProcessingService()
    
    # Process video to extract frames
    video_path = Path("example_video.mp4")
    output_dir = Path("output/frames")
    
    try:
        result = await video_service.process_video_async(
            sdk=sdk,
            video_path=video_path,
            output_dir=output_dir
        )
        
        if result.success:
            print(f"✅ Extracted {result.frames_extracted} frames")
            return {
                "status": "success",
                "frames_extracted": result.frames_extracted,
                "processing_time": result.processing_time
            }
        else:
            return {"error": result.error}
            
    except Exception as e:
        return {"error": str(e)}


async def example_embedding_generation(request: Request):
    """Example of how to generate embeddings using the integrated SDK."""
    
    # Get the SDK instance from dependency injection
    sdk = get_sdk(request)
    
    # Check if SDK is ready for embedding generation
    if not sdk or not hasattr(sdk, 'is_embedding_ready') or not sdk.is_embedding_ready():
        return {"error": "SDK not ready for embeddings"}
    
    # Initialize embeddings service
    embeddings_service = EmbeddingsService()
    
    # Generate embeddings for frames
    frames_dir = Path("output/frames")
    
    try:
        embeddings = await embeddings_service.generate_frame_embeddings_async(
            sdk=sdk,
            frames_dir=frames_dir
        )
        
        print(f"✅ Generated {len(embeddings)} embeddings")
        return {
            "status": "success",
            "embeddings_count": len(embeddings),
            "embedding_dimension": len(embeddings[0]) if embeddings else 0
        }
        
    except Exception as e:
        return {"error": str(e)}


async def example_full_pipeline(request: Request):
    """Example of the complete pipeline: video processing + embedding generation."""
    
    # Get the SDK instance
    sdk = get_sdk(request)
    
    if not sdk or not hasattr(sdk, 'is_ready') or not sdk.is_ready():
        return {"error": "SDK not ready"}
    
    # Initialize services
    video_service = VideoProcessingService()
    embeddings_service = EmbeddingsService()
    
    video_path = Path("example_video.mp4")
    output_dir = Path("output/frames")
    
    try:
        # Step 1: Extract frames
        result = await video_service.process_video_async(
            sdk=sdk,
            video_path=video_path,
            output_dir=output_dir
        )
        
        if not result.success:
            return {"error": f"Frame extraction failed: {result.error}"}
        
        # Step 2: Generate embeddings (if SDK supports it)
        if hasattr(sdk, 'is_embedding_ready') and sdk.is_embedding_ready():
            embeddings = await embeddings_service.generate_frame_embeddings_async(
                sdk=sdk,
                frames_dir=output_dir
            )
            
            return {
                "status": "success",
                "frames_extracted": result.frames_extracted,
                "embeddings_generated": len(embeddings),
                "processing_time": result.processing_time
            }
        else:
            return {
                "status": "partial_success",
                "frames_extracted": result.frames_extracted,
                "note": "Embedding generation not available",
                "processing_time": result.processing_time
            }
            
    except Exception as e:
        return {"error": str(e)}


# FastAPI route examples
from fastapi import APIRouter

router = APIRouter()

@router.post("/process-video")
async def process_video_endpoint(request: Request):
    """Endpoint to process a video and extract frames."""
    return await example_video_processing(request)

@router.post("/generate-embeddings") 
async def generate_embeddings_endpoint(request: Request):
    """Endpoint to generate embeddings for frames."""
    return await example_embedding_generation(request)

@router.post("/full-pipeline")
async def full_pipeline_endpoint(request: Request):
    """Endpoint for complete video processing pipeline."""
    return await example_full_pipeline(request)

@router.get("/sdk-status")
async def sdk_status_endpoint(request: Request):
    """Get SDK status and readiness information."""
    sdk = get_sdk(request)
    
    if not sdk:
        return {"status": "unavailable", "ready": False}
    
    try:
        if hasattr(sdk, 'get_status'):
            status, progress, error = sdk.get_status()
            return {
                "status": status.value,
                "progress": progress,
                "ready": sdk.is_ready() if hasattr(sdk, 'is_ready') else False,
                "embedding_ready": sdk.is_embedding_ready() if hasattr(sdk, 'is_embedding_ready') else False,
                "error": error
            }
        else:
            return {"status": "unknown", "ready": False}
    except Exception as e:
        return {"status": "error", "ready": False, "error": str(e)}
