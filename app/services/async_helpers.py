"""
Async Helpers for Oriane Extraction SDK

This module provides asynchronous helper functions for using the AsyncOrianeExtractionSDK 
to extract frames and generate embeddings from videos.
"""

from pathlib import Path
from typing import List, Union

# Try to import from the SDK, fallback if not available
try:
    from oriane_extraction_sdk import AsyncOrianeExtractionSDK, ProcessingResult
except ImportError:
    # Create placeholder classes if SDK is not available
    class ProcessingResult:
        def __init__(self, video_path):
            self.video_path = video_path
            self.frames_extracted = 0
            self.success = False
            
    class AsyncOrianeExtractionSDK:
        pass


async def extract_frames(
    sdk: AsyncOrianeExtractionSDK,
    video_path: Union[str, Path],
    output_dir: Union[str, Path]
) -> ProcessingResult:
    """Extract frames from the video using the SDK.

    Args:
        sdk (AsyncOrianeExtractionSDK): The initialized SDK instance.
        video_path (Union[str, Path]): Path to the input video file.
        output_dir (Union[str, Path]): Directory to save extracted frames.

    Returns:
        ProcessingResult: Result of the frame extraction process.
    """
    return await sdk.process_video_async(video_path=video_path, output_dir=output_dir)


async def generate_embeddings(
    sdk: AsyncOrianeExtractionSDK,
    frames_dir: Union[str, Path],
) -> List[List[float]]:
    """Generate embeddings for frames in the specified directory.

    Args:
        sdk (AsyncOrianeExtractionSDK): The initialized SDK instance.
        frames_dir (Union[str, Path]): Directory containing frames for embedding generation.

    Returns:
        List[List[float]]: List of embeddings for each frame.
    """
    frame_paths = list(Path(frames_dir).glob("*.png"))  # Assuming frames are saved as PNG
    return sdk.get_frame_embeddings(frame_paths)

