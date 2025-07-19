"""
Tasks for video processing.
"""
from typing import Any
from celery import shared_task
from app.services.video_processing_service import VideoProcessingService, ProcessingError
from app.core.logging import get_logger

logger = get_logger(__name__)

@shared_task(bind=True, acks_late=True, max_retries=3)
def process_video(self, video_path: str, output_dir: str, sdk_config: dict = None) -> dict:
    """Celery task to process video asynchronously using the VideoProcessingService.
    
    Args:
        video_path: Path to the video file to process
        output_dir: Directory to save processed output
        sdk_config: Optional SDK configuration
        
    Returns:
        dict: Processing result with metadata
    """
    logger.info(
        "Starting video processing task",
        task_id=self.request.id,
        video_path=video_path,
        output_dir=output_dir
    )
    
    service = VideoProcessingService()
    
    try:
        # Mock SDK initialization for the task
        # In real implementation, you'd get SDK from app context or initialize here
        from app.main import create_sdk
        sdk = create_sdk()
        
        # Process the video
        result = service.process_video_async(sdk, video_path, output_dir)
        
        logger.info(
            "Video processing completed successfully",
            task_id=self.request.id,
            video_path=video_path,
            frames_extracted=getattr(result, 'frames_extracted', None)
        )
        
        return {
            'status': 'success',
            'video_path': video_path,
            'output_dir': output_dir,
            'result': str(result),
            'task_id': self.request.id
        }
        
    except ProcessingError as exc:
        logger.warning(
            "Video processing failed, retrying",
            task_id=self.request.id,
            video_path=video_path,
            error=str(exc),
            retry_count=self.request.retries
        )
        
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
        
    except Exception as exc:
        logger.error(
            "Video processing failed with unexpected error",
            task_id=self.request.id,
            video_path=video_path,
            error=str(exc),
            exc_info=True
        )
        
        return {
            'status': 'error',
            'video_path': video_path,
            'error': str(exc),
            'task_id': self.request.id
        }


@shared_task(bind=True, acks_late=True)
def batch_process_videos(self, video_paths: list[str], output_base_dir: str) -> dict:
    """Process multiple videos in batch.
    
    Args:
        video_paths: List of video file paths to process
        output_base_dir: Base directory for outputs
        
    Returns:
        dict: Batch processing results
    """
    logger.info(
        "Starting batch video processing",
        task_id=self.request.id,
        video_count=len(video_paths)
    )
    
    results = []
    failed = []
    
    for i, video_path in enumerate(video_paths):
        output_dir = f"{output_base_dir}/video_{i}"
        
        try:
            # Submit individual video processing task
            result = process_video.delay(video_path, output_dir)
            results.append({
                'video_path': video_path,
                'output_dir': output_dir,
                'task_id': result.id
            })
            
        except Exception as exc:
            logger.error(
                "Failed to submit video processing task",
                video_path=video_path,
                error=str(exc)
            )
            failed.append({
                'video_path': video_path,
                'error': str(exc)
            })
    
    return {
        'status': 'completed',
        'batch_task_id': self.request.id,
        'total_videos': len(video_paths),
        'submitted': len(results),
        'failed': len(failed),
        'results': results,
        'failed_videos': failed
    }

