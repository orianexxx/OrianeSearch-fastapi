"""
API routes package.
"""

from fastapi import APIRouter

from .content_minimal import content_router
from .search import search_router
from .embeddings import embeddings_router
from .user_content import user_content_router
from .add_content import add_content_router
from .auth import router as auth_router

# Create main API router
api_router = APIRouter()

# Include routers with improved organization
api_router.include_router(auth_router, prefix="/auth")
api_router.include_router(add_content_router, prefix="/add")
api_router.include_router(search_router, prefix="/search")
api_router.include_router(user_content_router, prefix="/user", tags=["👤 User Management"])
api_router.include_router(embeddings_router, prefix="/embeddings", tags=["🧠 AI & Embeddings"])
api_router.include_router(content_router, prefix="/content", tags=["📋 Content Management"])

__all__ = ['api_router', 'content_router', 'search_router', 'embeddings_router', 'user_content_router', 'add_content_router', 'auth_router']
