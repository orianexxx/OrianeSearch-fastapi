"""
Base Pydantic models for API responses and common patterns.
"""
from typing import Any, Dict, Generic, List, Optional, TypeVar
from pydantic import BaseModel, Field
from datetime import datetime

T = TypeVar('T')


class BaseResponse(BaseModel):
    """Base response model for all API responses."""
    success: bool = True
    message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ErrorResponse(BaseResponse):
    """Standard error response model."""
    success: bool = False
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class ValidationErrorResponse(ErrorResponse):
    """Validation error response model."""
    error_code: str = "VALIDATION_ERROR"
    validation_errors: List[Dict[str, Any]] = Field(default_factory=list)


class SuccessResponse(BaseResponse, Generic[T]):
    """Generic success response with data."""
    data: T


class ListResponse(BaseResponse, Generic[T]):
    """Paginated list response."""
    data: List[T]
    total: int
    page: int = 1
    size: int = 10
    has_more: bool = False


class HealthStatus(BaseModel):
    """Health check status model."""
    status: str = Field(..., description="Service status", example="healthy")
    service: str = Field(..., description="Service name", example="OrianeSearch-fastapi")
    version: str = Field(..., description="Service version", example="1.0.0")
    environment: Optional[str] = Field(None, description="Environment", example="development")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    uptime_seconds: Optional[float] = None


class DetailedHealthStatus(HealthStatus):
    """Detailed health check with component status."""
    components: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Status of individual components"
    )


class MetricsResponse(BaseModel):
    """API metrics response model."""
    requests_total: int = Field(..., description="Total number of requests")
    requests_per_endpoint: Dict[str, int] = Field(
        default_factory=dict,
        description="Request count per endpoint"
    )
    avg_response_time_ms: float = Field(..., description="Average response time in milliseconds")
    error_rate: float = Field(..., description="Error rate as percentage")
    uptime_seconds: float = Field(..., description="Service uptime in seconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
