from fastapi import APIRouter

content_router = APIRouter()

@content_router.get("/health")
async def health_check():
    """Simple health check endpoint."""
    return {"status": "ok", "message": "Content router is working"}
