"""
Authentication dependencies.
"""
from typing import Optional, Union

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import APIKeyHeader, HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from app.auth.jwt import verify_token
from app.core.config import get_settings

settings = get_settings()

# Security schemes
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
bearer_scheme = HTTPBearer(auto_error=False)


class User(BaseModel):
    """User model for authentication."""
    id: str
    username: str
    auth_type: str  # "api_key" or "jwt"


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


def verify_jwt_token(credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme)) -> Optional[User]:
    """Verify JWT token authentication."""
    if not credentials or credentials.scheme.lower() != "bearer":
        return None
    
    payload = verify_token(credentials.credentials)
    if not payload:
        return None
    
    user_id = payload.get("sub")
    username = payload.get("username")
    
    if not user_id or not username:
        return None
    
    return User(
        id=user_id,
        username=username,
        auth_type="jwt"
    )


def get_current_user(
    jwt_user: Optional[User] = Depends(verify_jwt_token),
    api_key_user: Optional[User] = Depends(verify_api_key)
) -> User:
    """
    Get current authenticated user from either JWT or API key.
    This dependency supports both authentication methods.
    """
    user = jwt_user or api_key_user
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    return user


def get_current_user_optional(
    jwt_user: Optional[User] = Depends(verify_jwt_token),
    api_key_user: Optional[User] = Depends(verify_api_key)
) -> Optional[User]:
    """
    Optional authentication dependency.
    Returns user if authenticated, None otherwise.
    """
    return jwt_user or api_key_user


def require_api_key(api_key_user: Optional[User] = Depends(verify_api_key)) -> User:
    """Require API key authentication specifically."""
    if not api_key_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid API key required",
            headers={"WWW-Authenticate": "ApiKey"}
        )
    return api_key_user


def require_jwt(jwt_user: Optional[User] = Depends(verify_jwt_token)) -> User:
    """Require JWT authentication specifically."""
    if not jwt_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid JWT token required",
            headers={"WWW-Authenticate": "Bearer"}
        )
    return jwt_user
