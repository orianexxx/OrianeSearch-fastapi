"""
API routes package.
"""

from fastapi import APIRouter

from .content_minimal import content_router
from .search import search_router
from .embeddings import embeddings_router
from .user_content import user_content_router
from .add_content import add_content_router

# Create main API router
api_router = APIRouter()

# Include routers with improved organization
# Order: 1. Semantic Search, 2. Content Upload, 3. Content Search, 4. Embeddings
api_router.include_router(search_router, prefix="/search")
api_router.include_router(add_content_router, prefix="/add")
api_router.include_router(user_content_router, prefix="/user", tags=["🔍 Content Search"])
api_router.include_router(embeddings_router, prefix="/embeddings", tags=["🧠 Embeddings"])
api_router.include_router(content_router, prefix="/content", tags=["📋 Content Management"])

__all__ = ['api_router', 'content_router', 'search_router', 'embeddings_router', 'user_content_router', 'add_content_router']
