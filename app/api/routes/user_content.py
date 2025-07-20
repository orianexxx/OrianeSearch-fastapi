from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from app.auth.dependencies import require_api_key, User
from typing import List
import logging
import sys
from pathlib import Path

# Add the context services to path
context_services_path = Path(__file__).parents[3] / ".context" / "src"
if context_services_path.exists():
    sys.path.insert(0, str(context_services_path))

try:
    from services import qdrant_service
except ImportError:
    from ...services import qdrant_service

user_content_router = APIRouter()

# Dependency functions
def get_qdrant_service():
    """Dependency to get qdrant service."""
    return qdrant_service

# Models
class UserImageSearchRequest(BaseModel):
    user_id: str
    image_id: str
    limit: int = 5

class UserVideoSearchRequest(BaseModel):
    user_id: str
    video_id: str
    limit: int = 5

class SearchResult(BaseModel):
    id: str
    score: float
    payload: dict

class FrameSearchResult(BaseModel):
    frame_id: str
    frame_number: int
    frame_second: float
    score: float
    payload: dict
    source_video_id: str

class VideoSearchResult(BaseModel):
    video_id: str
    total_frames: int
    frame_results: List[FrameSearchResult]

@user_content_router.post("/search-by-image", response_model=List[SearchResult])
async def search_by_user_image(
    request: UserImageSearchRequest,
    current_user: User = Depends(require_api_key)
) -> List[SearchResult]:
    """
    Search watched_frames collection for embeddings matching a user's image.
    """
    try:
        embedding, _ = qdrant_service.fetch_embedding(
            collection="user_images", user_id=request.user_id, entry_id=request.image_id
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error retrieving image embedding: {str(exc)}")

    try:
        hits = qdrant_service.search(
            vector=embedding, limit=request.limit, collection="watched_frames"
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(exc)}")

    results: List[SearchResult] = [
        SearchResult(id=str(hit.id), score=hit.score, payload=hit.payload or {}) for hit in hits
    ]

    return results

@user_content_router.post("/search-by-video", response_model=List[FrameSearchResult])
async def search_by_user_video(
    request: UserVideoSearchRequest,
    current_user: User = Depends(require_api_key)
) -> List[FrameSearchResult]:
    """
    Search watched_frames collection for embeddings matching a user's video frames.
    """
    try:
        frame_embeddings = qdrant_service.fetch_all_video_embeddings(
            collection="user_videos", user_id=request.user_id, video_id=request.video_id
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Error retrieving video embeddings: {str(exc)}"
        )

    if not frame_embeddings:
        raise HTTPException(status_code=404, detail=f"No frames found for video {request.video_id}")

    all_results = []

    for frame_vector, frame_metadata in frame_embeddings:
        try:
            hits = qdrant_service.search(
                vector=frame_vector, limit=request.limit, collection="watched_frames"
            )

            for hit in hits:
                all_results.append(
                    FrameSearchResult(
                        frame_id=str(hit.id),
                        frame_number=(
                            frame_metadata.get("frame_number", 0) if frame_metadata else 0
                        ),
                        frame_second=(
                            frame_metadata.get("frame_second", 0.0) if frame_metadata else 0.0
                        ),
                        score=hit.score,
                        payload=hit.payload or {},
                        source_video_id=hit.payload.get("video_id", "unknown") if hit.payload else "unknown",
                    )
                )

        except Exception as exc:
            print(f"Error searching with frame {frame_metadata}: {exc}")
            continue

    if not all_results:
        return []

    all_results.sort(key=lambda x: x.score, reverse=True)

    return all_results
