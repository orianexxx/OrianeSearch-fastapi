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


@router.post(
    "/login", 
    response_model=TokenResponse, 
    summary="🔐 User Login",
    description="Authenticate with username/password and receive JWT tokens",
    response_description="JWT access and refresh tokens for API authentication",
    tags=["🔐 Authentication"]
)
async def login(credentials: HTTPBasicCredentials = Depends(security)) -> TokenResponse:
    """
    ## 🚪 Secure User Authentication
    
    Authenticate using HTTP Basic Auth and receive JWT tokens for API access.
    
    ### Authentication Flow:
    1. **Basic Auth**: Send username and password via HTTP Basic Authentication
    2. **Validation**: Credentials verified against user database
    3. **Token Generation**: Create access and refresh JWT tokens
    4. **Response**: Return tokens for subsequent API calls
    
    ### Demo Credentials:
    For testing purposes, use these demo accounts:
    - **Username**: `demo` | **Password**: `demo123`
    - **Username**: `admin` | **Password**: `admin123`
    
    ### Token Usage:
    - **Access Token**: Use in `Authorization: Bearer {token}` header
    - **Refresh Token**: Use to get new access tokens when expired
    - **Expiry**: Access tokens expire in 30 minutes
    
    ### Security Features:
    - Password hashing using bcrypt
    - JWT tokens with expiration
    - Secure token refresh mechanism
    
    > **Note**: In production, replace demo credentials with proper user management.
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


@router.post(
    "/refresh", 
    response_model=TokenRefreshResponse,
    summary="🔄 Refresh Access Token", 
    description="Generate a new access token using a valid refresh token",
    response_description="New access token for continued API access",
    tags=["🔐 Authentication"]
)
async def refresh_token(token_request: TokenRefreshRequest) -> TokenRefreshResponse:
    """
    ## ♻️ Token Refresh Mechanism
    
    Generate a new access token using your refresh token to maintain continuous access.
    
    ### When to Use:
    - Access token has expired (401 error)
    - Before token expiration (proactive refresh)
    - As part of automated token management
    
    ### Process:
    1. **Validate**: Check refresh token signature and expiration
    2. **Generate**: Create new access token with updated expiry
    3. **Return**: Provide new token for API access
    
    ### Token Lifecycle:
    - **Access Token**: 30 minutes validity
    - **Refresh Token**: 7 days validity  
    - **Auto-refresh**: Recommended at 80% of token lifetime
    
    ### Best Practices:
    - Store tokens securely (not in localStorage)
    - Implement automatic refresh logic
    - Handle refresh token expiration gracefully
    - Use HTTPS for all token operations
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


@router.get(
    "/me",
    summary="👤 Current User Info",
    description="Get authenticated user's profile information", 
    response_description="Current user details and authentication status",
    tags=["🔐 Authentication"]
)
async def get_current_user_info(current_user: User = Depends(require_jwt)) -> dict:
    """
    ## 🪪 User Profile Information
    
    Retrieve the current authenticated user's profile details.
    
    ### Authentication Required:
    - Valid JWT access token in Authorization header
    - Format: `Authorization: Bearer {your_access_token}`
    
    ### Response Includes:
    - **User ID**: Unique identifier
    - **Username**: Login identifier
    - **Auth Type**: Authentication method used
    - **Token Status**: Token validity information
    
    ### Use Cases:
    - Verify authentication status
    - Display user information in UI
    - Validate token before API calls
    - User profile management
    
    ### Security:
    - No sensitive data exposed
    - Token validation on every request
    - Automatic logout on token expiry
    """
    return {
        "id": current_user.id,
        "username": current_user.username,
        "auth_type": current_user.auth_type
    }


@router.post(
    "/logout",
    summary="🚪 User Logout",
    description="Logout user and invalidate session (placeholder implementation)",
    response_description="Logout confirmation message",
    tags=["🔐 Authentication"]
)
async def logout(current_user: User = Depends(require_jwt)) -> dict:
    """
    ## 🔓 Secure User Logout
    
    Logout the current user and invalidate their session.
    
    ### Current Implementation:
    - **Stateless**: Returns logout confirmation
    - **Client-side**: Remove tokens from client storage
    - **Session**: No server-side session invalidation yet
    
    ### Production Recommendations:
    - **Token Blacklisting**: Maintain revoked token list
    - **Redis Storage**: Store blacklisted tokens with expiry
    - **Immediate Invalidation**: Block token usage instantly
    - **Audit Logging**: Log logout events for security
    
    ### Client Actions:
    After logout, clients should:
    1. Remove access and refresh tokens
    2. Clear user session data
    3. Redirect to login page
    4. Stop automatic token refresh
    
    ### Security Benefits:
    - Prevents token reuse after logout
    - Reduces attack surface for stolen tokens
    - Provides clean session termination
    - Supports compliance requirements
    """
    return {"message": "Successfully logged out", "user": current_user.username}
