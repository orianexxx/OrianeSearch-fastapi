# API Reference

This document provides comprehensive information about the OrianeSearch API endpoints, request/response formats, and authentication.

## Base URL

```
https://api.orianesearch.example.com/api/v1
```

For local development:
```
http://localhost:8000/api/v1
```

## Authentication

### API Key Authentication

Include your API key in the request headers:

```bash
curl -H "X-API-Key: your-api-key-here" \
     https://api.orianesearch.example.com/api/v1/health
```

### JWT Authentication

1. Obtain an access token:

```bash
curl -X POST "https://api.orianesearch.example.com/api/v1/auth/token" \
     -H "Content-Type: application/json" \
     -d '{
       "username": "your_username",
       "password": "your_password"
     }'
```

2. Use the token in subsequent requests:

```bash
curl -H "Authorization: Bearer your-jwt-token-here" \
     https://api.orianesearch.example.com/api/v1/health
```

## Endpoints

### Health Check Endpoints

#### GET /health

Basic health check endpoint.

**Request:**
```bash
curl https://api.orianesearch.example.com/health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "OrianeSearch API",
  "version": "1.0.0",
  "environment": "production",
  "timestamp": "2024-01-15T10:30:00Z",
  "uptime_seconds": 86400,
  "sdk": {
    "status": "initialized"
  },
  "celery": {
    "status": "connected",
    "broker_connected": true,
    "workers_online": 3
  }
}
```

#### GET /ready

Kubernetes readiness probe endpoint.

**Request:**
```bash
curl https://api.orianesearch.example.com/ready
```

**Response:**
```json
{
  "ready": true,
  "service": "OrianeSearch API"
}
```

#### GET /api/v1/health/detailed

Detailed health information including component status.

**Request:**
```bash
curl -H "X-API-Key: your-api-key-here" \
     https://api.orianesearch.example.com/api/v1/health/detailed
```

**Response:**
```json
{
  "status": "healthy",
  "service": "OrianeSearch API",
  "version": "1.0.0",
  "environment": "production",
  "components": {
    "database": {"status": "connected"},
    "redis": {"status": "connected"},
    "qdrant": {"status": "connected"},
    "s3": {"status": "connected"}
  },
  "uptime_seconds": 86400
}
```

### Content Upload Endpoints

#### POST /api/v1/v1/image/{user_id}

Upload and process a single image file.

**Parameters:**
- `user_id` (path): UUID of the user uploading the image

**Request:**
```bash
curl -X POST \
     -H "X-API-Key: your-api-key-here" \
     -F "file=@/path/to/image.jpg" \
     "https://api.orianesearch.example.com/api/v1/v1/image/550e8400-e29b-41d4-a716-446655440000"
```

**Response:**
```json
{
  "message": "Image uploaded and processed successfully.",
  "image_id": "123e4567-e89b-12d3-a456-426614174000",
  "image_url": "https://bucket.s3.us-east-1.amazonaws.com/users/550e8400-e29b-41d4-a716-446655440000/img/123e4567-e89b-12d3-a456-426614174000.png",
  "status": "stored"
}
```

#### POST /api/v1/v1/images/batch/{user_id}

Upload and process multiple images in batch (max 50 images).

**Parameters:**
- `user_id` (path): UUID of the user uploading the images

**Request:**
```bash
curl -X POST \
     -H "X-API-Key: your-api-key-here" \
     -F "files=@/path/to/image1.jpg" \
     -F "files=@/path/to/image2.jpg" \
     "https://api.orianesearch.example.com/api/v1/v1/images/batch/550e8400-e29b-41d4-a716-446655440000"
```

**Response:**
```json
{
  "message": "Batch upload completed. 2 successful, 0 failed.",
  "successful_uploads": [
    {
      "image_id": "123e4567-e89b-12d3-a456-426614174000",
      "image_url": "https://bucket.s3.us-east-1.amazonaws.com/users/550e8400-e29b-41d4-a716-446655440000/img/123e4567-e89b-12d3-a456-426614174000.png",
      "filename": "image1.jpg"
    }
  ],
  "failed_uploads": [],
  "total_processed": 2
}
```

#### POST /api/v1/v1/video/{user_id}

Upload and process a video file.

**Parameters:**
- `user_id` (path): UUID of the user uploading the video

**Request:**
```bash
curl -X POST \
     -H "X-API-Key: your-api-key-here" \
     -F "file=@/path/to/video.mp4" \
     "https://api.orianesearch.example.com/api/v1/v1/video/550e8400-e29b-41d4-a716-446655440000"
```

**Response:**
```json
{
  "message": "Video uploaded and processed successfully. Extracted 150 frames, uploaded 150 to S3, stored 150 embeddings in Qdrant.",
  "video_id": "123e4567-e89b-12d3-a456-426614174000",
  "video_url": "https://bucket.s3.us-east-1.amazonaws.com/users/550e8400-e29b-41d4-a716-446655440000/vid/123e4567-e89b-12d3-a456-426614174000.mp4",
  "status": "processed",
  "processing_details": {
    "frames_extracted": 150,
    "frames_uploaded": 150,
    "embeddings_stored": 150
  }
}
```

### Search Endpoints

#### POST /api/v1/v1/search/image

Search using an uploaded image file.

**Parameters:**
- `limit` (query, optional): Maximum number of results (default: 5)

**Request:**
```bash
curl -X POST \
     -H "X-API-Key: your-api-key-here" \
     -F "file=@/path/to/query_image.jpg" \
     "https://api.orianesearch.example.com/api/v1/v1/search/image?limit=10"
```

**Response:**
```json
[
  {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "score": 0.95,
    "metadata": {
      "user_id": "550e8400-e29b-41d4-a716-446655440000",
      "created_at": "2024-01-15T10:00:00Z",
      "filename": "sunset.jpg",
      "s3_url": "https://bucket.s3.us-east-1.amazonaws.com/..."
    },
    "content_type": "image"
  }
]
```

#### POST /api/v1/v1/search/text

Search using a text query.

**Request:**
```bash
curl -X POST \
     -H "X-API-Key: your-api-key-here" \
     -H "Content-Type: application/json" \
     -d '{
       "query": "sunset over mountains",
       "limit": 10
     }' \
     "https://api.orianesearch.example.com/api/v1/v1/search/text"
```

**Response:**
```json
[
  {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "score": 0.89,
    "metadata": {
      "video_id": "550e8400-e29b-41d4-a716-446655440000",
      "frame_number": 75,
      "frame_second": 2.5,
      "s3_url": "https://bucket.s3.us-east-1.amazonaws.com/..."
    },
    "content_type": "text"
  }
]
```

### User Content Search Endpoints

#### POST /api/v1/v1/user-content/search-by-image

Search watched_frames collection using a user's uploaded image.

**Request:**
```bash
curl -X POST \
     -H "X-API-Key: your-api-key-here" \
     -H "Content-Type: application/json" \
     -d '{
       "user_id": "550e8400-e29b-41d4-a716-446655440000",
       "image_id": "123e4567-e89b-12d3-a456-426614174000",
       "limit": 5
     }' \
     "https://api.orianesearch.example.com/api/v1/v1/user-content/search-by-image"
```

**Response:**
```json
[
  {
    "id": "frame-123e4567-e89b-12d3-a456-426614174000",
    "score": 0.92,
    "payload": {
      "video_id": "video-123e4567-e89b-12d3-a456-426614174000",
      "frame_number": 42,
      "frame_second": 1.4,
      "s3_url": "https://bucket.s3.us-east-1.amazonaws.com/..."
    }
  }
]
```

#### POST /api/v1/v1/user-content/search-by-video

Search watched_frames collection using a user's uploaded video frames.

**Request:**
```bash
curl -X POST \
     -H "X-API-Key: your-api-key-here" \
     -H "Content-Type: application/json" \
     -d '{
       "user_id": "550e8400-e29b-41d4-a716-446655440000",
       "video_id": "123e4567-e89b-12d3-a456-426614174000",
       "limit": 5
     }' \
     "https://api.orianesearch.example.com/api/v1/v1/user-content/search-by-video"
```

**Response:**
```json
[
  {
    "frame_id": "frame-123e4567-e89b-12d3-a456-426614174000",
    "frame_number": 42,
    "frame_second": 1.4,
    "score": 0.94,
    "payload": {
      "video_id": "target-video-123e4567-e89b-12d3-a456-426614174000",
      "s3_url": "https://bucket.s3.us-east-1.amazonaws.com/..."
    },
    "source_video_id": "target-video-123e4567-e89b-12d3-a456-426614174000"
  }
]
```

### Embeddings Endpoints

#### POST /api/v1/v1/embeddings/

Retrieve vector embeddings from a specified collection.

**Request:**
```bash
curl -X POST \
     -H "X-API-Key: your-api-key-here" \
     -H "Content-Type: application/json" \
     -d '{
       "collection_name": "user_images",
       "embedding_id": "123e4567-e89b-12d3-a456-426614174000"
     }' \
     "https://api.orianesearch.example.com/api/v1/v1/embeddings/"
```

**Response:**
```json
{
  "embedding_id": "123e4567-e89b-12d3-a456-426614174000",
  "collection_name": "user_images",
  "vector": [0.123, -0.456, 0.789, ...],
  "payload": {
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "filename": "image.jpg",
    "created_at": "2024-01-15T10:00:00Z"
  }
}
```

### Metrics and Monitoring

#### GET /metrics

Prometheus metrics endpoint.

**Request:**
```bash
curl https://api.orianesearch.example.com/metrics
```

**Response:**
```
# HELP fastapi_requests_total Total number of requests
# TYPE fastapi_requests_total counter
fastapi_requests_total{method="GET",endpoint="/health",status_code="200"} 1000

# HELP fastapi_request_duration_seconds Request duration in seconds
# TYPE fastapi_request_duration_seconds histogram
fastapi_request_duration_seconds_bucket{method="GET",endpoint="/health",le="0.005"} 500
...
```

#### GET /api/v1/metrics

Application metrics in JSON format.

**Request:**
```bash
curl -H "X-API-Key: your-api-key-here" \
     https://api.orianesearch.example.com/api/v1/metrics
```

**Response:**
```json
{
  "requests_total": 10000,
  "requests_per_endpoint": {
    "/health": 4000,
    "/metrics": 2000,
    "/api/v1/v1/search/image": 4000
  },
  "avg_response_time_ms": 5.5,
  "error_rate": 0.01,
  "uptime_seconds": 86400
}
```

## Request/Response Formats

### Content Types

- **JSON**: `application/json` for most endpoints
- **Multipart Form Data**: `multipart/form-data` for file uploads
- **Images**: Supported formats: JPEG, PNG, GIF, WebP
- **Videos**: Supported formats: MP4, AVI, MOV, MKV, WebM

### Common Request Headers

| Header | Description | Example |
|--------|-------------|----------|
| `X-API-Key` | API key for authentication | `X-API-Key: abc123...` |
| `Authorization` | JWT Bearer token | `Authorization: Bearer eyJ0eXAi...` |
| `Content-Type` | Request content type | `Content-Type: application/json` |
| `X-Correlation-ID` | Request correlation ID | `X-Correlation-ID: 123e4567-e89b...` |

### Common Response Headers

| Header | Description |
|--------|-------------|
| `X-Correlation-ID` | Request correlation ID for tracing |
| `X-RateLimit-Limit` | Rate limit maximum requests |
| `X-RateLimit-Remaining` | Rate limit remaining requests |
| `X-RateLimit-Reset` | Rate limit reset timestamp |

### Standard Response Format

**Success Response:**
```json
{
  "success": true,
  "data": { ... },
  "message": "Operation completed successfully"
}
```

**Error Response:**
```json
{
  "success": false,
  "error_code": "VALIDATION_ERROR",
  "message": "Request validation failed",
  "details": {
    "field": "user_id",
    "error": "Invalid UUID format"
  }
}
```

## Error Codes

| Status Code | Error Code | Description |
|-------------|------------|-------------|
| 400 | `VALIDATION_ERROR` | Request validation failed |
| 400 | `INVALID_FILE_FORMAT` | Unsupported file format |
| 401 | `UNAUTHORIZED` | Authentication required |
| 403 | `FORBIDDEN` | Insufficient permissions |
| 404 | `NOT_FOUND` | Resource not found |
| 413 | `PAYLOAD_TOO_LARGE` | File size exceeds limit |
| 422 | `UNPROCESSABLE_ENTITY` | Semantic validation error |
| 429 | `RATE_LIMIT_EXCEEDED` | Too many requests |
| 500 | `INTERNAL_SERVER_ERROR` | Unexpected server error |
| 502 | `BAD_GATEWAY` | Upstream service error |
| 503 | `SERVICE_UNAVAILABLE` | Service temporarily unavailable |

## Rate Limiting

API requests are rate-limited based on API key or IP address:

- **Default Limit**: 100 requests per minute
- **Burst Allowance**: Up to 120 requests in a 1-minute window
- **Upload Endpoints**: Stricter limits (10 requests per minute)

### Rate Limit Headers

```bash
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1642248000
```

### Rate Limit Exceeded Response

```json
{
  "success": false,
  "error_code": "RATE_LIMIT_EXCEEDED",
  "message": "Rate limit exceeded. Try again in 60 seconds.",
  "retry_after": 60
}
```

## OpenAPI Specification

The complete OpenAPI 3.0 specification is available at:

```bash
# Generate and save OpenAPI spec
python3 -m scripts.export_openapi

# View OpenAPI spec
curl https://api.orianesearch.example.com/api/v1/openapi.json
```

The specification includes:
- Complete endpoint definitions
- Request/response schemas
- Authentication schemes
- Example requests and responses
- Parameter validation rules

## SDK Examples

Python SDK example:

```python
import requests

# Initialize client
api_key = "your-api-key-here"
base_url = "https://api.orianesearch.example.com/api/v1"
headers = {"X-API-Key": api_key}

# Upload an image
with open("image.jpg", "rb") as f:
    response = requests.post(
        f"{base_url}/v1/image/550e8400-e29b-41d4-a716-446655440000",
        files={"file": f},
        headers=headers
    )
    print(response.json())

# Search by text
response = requests.post(
    f"{base_url}/v1/search/text",
    json={"query": "sunset over mountains", "limit": 5},
    headers=headers
)
print(response.json())
```
