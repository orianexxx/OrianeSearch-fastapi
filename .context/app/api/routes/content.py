from fastapi import APIRouter, Depends, HTTPException, File, Path, UploadFile
from pydantic import BaseModel
from app.dependencies.auth import require_api_key, User
from typing import List, Dict, Any
import logging, datetime, uuid, io
from PIL import Image

# Import services - using the legacy path for now
import sys
from pathlib import Path

# Add the context services to path
context_services_path = Path(__file__).parents[3] / ".context" / "src"
if context_services_path.exists():
    sys.path.insert(0, str(context_services_path))

# Import services from the services module
from ...services import (
    EmbeddingsService, 
    QdrantService, 
    S3Service, 
    VideoProcessingService,
    get_qdrant_service,
    get_s3_service
)

try:
    from config.env_config import settings
except ImportError:
    from app.core.config import get_settings
    settings = get_settings()

logger = logging.getLogger(__name__)
content_router = APIRouter()

# Service instances  
embeddings_service = EmbeddingsService()
video_processing_service = VideoProcessingService()

# Dependency functions
def get_embeddings_service():
    """Dependency to get embeddings service."""
    return embeddings_service

def get_qdrant_service_dep():
    """Dependency to get qdrant service."""
    return get_qdrant_service()

def get_s3_service_dep():
    """Dependency to get S3 upload service."""
    return get_s3_service()

def get_video_processing_service():
    """Dependency to get video processing service."""
    return video_processing_service

# Models
class ImageUploadResponse(BaseModel):
    message: str
    image_id: str
    image_url: str
    status: str

class BatchImageUploadResponse(BaseModel):
    message: str
    successful_uploads: List[dict]
    failed_uploads: List[dict]
    total_processed: int

class VideoUploadResponse(BaseModel):
    message: str
    video_id: str
    video_url: str
    status: str
    processing_details: dict = None

@content_router.post("/v1/image/{user_id}", response_model=ImageUploadResponse, status_code=201)
async def upload_image(
    file: UploadFile = File(..., description="The image file to upload."),
    user_id: str = Path(..., description="The UUID of the user uploading the image."),
    current_user: User = Depends(require_api_key)
):
    """
    Uploads and processes an image file, generating embeddings and storing metadata.

    Args:
        file: Image file to be uploaded.
        user_id: UUID of the user uploading the image.

    Returns:
        JSON response with the image ID, URL, and status.

    Raises:
        HTTPException: If the image is invalid or upload fails.
    """
    # Validate file type
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image.")

    try:
        # Read and validate image
        image_bytes = await file.read()
        if not image_bytes:
            raise HTTPException(status_code=400, detail="Empty image file.")

        # Convert bytes to PIL Image for validation and processing
        image = Image.open(io.BytesIO(image_bytes))

        # Convert to RGB if necessary
        if image.mode != "RGB":
            image = image.convert("RGB")
            # Convert back to bytes in PNG format
            img_buffer = io.BytesIO()
            image.save(img_buffer, format="PNG")
            image_bytes = img_buffer.getvalue()

    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid image file: {str(exc)}")

    # Generate unique image ID and timestamp
    image_id = str(uuid.uuid4())
    upload_timestamp = datetime.datetime.now(datetime.timezone.utc)

    # Create S3 object path
    s3_object_key = f"users/{user_id}/img/{image_id}.png"

    try:
        # Upload image to S3
        logger.info(f"Uploading image to S3: {s3_object_key}")
        s3_service = get_s3_service()
        await s3_service.upload_file(
            file_data=image_bytes, key=s3_object_key, bucket=settings.AWS_S3_BUCKET_NAME or "default-bucket"
        )

        # Generate S3 URL
        image_url = f"https://{settings.s3_app_bucket}.s3.{settings.aws_region}.amazonaws.com/{s3_object_key}"

        # Generate embedding for the image
        logger.info(f"Generating embeddings for image {image_id}")
        vector = embeddings_service.get_image_embedding(image)

        # Prepare payload
        payload = {
            "id": image_id,
            "user_id": user_id,
            "image_id": image_id,
            "created_at": upload_timestamp.isoformat(),
            "path": s3_object_key,
            "filename": file.filename or "uploaded_image.png",
            "content_type": "image/png",
            "size_bytes": len(image_bytes),
            "image_size": f"{image.width}x{image.height}",
            "s3_url": image_url,
        }

        # Store in Qdrant
        logger.info(f"Storing metadata in Qdrant user_images collection for image {image_id}")
        from qdrant_client import models
        client = qdrant_service._client()

        # Create point for insertion
        point = models.PointStruct(id=image_id, vector=vector, payload=payload)

        # Insert the point into user_images collection
        client.upsert(collection_name="user_images", points=[point])

        logger.info(f"Successfully processed image {image_id} for user {user_id}")

    except Exception as exc:
        logger.error(f"Failed to process image {image_id}: {str(exc)}")
        raise HTTPException(
            status_code=500, detail=f"Failed to process and store image: {str(exc)}"
        )

    return {
        "message": "Image uploaded and processed successfully.",
        "image_id": image_id,
        "image_url": image_url,
        "status": "stored",
    }

@content_router.post("/v1/images/batch/{user_id}", response_model=BatchImageUploadResponse, status_code=201)
async def upload_images_batch(
    files: List[UploadFile] = File(..., description="Multiple image files to upload."),
    user_id: str = Path(..., description="The UUID of the user uploading the images."),
    current_user: User = Depends(require_api_key)
):
    """
    Processes and uploads multiple images in batch.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    if len(files) > 50:
        raise HTTPException(status_code=400, detail="Too many files. Maximum 50 images per batch.")

    successful_uploads = []
    failed_uploads = []

    for file in files:
        try:
            # Validate file type
            if not file.content_type or not file.content_type.startswith("image/"):
                failed_uploads.append(
                    {"filename": file.filename, "error": "File must be an image."}
                )
                continue

            # Read and validate image
            image_bytes = await file.read()
            if not image_bytes:
                failed_uploads.append({"filename": file.filename, "error": "Empty image file."})
                continue

            # Convert bytes to PIL Image for processing
            image = Image.open(io.BytesIO(image_bytes))

            # Convert to RGB if necessary
            if image.mode != "RGB":
                image = image.convert("RGB")
                # Convert back to bytes in PNG format
                img_buffer = io.BytesIO()
                image.save(img_buffer, format="PNG")
                image_bytes = img_buffer.getvalue()

            # Generate unique image ID and timestamp
            image_id = str(uuid.uuid4())
            upload_timestamp = datetime.datetime.now(datetime.timezone.utc)

            # Create S3 object path
            s3_object_key = f"users/{user_id}/img/{image_id}.png"

            # Upload image to S3
            upload_to_s3_service.upload_file_to_s3(
                file_bytes=image_bytes,
                object_name=s3_object_key,
                bucket_name=settings.s3_app_bucket,
            )

            # Generate S3 URL
            image_url = f"https://{settings.s3_app_bucket}.s3.{settings.aws_region}.amazonaws.com/{s3_object_key}"

            # Generate embedding
            vector = embeddings_service.get_image_embedding(image)

            # Prepare payload
            payload = {
                "id": image_id,
                "user_id": user_id,
                "image_id": image_id,
                "created_at": upload_timestamp.isoformat(),
                "path": s3_object_key,
                "filename": file.filename or "uploaded_image.png",
                "content_type": "image/png",
                "size_bytes": len(image_bytes),
                "image_size": f"{image.width}x{image.height}",
                "s3_url": image_url,
                "upload_type": "batch_image",
            }

            # Store in Qdrant
            from qdrant_client import models
            client = qdrant_service._client()

            # Create point for insertion
            point = models.PointStruct(id=image_id, vector=vector, payload=payload)

            # Insert the point into user_images collection
            client.upsert(collection_name="user_images", points=[point])

            successful_uploads.append(
                {"image_id": image_id, "image_url": image_url, "filename": file.filename}
            )

        except Exception as exc:
            logger.error(f"Failed to process image {file.filename}: {str(exc)}")
            failed_uploads.append({"filename": file.filename, "error": str(exc)})

    return {
        "message": f"Batch upload completed. {len(successful_uploads)} successful, {len(failed_uploads)} failed.",
        "successful_uploads": successful_uploads,
        "failed_uploads": failed_uploads,
        "total_processed": len(files),
    }

@content_router.post("/v1/video/{user_id}", response_model=VideoUploadResponse, status_code=201)
async def upload_video(
    file: UploadFile = File(..., description="The video file to upload."),
    user_id: str = Path(..., description="The UUID of the user uploading the video."),
    current_user: User = Depends(require_api_key)
):
    """
    Accepts a video, uploads it to S3, and processes it for frame extraction and embedding generation.
    """
    # Validate file type
    if not file.content_type or not file.content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail="File must be a video.")

    try:
        # Read video file
        video_bytes = await file.read()
        if not video_bytes:
            raise HTTPException(status_code=400, detail="Empty video file.")

        # Get file extension
        file_extension = "mp4"
        if file.filename and "." in file.filename:
            file_extension = file.filename.split(".")[-1].lower()
            if file_extension not in ["mp4", "avi", "mov", "mkv", "webm"]:
                file_extension = "mp4"

    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid video file: {str(exc)}")

    # Generate unique video ID and timestamp
    video_id = str(uuid.uuid4())
    video_folder = datetime.datetime.now(datetime.timezone.utc)

    # Create S3 object path
    s3_object_key = f"users/{user_id}/vid/{video_id}.mp4"

    try:
        # Upload video to S3
        logger.info(f"Uploading video to S3: {s3_object_key}")
        upload_to_s3_service.upload_file_to_s3(
            file_bytes=video_bytes, object_name=s3_object_key, bucket_name=settings.s3_app_bucket
        )

        # Generate S3 URL
        video_url = f"https://{settings.s3_app_bucket}.s3.{settings.aws_region}.amazonaws.com/{s3_object_key}"

        logger.info(f"Successfully uploaded video {video_id} for user {user_id}")

        # Process video (extract frames, generate embeddings, store in Qdrant)
        try:
            logger.info(f"Starting video processing for {video_id}")
            processing_result = video_processing_service.process_user_video(
                video_s3_path=s3_object_key,
                user_id=user_id,
                video_folder=video_id,
                video_id=video_id,
            )

            status_message = f"Video uploaded and processed successfully. "
            status_message += f"Extracted {processing_result['frames_extracted']} frames, "
            status_message += f"uploaded {processing_result['frames_uploaded']} to S3, "
            status_message += (
                f"stored {processing_result['embeddings_stored']} embeddings in Qdrant."
            )

            return {
                "message": status_message,
                "video_id": video_id,
                "video_url": video_url,
                "status": "processed",
                "processing_details": processing_result,
            }

        except Exception as processing_error:
            logger.error(f"Video processing failed for {video_id}: {str(processing_error)}")

            # Video was uploaded successfully but processing failed
            status_message = (
                f"Video uploaded successfully but processing failed: {str(processing_error)}"
            )

            return {
                "message": status_message,
                "video_id": video_id,
                "video_url": video_url,
                "status": "upload_completed_processing_failed",
                "processing_details": {"error": str(processing_error)},
            }

    except Exception as exc:
        logger.error(f"Failed to upload video {video_id}: {str(exc)}")
        raise HTTPException(status_code=500, detail=f"Failed to upload video: {str(exc)}")









