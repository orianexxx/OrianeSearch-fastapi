from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Request
from pydantic import BaseModel
from app.dependencies.auth import require_api_key, User, get_sdk
from app.services.embeddings_service import EmbeddingsService
from app.services.qdrant_service import QdrantService
from typing import List, Dict, Any
import logging
import io
from pathlib import Path
from PIL import Image

logger = logging.getLogger(__name__)

# Constants
ALLOWED_COLLECTIONS = ["user_images", "user_videos", "watched_frames"]

embeddings_router = APIRouter()

# Dependency functions
def get_embeddings_service(request: Request) -> EmbeddingsService:
    """Dependency to get embeddings service with SDK."""
    sdk = get_sdk(request)
    return EmbeddingsService(sdk=sdk)

def get_qdrant_service() -> QdrantService:
    """Dependency to get qdrant service."""
    return QdrantService()

# Models
class GetEmbeddingsRequest(BaseModel):
    collection_name: str
    embedding_id: str

class EmbeddingsResponse(BaseModel):
    embedding_id: str
    collection_name: str
    vector: List[float]
    payload: Dict[str, Any]

class TextEmbeddingRequest(BaseModel):
    text: str

class TextEmbeddingResponse(BaseModel):
    text: str
    vector: List[float]
    vector_length: int

class ImageEmbeddingResponse(BaseModel):
    filename: str
    vector: List[float]
    vector_length: int

@embeddings_router.post("/", response_model=EmbeddingsResponse)
async def get_embeddings(
    request: GetEmbeddingsRequest,
    current_user: User = Depends(require_api_key),
    qdrant_service: QdrantService = Depends(get_qdrant_service)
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
        client = qdrant_service.client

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

@embeddings_router.post("/text", response_model=TextEmbeddingResponse)
async def get_text_embedding(
    request: TextEmbeddingRequest,
    current_user: User = Depends(require_api_key),
    embeddings_service: EmbeddingsService = Depends(get_embeddings_service)
) -> TextEmbeddingResponse:
    """
    Generate vector embeddings from text using AI-powered text encoding.
    
    Args:
        request: Request containing the text to encode.
        
    Returns:
        TextEmbeddingResponse containing the generated embedding vector.
        
    Raises:
        HTTPException: If text is empty or embedding generation fails.
    """
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text must not be empty.")
    
    try:
        logger.info(f"Generating text embedding for: {request.text[:50]}...")
        vector = embeddings_service.get_text_embedding(request.text)
        
        return TextEmbeddingResponse(
            text=request.text,
            vector=vector,
            vector_length=len(vector)
        )
    except Exception as exc:
        logger.error(f"Failed to generate text embedding: {exc}")
        raise HTTPException(status_code=500, detail=f"Failed to generate text embedding: {str(exc)}")

@embeddings_router.post("/image", response_model=ImageEmbeddingResponse)
async def get_image_embedding(
    file: UploadFile = File(..., description="Image file (JPG, PNG, WebP) to generate embeddings for"),
    current_user: User = Depends(require_api_key),
    embeddings_service: EmbeddingsService = Depends(get_embeddings_service)
) -> ImageEmbeddingResponse:
    """
    Generate vector embeddings from an image using AI-powered image encoding.
    
    Args:
        file: Image file to process (supports JPG, PNG, WebP, TIFF).
        
    Returns:
        ImageEmbeddingResponse containing the generated embedding vector.
        
    Raises:
        HTTPException: If file is not an image or embedding generation fails.
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image.")
    
    try:
        # Read and process the image
        image_bytes = await file.read()
        if not image_bytes:
            raise HTTPException(status_code=400, detail="Empty image file.")
        
        image = Image.open(io.BytesIO(image_bytes))
        if image.mode != "RGB":
            image = image.convert("RGB")
        
        logger.info(f"Generating image embedding for: {file.filename}")
        vector = embeddings_service.get_image_embedding(image)
        
        return ImageEmbeddingResponse(
            filename=file.filename or "unknown",
            vector=vector,
            vector_length=len(vector)
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Failed to generate image embedding: {exc}")
        raise HTTPException(status_code=500, detail=f"Failed to generate image embedding: {str(exc)}")
