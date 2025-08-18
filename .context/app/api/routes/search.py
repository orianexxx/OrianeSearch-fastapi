from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, Request
from app.models.search import (
    TextSearchRequest,
    GroupedTextSearchRequest,
    SearchResult,
    GroupedSearchResult,
    FrameWithPaths,
)
from app.dependencies.auth import require_api_key, User, get_sdk
from app.services.embeddings_service import EmbeddingsService
from app.services.qdrant_service import QdrantService
from typing import List
import io
from PIL import Image

search_router = APIRouter()


# Dependency functions
def get_embeddings_service(request: Request) -> EmbeddingsService:
    """Dependency to get embeddings service with SDK."""
    sdk = get_sdk(request)
    return EmbeddingsService(sdk=sdk)


def get_qdrant_service() -> QdrantService:
    """Dependency to get qdrant service."""
    return QdrantService()


@search_router.post(
    "/image",
    response_model=List[SearchResult],
    summary="🔍 Search by Image",
    description="Upload an image and find visually similar content using AI-powered vector search",
    response_description="List of similar images with similarity scores and metadata",
    tags=["🔍 Semantic Search"],
)
async def search_by_image(
    file: UploadFile = File(
        ...,
        description="Image file (JPG, PNG, WebP) to search with. Max size: 10MB",
        media_type="image/*",
    ),
    limit: int = 5,
    current_user: User = Depends(require_api_key),
    embeddings_service: EmbeddingsService = Depends(get_embeddings_service),
    qdrant_service: QdrantService = Depends(get_qdrant_service),
) -> List[SearchResult]:
    """
    ## 🖼️ Visual Similarity Search

    Upload an image and discover visually similar content in the database using state-of-the-art AI embeddings.

    ### How it works:
    1. **Image Processing**: Your image is converted to RGB format and validated
    2. **AI Analysis**: Advanced computer vision models extract visual features
    3. **Vector Search**: Mathematical similarity search in high-dimensional space
    4. **Ranked Results**: Returns most similar images with confidence scores

    ### Supported formats:
    - JPG/JPEG
    - PNG
    - WebP
    - TIFF

    ### Use cases:
    - Find duplicate or similar images
    - Visual product search
    - Content moderation
    - Style matching
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image.")

    try:
        image_bytes = await file.read()
        if not image_bytes:
            raise HTTPException(status_code=400, detail="Empty image file.")

        image = Image.open(io.BytesIO(image_bytes))
        if image.mode != "RGB":
            image = image.convert("RGB")

    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid image file: {str(exc)}")

    try:
        vector = embeddings_service.get_image_embedding(image)
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Failed to generate image embedding: {str(exc)}"
        )

    try:
        hits = qdrant_service.search(
            vector=vector, collection_name="watched_frames", limit=limit
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(exc)}")

    results: List[SearchResult] = [
        SearchResult(
            id=str(hit.id),
            score=hit.score,
            payload=hit.payload or {},
        )
        for hit in hits
    ]

    return results


@search_router.post(
    "/text",
    response_model=List[SearchResult],
    summary="📝 Search by Text",
    description="Search for content using natural language queries with semantic understanding",
    response_description="List of matching content with relevance scores and metadata",
    tags=["🔍 Semantic Search"],
)
async def search_by_text(
    request: TextSearchRequest,
    current_user: User = Depends(require_api_key),
    embeddings_service: EmbeddingsService = Depends(get_embeddings_service),
    qdrant_service: QdrantService = Depends(get_qdrant_service),
) -> List[SearchResult]:
    """
    ## 🔤 Semantic Text Search

    Search through video frames and content using natural language with AI-powered understanding.

    ### Features:
    - **Semantic Understanding**: Goes beyond keyword matching
    - **Context Awareness**: Understands meaning and intent
    - **Multi-language Support**: Works across different languages
    - **Fuzzy Matching**: Finds relevant content even with typos

    ### Examples:
    - "red sports car racing"
    - "person wearing blue jacket"
    - "sunset over mountains"
    - "dog playing in park"

    ### Tips for better results:
    - Use descriptive phrases rather than single words
    - Include colors, objects, actions, and settings
    - Be specific about what you're looking for
    """
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query must not be empty.")

    vector = embeddings_service.get_text_embedding(request.query)

    try:
        # For cross-modal search (text-to-image), use a lower score threshold
        # since CLIP cross-modal similarities are typically lower
        score_threshold = max(0.05, request.threshold)  # Minimum 0.05 for cross-modal

        hits = qdrant_service.search(
            vector=vector,
            collection_name="watched_frames",
            limit=request.limit,
            score_threshold=score_threshold,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    results: List[SearchResult] = [
        SearchResult(
            id=str(hit.id),
            score=hit.score,
            payload=hit.payload or {},
        )
        for hit in hits
    ]

    return results


@search_router.post(
    "/search-by/text/",
    response_model=List[GroupedSearchResult],
    summary="📝 Search by Text (Grouped)",
    description="Search for content using natural language queries and return results grouped by video",
    response_description="List of grouped search results by video with frames and signed URLs",
    tags=["🔍 Semantic Search"],
)
async def search_by_text_grouped(
    request: GroupedTextSearchRequest,
    current_user: User = Depends(require_api_key),
    embeddings_service: EmbeddingsService = Depends(get_embeddings_service),
    qdrant_service: QdrantService = Depends(get_qdrant_service),
) -> List[GroupedSearchResult]:
    """
    ## 🔤 Semantic Text Search (Grouped by Video)

    Search through video frames and content using natural language with AI-powered understanding.
    Returns results grouped by video with signed S3 URLs for frames and videos.

    ### Features:
    - **Semantic Understanding**: Goes beyond keyword matching
    - **Context Awareness**: Understands meaning and intent
    - **Multi-language Support**: Works across different languages
    - **Fuzzy Matching**: Finds relevant content even with typos
    - **Grouped Results**: Results organized by video with frame-level details
    - **Signed URLs**: Pre-signed S3 URLs for direct access to content

    ### Examples:
    - "red sports car racing"
    - "person wearing blue jacket"
    - "sunset over mountains"
    - "dog playing in park"

    ### Tips for better results:
    - Use descriptive phrases rather than single words
    - Include colors, objects, actions, and settings
    - Be specific about what you're looking for
    """
    import time
    from app.services.s3_service import S3Service

    start_time = time.time()

    if not request.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt must not be empty.")

    vector = embeddings_service.get_text_embedding(request.prompt)

    try:
        # For cross-modal search (text-to-image), use a lower score threshold
        # since CLIP cross-modal similarities are typically lower
        score_threshold = 0.05  # Minimum threshold for cross-modal search

        hits = qdrant_service.search(
            vector=vector,
            collection_name="watched_frames",
            limit=request.limit,
            score_threshold=score_threshold,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    # Group results by video (platform/video_code)
    grouped_results = {}
    for hit in hits:
        payload = hit.payload or {}
        platform = payload.get("platform", "unknown")
        video_code = payload.get("video_code", "unknown")
        video_id = f"{platform}/{video_code}"

        if video_id not in grouped_results:
            grouped_results[video_id] = []

        # Create frame result with all metadata in payload
        frame_result = {
            "id": str(hit.id),
            "score": hit.score,
            "payload": payload,  # All metadata goes in payload
        }

        grouped_results[video_id].append(frame_result)

    # Transform to expected format
    s3_service = S3Service()
    results = []

    for video_id, frames in grouped_results.items():
        if not frames:
            continue

        # Calculate scores
        scores = [frame["score"] for frame in frames]
        avg_score = sum(scores) / len(scores)
        max_score = max(scores)

        # Sort frames by score (descending)
        frames.sort(key=lambda x: x["score"], reverse=True)

        # Generate signed URLs for frames
        frames_with_paths = []
        for frame in frames:
            payload = frame["payload"]
            frame_path = payload.get("path", "")

            # Generate signed URL for frame
            try:
                from datetime import timedelta

                signed_frame_url = s3_service.generate_presigned_url(
                    bucket_name="oriane-frames",
                    object_name=frame_path,
                    expiration=timedelta(hours=1),
                )
            except Exception:
                signed_frame_url = f"s3://oriane-frames/{frame_path}"  # Fallback

            frames_with_paths.append(
                FrameWithPaths(
                    id=frame["id"],
                    score=frame["score"],
                    payload=payload,
                    frame_path=signed_frame_url,
                )
            )

        # Generate signed URL for video
        try:
            platform, video_code = video_id.split("/", 1)
            video_key = f"{platform}/{video_code}/video.mp4"
            signed_video_url = s3_service.generate_presigned_url(
                bucket_name="oriane-contents",
                object_name=video_key,
                expiration=timedelta(hours=1),
            )
        except Exception:
            signed_video_url = f"s3://oriane-contents/{video_id}/video.mp4"  # Fallback

        response_time = time.time() - start_time

        results.append(
            GroupedSearchResult(
                video_id=video_id,
                avg_score=avg_score,
                max_score=max_score,
                video_path=signed_video_url,
                frames=frames_with_paths,
                responsed_in=response_time,
            )
        )

    # Sort by max_score (descending)
    results.sort(key=lambda x: x.max_score, reverse=True)

    return results
