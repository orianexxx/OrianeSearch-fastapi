# Authentication and Security

This document describes the authentication and security features implemented in the FastAPI application.

## Authentication Methods

The application supports two authentication methods:

### 1. API Key Authentication
- Header-based authentication using `X-API-Key` header
- Suitable for server-to-server communication
- Set the `API_KEY` environment variable in your `.env` file
- Usage: Include `X-API-Key: your-api-key` in request headers

### 2. JWT Token Authentication
- Token-based authentication with access and refresh tokens
- Suitable for user sessions and web applications
- Supports login, logout, and token refresh flows

## JWT Authentication Flow

### Login
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -u "demo:demo123" \
  -H "Content-Type: application/json"
```

Response:
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

### Using Access Token
```bash
curl -X GET "http://localhost:8000/api/v1/auth/me" \
  -H "Authorization: Bearer eyJ..."
```

### Refreshing Token
```bash
curl -X POST "http://localhost:8000/api/v1/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "eyJ..."}'
```

## Demo Users

For testing purposes, the following demo users are available:
- Username: `demo`, Password: `demo123`
- Username: `admin`, Password: `admin123`

**Note:** In production, implement proper user management with a database.

## Authentication Dependencies

The application provides several authentication dependencies:

- `get_current_user`: Supports both API key and JWT authentication
- `get_current_user_optional`: Optional authentication (returns None if not authenticated)
- `require_api_key`: Requires API key authentication specifically
- `require_jwt`: Requires JWT authentication specifically

### Example Usage in Routes

```python
from fastapi import Depends
from app.auth.dependencies import get_current_user, User

@router.get("/protected")
async def protected_endpoint(current_user: User = Depends(get_current_user)):
    return {"message": f"Hello {current_user.username}!"}
```

## Security Features

### 1. Security Headers
The application automatically adds the following security headers to all responses:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `X-XSS-Protection: 1; mode=block`
- `Strict-Transport-Security: max-age=31536000; includeSubDomains`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Content-Security-Policy: default-src 'self'`

### 2. Rate Limiting
- In-memory rate limiting (100 requests per 60 seconds by default)
- Returns `429 Too Many Requests` when limit exceeded
- Includes rate limit headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`
- Configurable via environment variables
- Can be replaced with Redis for distributed systems

### 3. CORS Configuration
- Configurable CORS origins via `BACKEND_CORS_ORIGINS` environment variable
- Supports credentials and all methods/headers

## Configuration

### Environment Variables

```env
# JWT Configuration
SECRET_KEY=your-super-secret-key-change-this-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_MINUTES=10080
ALGORITHM=HS256

# API Key Authentication
API_KEY=your-api-key-change-this-in-production

# Rate Limiting
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW_SECONDS=60

# CORS
BACKEND_CORS_ORIGINS=http://localhost:3000,http://localhost:8080
```

## Testing

Run the authentication test script:
```bash
python3 test_auth.py
```

This will test:
- API key authentication
- JWT authentication flow
- Rate limiting
- Security headers

## Production Considerations

### Security Best Practices
1. **Change default credentials**: Update `SECRET_KEY` and `API_KEY` in production
2. **Use strong passwords**: Implement proper password policies
3. **HTTPS only**: Always use HTTPS in production
4. **Token blacklisting**: Implement token blacklisting for logout
5. **User management**: Replace demo users with proper database-backed user management

### Performance and Scalability
1. **Redis for rate limiting**: Replace in-memory store with Redis
2. **Token storage**: Consider Redis for token blacklisting
3. **Load balancing**: Rate limiting works per instance; use Redis for distributed rate limiting

### Monitoring
1. **Log authentication attempts**: Monitor failed login attempts
2. **Rate limit monitoring**: Track rate limiting events
3. **Security headers**: Verify security headers are present

## API Endpoints

### Authentication Endpoints
- `POST /api/v1/auth/login` - Login with username/password
- `POST /api/v1/auth/refresh` - Refresh access token
- `GET /api/v1/auth/me` - Get current user info (JWT required)
- `POST /api/v1/auth/logout` - Logout (JWT required)

### Protected Endpoints
All API endpoints support authentication via:
1. `X-API-Key` header with valid API key
2. `Authorization: Bearer <token>` header with valid JWT token

## Troubleshooting

### Common Issues
1. **401 Unauthorized**: Check API key or JWT token validity
2. **429 Too Many Requests**: Wait for rate limit window to reset
3. **Token expired**: Use refresh token to get new access token
4. **CORS errors**: Check `BACKEND_CORS_ORIGINS` configuration
