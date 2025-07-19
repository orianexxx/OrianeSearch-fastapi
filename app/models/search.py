"""
Search-related Pydantic models.
"""
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, validator
from enum import Enum


class SearchType(str, Enum):
    """Search type enumeration."""
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    MULTIMODAL = "multimodal"


class SearchResult(BaseModel):
    """Individual search result model."""
    id: str = Field(..., description="Unique identifier for the result")
    score: float = Field(..., description="Similarity score", ge=0.0, le=1.0)
    content_type: Optional[str] = Field(None, description="Type of content")
    title: Optional[str] = Field(None, description="Content title")
    description: Optional[str] = Field(None, description="Content description")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    thumbnail_url: Optional[str] = Field(None, description="Thumbnail URL if applicable")
    source_url: Optional[str] = Field(None, description="Original source URL")


class TextSearchRequest(BaseModel):
    """Text search request model."""
    query: str = Field(..., min_length=1, max_length=1000, description="Search query text")
    limit: int = Field(10, ge=1, le=100, description="Maximum number of results")
    threshold: float = Field(0.0, ge=0.0, le=1.0, description="Minimum similarity score")
    filters: Optional[Dict[str, Any]] = Field(None, description="Additional search filters")


class ImageSearchRequest(BaseModel):
    """Image search request model (for form data)."""
    limit: int = Field(10, ge=1, le=100, description="Maximum number of results")
    threshold: float = Field(0.0, ge=0.0, le=1.0, description="Minimum similarity score")
    filters: Optional[Dict[str, Any]] = Field(None, description="Additional search filters")


class MultimodalSearchRequest(BaseModel):
    """Multimodal search request model."""
    text_query: Optional[str] = Field(None, max_length=1000, description="Text component of search")
    text_weight: float = Field(0.5, ge=0.0, le=1.0, description="Weight for text component")
    image_weight: float = Field(0.5, ge=0.0, le=1.0, description="Weight for image component")
    limit: int = Field(10, ge=1, le=100, description="Maximum number of results")
    threshold: float = Field(0.0, ge=0.0, le=1.0, description="Minimum similarity score")
    filters: Optional[Dict[str, Any]] = Field(None, description="Additional search filters")

    @validator('image_weight')
    def validate_weights_sum(cls, v, values):
        text_weight = values.get('text_weight', 0.5)
        if abs(text_weight + v - 1.0) > 0.01:  # Allow small floating point errors
            raise ValueError('text_weight + image_weight must equal 1.0')
        return v


class SearchResponse(BaseModel):
    """Search response model."""
    results: List[SearchResult] = Field(default_factory=list)
    total_found: int = Field(0, description="Total number of results found")
    search_type: SearchType = Field(..., description="Type of search performed")
    query_metadata: Dict[str, Any] = Field(default_factory=dict, description="Query processing metadata")
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")


class SimilarContentRequest(BaseModel):
    """Request to find similar content to an existing item."""
    content_id: str = Field(..., description="ID of the content to find similar items for")
    content_type: Optional[SearchType] = Field(None, description="Type of content")
    limit: int = Field(10, ge=1, le=100, description="Maximum number of results")
    threshold: float = Field(0.0, ge=0.0, le=1.0, description="Minimum similarity score")
    exclude_self: bool = Field(True, description="Whether to exclude the original item from results")
