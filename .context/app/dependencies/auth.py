"""
Simple API key authentication dependencies.
"""
from typing import Optional
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import APIKeyHeader
from pydantic import BaseModel

from app.core.config import get_settings

settings = get_settings()

# Security schemes
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


class User(BaseModel):
    """User model for API key authentication."""
    id: str
    username: str
    auth_type: str = "api_key"


def verify_api_key(api_key: Optional[str] = Depends(api_key_header)) -> Optional[User]:
    """Verify API key authentication."""
    if not api_key:
        return None
    
    if not settings.API_KEY:
        return None
        
    if api_key != settings.API_KEY:
        return None
    
    return User(
        id="api_key_user",
        username="api_key",
        auth_type="api_key"
    )


def require_api_key(api_key_user: Optional[User] = Depends(verify_api_key)) -> User:
    """Require API key authentication."""
    if not api_key_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid API key required",
            headers={"WWW-Authenticate": "ApiKey"}
        )
    return api_key_user


# SDK dependency
def get_sdk(request: Request):
    """Dependency to get the SDK instance from app state."""
    return request.app.state.sdk
