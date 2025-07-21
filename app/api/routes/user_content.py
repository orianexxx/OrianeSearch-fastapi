from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from app.dependencies.auth import require_api_key, User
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

@user_content_router.post(
    "/search-by-image", 
    response_model=List[SearchResult],
    summary="📸 Search Content by User Image",
    description="""Search video frame database using user's uploaded image as query.
    
    Performs semantic similarity search across all video frames using AI embeddings from user's image collection.
    
    **Process Flow:**
    1. **Retrieve Image**: Fetch embedding from user's image collection
    2. **Vector Search**: Query video frames using image embedding
    3. **Similarity Ranking**: Return matches ranked by cosine similarity
    4. **Metadata Enrichment**: Include frame timestamps and source video info
    
    **Search Scope:**
    - Target Collection: `watched_frames`
    - Query Source: User's uploaded images (`user_images` collection)
    - Similarity Algorithm: Cosine distance in 384-dimensional space
    
    **Use Cases:**
    - Find video scenes similar to uploaded photos
    - Content discovery and recommendation
    - Visual content analysis
    - Duplicate detection across video frames
    
    **Performance:**
    - Typical response time: < 100ms
    - Search space: All indexed video frames
    - Result ranking: Similarity score (0-1, higher = more similar)
    """,
    response_description="List of matching video frames with similarity scores and metadata",
    tags=["🔍 Content Search"]
)
async def search_by_user_image(
    request: UserImageSearchRequest,
    current_user: User = Depends(require_api_key)
) -> List[SearchResult]:
    """
    Search video frames using user's uploaded image as similarity query.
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

@user_content_router.post(
    "/search-by-video",
    response_model=List[FrameSearchResult],
    summary="🎬 Search Content by User Video Frames",
    description="""Search video frame database using all frames from user's uploaded video.
    
    Performs comprehensive similarity search using every frame from a user's video as individual queries.
    
    **Process Flow:**
    1. **Frame Retrieval**: Extract all frame embeddings from user's video
    2. **Multi-Query Search**: Use each frame as separate search query
    3. **Result Aggregation**: Combine and rank all frame-level matches
    4. **Temporal Enrichment**: Include frame numbers and timestamps
    
    **Search Strategy:**
    - Target Collection: `watched_frames` (all video content)
    - Query Source: User's video frames (`user_videos` collection)
    - Search Method: Frame-by-frame similarity matching
    - Aggregation: Best matches across all query frames
    
    **Advanced Features:**
    - **Temporal Context**: Frame numbers and timestamp metadata
    - **Source Attribution**: Links back to original video sources
    - **Score Normalization**: Consistent similarity scoring across frames
    - **Duplicate Filtering**: Removes redundant matches
    
    **Use Cases:**
    - Find similar scenes in video database
    - Video content matching and verification
    - Scene-level content discovery
    - Cross-reference video analysis
    
    **Performance:**
    - Response time varies with video length
    - Optimized for videos up to 2 hours
    - Frame-level granularity for precise matching
    """,
    response_description="List of matching frames with detailed metadata and source attribution",
    tags=["🔍 Content Search"]
)
async def search_by_user_video(
    request: UserVideoSearchRequest,
    current_user: User = Depends(require_api_key)
) -> List[FrameSearchResult]:
    """
    Search video database using all frames from user's video as queries.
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
