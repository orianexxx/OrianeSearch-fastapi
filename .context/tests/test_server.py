#!/usr/bin/env python3
"""
Simple test server for API audit
"""
import uvicorn
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from datetime import datetime

# Simple FastAPI app for testing
app = FastAPI(
    title="OrianeSearch Test API",
    description="Simple test server for API audit",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8080", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Basic endpoints for testing
@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "ok",
        "service": "OrianeSearch Test API",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }

@app.get("/ready")
async def ready():
    """Readiness check endpoint."""
    return {
        "ready": True,
        "service": "OrianeSearch Test API"
    }

# Simple auth simulation
def verify_api_key(api_key: Optional[str] = None):
    if not api_key:
        raise HTTPException(status_code=401, detail="API key required")
    if api_key != "test-api-key":
        raise HTTPException(status_code=401, detail="Invalid API key")
    return api_key

@app.get("/api/v1/openapi.json")
async def get_openapi():
    """Get OpenAPI schema."""
    return app.openapi()

@app.get("/docs")
async def get_docs():
    """API documentation."""
    return {"message": "API documentation"}

@app.get("/redoc")
async def get_redoc():
    """ReDoc documentation."""
    return {"message": "ReDoc documentation"}

# Auth endpoints
@app.post("/api/v1/auth/login")
async def login():
    """Login endpoint."""
    return {
        "access_token": "test-token",
        "token_type": "bearer"
    }

@app.get("/api/v1/auth/me")
async def get_current_user(api_key: str = Depends(verify_api_key)):
    """Get current user."""
    return {"user": "test-user"}

# Protected endpoints that require auth
@app.get("/api/v1/health/detailed")
async def detailed_health(api_key: str = Depends(verify_api_key)):
    """Detailed health check."""
    return {
        "status": "healthy",
        "service": "OrianeSearch Test API",
        "version": "1.0.0",
        "environment": "test",
        "components": {
            "database": {"status": "connected"},
            "redis": {"status": "connected"},
        },
        "uptime_seconds": 3600
    }

@app.get("/api/v1/metrics")
async def get_metrics(api_key: str = Depends(verify_api_key)):
    """Get metrics."""
    return {
        "requests_total": 1000,
        "avg_response_time_ms": 50.5,
        "error_rate": 0.01
    }

# Content endpoints
@app.post("/api/v1/image/{user_id}")
async def upload_image(user_id: str, api_key: str = Depends(verify_api_key)):
    """Upload image."""
    return {
        "message": "Image uploaded successfully",
        "user_id": user_id,
        "image_id": "test-image-123"
    }

@app.post("/api/v1/video/{user_id}")
async def upload_video(user_id: str, api_key: str = Depends(verify_api_key)):
    """Upload video."""
    return {
        "message": "Video uploaded successfully",
        "user_id": user_id,
        "video_id": "test-video-123"
    }

@app.post("/api/v1/images/batch/{user_id}")
async def upload_images_batch(user_id: str, api_key: str = Depends(verify_api_key)):
    """Upload images batch."""
    return {
        "message": "Batch upload successful",
        "user_id": user_id,
        "batch_id": "test-batch-123"
    }

# Search endpoints
@app.post("/api/v1/search/text")
async def search_by_text(api_key: str = Depends(verify_api_key)):
    """Search by text."""
    return [
        {
            "id": "result-1",
            "score": 0.95,
            "content": "Sample search result"
        }
    ]

@app.post("/api/v1/search/image")
async def search_by_image(api_key: str = Depends(verify_api_key)):
    """Search by image."""
    return [
        {
            "id": "result-1",
            "score": 0.88,
            "content": "Sample image search result"
        }
    ]

# Embeddings endpoints
@app.post("/api/v1/embeddings/")
async def get_embeddings(api_key: str = Depends(verify_api_key)):
    """Get embeddings."""
    return {
        "embeddings": [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
    }

# Error endpoints for testing
@app.get("/api/v1/nonexistent")
async def nonexistent():
    """Non-existent endpoint."""
    raise HTTPException(status_code=404, detail="Not found")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
