from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from app.models.search import ImageSearchRequest, TextSearchRequest, SearchResult
from app.auth.dependencies import require_api_key, User
from typing import List
import io
from PIL import Image
import sys
from pathlib import Path

# Add the context services to path
context_services_path = Path(__file__).parents[3] / ".context" / "src"
if context_services_path.exists():
    sys.path.insert(0, str(context_services_path))

try:
    from services import embeddings_service, qdrant_service
except ImportError:
    from ...services import embeddings_service, qdrant_service

search_router = APIRouter()

# Dependency functions
def get_embeddings_service():
    """Dependency to get embeddings service."""
    return embeddings_service

def get_qdrant_service():
    """Dependency to get qdrant service."""
    return qdrant_service

@search_router.post("/image", response_model=List[SearchResult])
async def search_by_image(
    file: UploadFile = File(..., description="The image file to search with."),
    limit: int = 5,
    current_user: User = Depends(require_api_key)
) -> List[SearchResult]:
    """
    Perform an image-based search in the Qdrant collection using an uploaded image.

    Args:
        file: Image file to search with.
        limit: Maximum number of search results.

    Returns:
        List of search results containing metadata and scores.

    Raises:
        HTTPException: If image validation or embedding fails.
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
        hits = qdrant_service.search(vector=vector, limit=limit)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(exc)}")

    results: List[SearchResult] = [
        SearchResult(
            id=str(hit.id), 
            score=hit.score, 
            metadata=hit.payload or {},
            content_type="image"
        ) for hit in hits
    ]

    return results


@search_router.post("/text", response_model=List[SearchResult])
async def search_by_text(
    request: TextSearchRequest,
    current_user: User = Depends(require_api_key)
) -> List[SearchResult]:
    """
    Search the **watched_frames** Qdrant collection by a text prompt.
    """
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Prompt must not be empty.")

    vector = embeddings_service.get_text_embedding(request.query)

    try:
        hits = qdrant_service.search(vector=vector, limit=request.limit)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    results: List[SearchResult] = [
        SearchResult(
            id=str(hit.id), 
            score=hit.score, 
            metadata=hit.payload or {},
            content_type="text"
        ) for hit in hits
    ]

    return results

