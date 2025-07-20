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

@search_router.post(
    "/image", 
    response_model=List[SearchResult],
    summary="🔍 Search by Image",
    description="Upload an image and find visually similar content using AI-powered vector search",
    response_description="List of similar images with similarity scores and metadata",
    tags=["🔍 Semantic Search"]
)
async def search_by_image(
    file: UploadFile = File(
        ..., 
        description="Image file (JPG, PNG, WebP) to search with. Max size: 10MB",
        media_type="image/*"
    ),
    limit: int = 5,
    current_user: User = Depends(require_api_key)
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


@search_router.post(
    "/text", 
    response_model=List[SearchResult],
    summary="📝 Search by Text",
    description="Search for content using natural language queries with semantic understanding",
    response_description="List of matching content with relevance scores and metadata",
    tags=["🔍 Semantic Search"]
)
async def search_by_text(
    request: TextSearchRequest,
    current_user: User = Depends(require_api_key)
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

