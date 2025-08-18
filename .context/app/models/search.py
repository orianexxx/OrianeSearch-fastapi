"""
Search-related models and schemas.
"""

from typing import List, Dict, Any, Optional
from enum import Enum
from pydantic import BaseModel, Field, validator


class SearchType(str, Enum):
    """Types of search operations."""

    TEXT = "text"
    IMAGE = "image"
    MULTIMODAL = "multimodal"


class SearchResult(BaseModel):
    """Individual search result model."""

    id: str = Field(..., description="Unique identifier for the result")
    score: float = Field(..., description="Similarity score", ge=0.0, le=1.0)
    payload: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata payload"
    )


# New models for grouped search results (matches TypeScript client expectations)
class FrameWithPaths(BaseModel):
    """Frame with S3 paths for grouped search results."""

    id: str = Field(..., description="Frame ID")
    score: float = Field(..., description="Similarity score")
    payload: Dict[str, Any] = Field(..., description="Frame metadata payload")
    frame_path: str = Field(..., description="Signed S3 URL for frame")


class GroupedSearchResult(BaseModel):
    """Grouped search result by video."""

    video_id: str = Field(..., description="Video identifier (platform/video_code)")
    avg_score: float = Field(..., description="Average score of all frames")
    max_score: float = Field(..., description="Maximum score among frames")
    video_path: str = Field(..., description="Signed S3 URL for video")
    frames: List[FrameWithPaths] = Field(..., description="List of matching frames")
    responsed_in: float = Field(..., description="Response time in seconds")


class TextSearchRequest(BaseModel):
    """Text search request model."""

    query: str = Field(
        ..., min_length=1, max_length=1000, description="Search query text"
    )
    limit: int = Field(10, ge=1, le=100, description="Maximum number of results")
    threshold: float = Field(
        0.0, ge=0.0, le=1.0, description="Minimum similarity score"
    )
    filters: Optional[Dict[str, Any]] = Field(
        None, description="Additional search filters"
    )


class GroupedTextSearchRequest(BaseModel):
    """Grouped text search request model (matches client expectations)."""

    prompt: str = Field(
        ..., min_length=1, max_length=1000, description="Search prompt text"
    )
    limit: int = Field(50, ge=1, le=100, description="Maximum number of results")


class ImageSearchRequest(BaseModel):
    """Image search request model (for form data)."""

    limit: int = Field(10, ge=1, le=100, description="Maximum number of results")
    threshold: float = Field(
        0.0, ge=0.0, le=1.0, description="Minimum similarity score"
    )
    filters: Optional[Dict[str, Any]] = Field(
        None, description="Additional search filters"
    )


class MultimodalSearchRequest(BaseModel):
    """Multimodal search request model."""

    text_query: Optional[str] = Field(
        None, max_length=1000, description="Text component of search"
    )
    text_weight: float = Field(
        0.5, ge=0.0, le=1.0, description="Weight for text component"
    )
    image_weight: float = Field(
        0.5, ge=0.0, le=1.0, description="Weight for image component"
    )
    limit: int = Field(10, ge=1, le=100, description="Maximum number of results")
    threshold: float = Field(
        0.0, ge=0.0, le=1.0, description="Minimum similarity score"
    )
    filters: Optional[Dict[str, Any]] = Field(
        None, description="Additional search filters"
    )

    @validator("image_weight")
    def validate_weights_sum(cls, v, values):
        text_weight = values.get("text_weight", 0.5)
        if abs(text_weight + v - 1.0) > 0.01:  # Allow small floating point errors
            raise ValueError("text_weight + image_weight must equal 1.0")
        return v


class SearchResponse(BaseModel):
    """Search response model."""

    results: List[SearchResult] = Field(default_factory=list)
    total_found: int = Field(0, description="Total number of results found")
    search_type: SearchType = Field(..., description="Type of search performed")
    query_metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Query processing metadata"
    )
    processing_time_ms: float = Field(
        ..., description="Processing time in milliseconds"
    )


class SimilarContentRequest(BaseModel):
    """Request to find similar content to an existing item."""

    item_id: str = Field(..., description="ID of the item to find similar content for")
    limit: int = Field(
        10, ge=1, le=100, description="Maximum number of similar items to return"
    )
    threshold: float = Field(
        0.0, ge=0.0, le=1.0, description="Minimum similarity score"
    )
    filters: Optional[Dict[str, Any]] = Field(
        None, description="Additional search filters"
    )
