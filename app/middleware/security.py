"""
Security Middleware

Provides security headers and rate limiting middleware for the FastAPI application.
"""
import time
from typing import Dict, Tuple
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
from app.core.config import get_settings

settings = get_settings()

# In-memory rate limiting store
# In production, use Redis for distributed rate limiting
rate_limit_store: Dict[str, Dict[str, float]] = {}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware to add security headers."""
    
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; script-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; img-src 'self' https://fastapi.tiangolo.com; connect-src 'self';"
        
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple in-memory rate limiting middleware."""
    
    def __init__(self, app, requests_per_minute: int = None, window_seconds: int = None):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute or settings.RATE_LIMIT_REQUESTS
        self.window_seconds = window_seconds or settings.RATE_LIMIT_WINDOW_SECONDS
    
    def get_client_identifier(self, request: Request) -> str:
        """Get client identifier for rate limiting."""
        # Try to get real IP from headers (for reverse proxy setups)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fall back to direct client IP
        if request.client:
            return request.client.host
        
        return "unknown"
    
    def is_rate_limited(self, client_id: str) -> Tuple[bool, Dict[str, str]]:
        """Check if client is rate limited."""
        current_time = time.time()
        
        if client_id not in rate_limit_store:
            rate_limit_store[client_id] = {}
        
        client_data = rate_limit_store[client_id]
        
        # Clean old entries
        cutoff_time = current_time - self.window_seconds
        client_data = {
            timestamp: data for timestamp, data in client_data.items()
            if float(timestamp) > cutoff_time
        }
        rate_limit_store[client_id] = client_data
        
        # Count requests in current window
        request_count = len(client_data)
        
        headers = {
            "X-RateLimit-Limit": str(self.requests_per_minute),
            "X-RateLimit-Remaining": str(max(0, self.requests_per_minute - request_count - 1)),
            "X-RateLimit-Reset": str(int(current_time + self.window_seconds))
        }
        
        if request_count >= self.requests_per_minute:
            return True, headers
        
        # Add current request
        rate_limit_store[client_id][str(current_time)] = {"timestamp": current_time}
        
        return False, headers
    
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/docs", "/openapi.json"]:
            return await call_next(request)
        
        client_id = self.get_client_identifier(request)
        is_limited, headers = self.is_rate_limited(client_id)
        
        if is_limited:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests"},
                headers=headers
            )
        
        response = await call_next(request)
        
        # Add rate limit headers to response
        for key, value in headers.items():
            response.headers[key] = value
        
        return response


def cleanup_rate_limit_store():
    """Clean up old entries from rate limit store."""
    current_time = time.time()
    cutoff_time = current_time - settings.RATE_LIMIT_WINDOW_SECONDS * 2  # Keep some buffer
    
    clients_to_remove = []
    
    for client_id, client_data in rate_limit_store.items():
        # Clean old entries for this client
        cleaned_data = {
            timestamp: data for timestamp, data in client_data.items()
            if float(timestamp) > cutoff_time
        }
        
        if not cleaned_data:
            clients_to_remove.append(client_id)
        else:
            rate_limit_store[client_id] = cleaned_data
    
    # Remove empty clients
    for client_id in clients_to_remove:
        del rate_limit_store[client_id]
