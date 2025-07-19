"""
Authentication API routes.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBasicCredentials, HTTPBasic
from pydantic import BaseModel

from app.auth.jwt import create_tokens, refresh_access_token, verify_password, get_password_hash
from app.auth.dependencies import User, require_jwt
from app.core.config import get_settings

router = APIRouter()
settings = get_settings()
security = HTTPBasic()

# Simple in-memory user store for demo (replace with database)
# In production, this should be stored in a database with proper user management
DEMO_USERS = {
    "demo": get_password_hash("demo123"),  # username: demo, password: demo123
    "admin": get_password_hash("admin123")  # username: admin, password: admin123
}


class TokenResponse(BaseModel):
    """Token response model."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefreshRequest(BaseModel):
    """Token refresh request model."""
    refresh_token: str


class TokenRefreshResponse(BaseModel):
    """Token refresh response model."""
    access_token: str
    token_type: str = "bearer"


def authenticate_user(username: str, password: str) -> bool:
    """Authenticate a user with username and password."""
    if username not in DEMO_USERS:
        return False
    
    stored_password = DEMO_USERS[username]
    return verify_password(password, stored_password)


@router.post("/login", response_model=TokenResponse, tags=["auth"])
async def login(credentials: HTTPBasicCredentials = Depends(security)) -> TokenResponse:
    """
    Authenticate user and return JWT tokens.
    
    Uses HTTP Basic Authentication for login.
    Returns access and refresh tokens.
    """
    if not authenticate_user(credentials.username, credentials.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    
    tokens = create_tokens(
        user_id=credentials.username,
        username=credentials.username
    )
    
    return TokenResponse(**tokens)


@router.post("/refresh", response_model=TokenRefreshResponse, tags=["auth"])
async def refresh_token(token_request: TokenRefreshRequest) -> TokenRefreshResponse:
    """
    Refresh an access token using a refresh token.
    """
    new_access_token = refresh_access_token(token_request.refresh_token)
    
    if not new_access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    return TokenRefreshResponse(
        access_token=new_access_token,
        token_type="bearer"
    )


@router.get("/me", tags=["auth"])
async def get_current_user_info(current_user: User = Depends(require_jwt)) -> dict:
    """
    Get current user information.
    Requires JWT authentication.
    """
    return {
        "id": current_user.id,
        "username": current_user.username,
        "auth_type": current_user.auth_type
    }


@router.post("/logout", tags=["auth"])
async def logout(current_user: User = Depends(require_jwt)) -> dict:
    """
    Logout endpoint.
    
    Note: This is a placeholder. In production, you might want to:
    - Maintain a blacklist of revoked tokens
    - Use Redis to store blacklisted tokens
    - Implement proper token revocation
    """
    return {"message": "Successfully logged out", "user": current_user.username}
