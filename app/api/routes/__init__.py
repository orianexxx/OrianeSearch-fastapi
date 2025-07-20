"""
API routes package.
"""

from fastapi import APIRouter

from .content_minimal import content_router
# from .search import search_router
# from .embeddings import embeddings_router
# from .user_content import user_content_router

# Create main API router
api_router = APIRouter()

# Include routers
api_router.include_router(content_router, prefix="/content", tags=["content"])
# api_router.include_router(search_router, prefix="/search", tags=["search"])
# api_router.include_router(embeddings_router, prefix="/embeddings", tags=["embeddings"])
# api_router.include_router(user_content_router, prefix="/user", tags=["user"])

__all__ = ['api_router', 'content_router']
