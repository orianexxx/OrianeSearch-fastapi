from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from app.auth.dependencies import require_api_key, User
from typing import List, Dict, Any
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

logger = logging.getLogger(__name__)

# Constants
ALLOWED_COLLECTIONS = ["user_images", "user_videos", "watched_frames"]

embeddings_router = APIRouter()

# Dependency functions
def get_qdrant_service():
    """Dependency to get qdrant service."""
    return qdrant_service

# Models
class GetEmbeddingsRequest(BaseModel):
    collection_name: str
    embedding_id: str

class EmbeddingsResponse(BaseModel):
    embedding_id: str
    collection_name: str
    vector: List[float]
    payload: Dict[str, Any]

@embeddings_router.post("/", response_model=EmbeddingsResponse)
async def get_embeddings(
    request: GetEmbeddingsRequest,
    current_user: User = Depends(require_api_key)
) -> EmbeddingsResponse:
    """
    Retrieve vector embeddings from a specified collection in the vector database.

    Args:
        request: Request containing collection name and embedding ID.

    Returns:
        EmbeddingsResponse containing the vector and associated payload.

    Raises:
        HTTPException: If an invalid parameter is provided or retrieval fails.
    """
    if request.collection_name not in ALLOWED_COLLECTIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid collection name. Must be one of: {', '.join(ALLOWED_COLLECTIONS)}",
        )

    if not request.embedding_id.strip():
        raise HTTPException(status_code=400, detail="Embedding ID must be a non-empty string.")

    try:
        client = qdrant_service._client()

        points = client.retrieve(
            collection_name=request.collection_name,
            ids=[request.embedding_id],
            with_payload=True,
            with_vectors=True,
        )

        if not points:
            raise HTTPException(
                status_code=404,
                detail=f"No embedding found with ID {request.embedding_id} in collection {request.collection_name}",
            )

        point = points[0]

        if not point.vector:
            raise HTTPException(
                status_code=404, detail=f"No vector found for embedding ID {request.embedding_id}"
            )

        return EmbeddingsResponse(
            embedding_id=request.embedding_id,
            collection_name=request.collection_name,
            vector=point.vector,
            payload=point.payload or {},
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(
            f"Failed to fetch embedding ID {request.embedding_id} from collection {request.collection_name}: {exc}"
        )
        raise HTTPException(status_code=500, detail=f"Failed to retrieve embeddings: {str(exc)}")
