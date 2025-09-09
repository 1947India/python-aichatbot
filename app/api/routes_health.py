from fastapi import APIRouter, HTTPException
from app.core.logging import logger

router = APIRouter()

@router.get("/health", summary="Health check endpoint")
async def health_check():
    """
    Performs a health check to ensure the API is running.
    """
    try:
        # Add any specific health checks here, e.g., database connection, external service availability
        logger.info("Health check successful")
        return {"status": "ok", "message": "PDE Tool API is running"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail=f"Health check failed: {e}")
