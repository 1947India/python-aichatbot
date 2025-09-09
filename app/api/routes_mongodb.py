from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from app.services.mongodb_service import mongodb_service
from app.core.database import get_database, is_connected
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/health")
async def mongodb_health_check():
    """Check MongoDB connection health"""
    try:
        if not is_connected():
            return {"status": "down", "message": "MongoDB not connected"}
        db = get_database()
        # Ping the database
        await db.command("ping")
        return {"status": "healthy", "message": "MongoDB connection is working"}
    except Exception as e:
        logger.error(f"MongoDB health check failed: {e}")
        raise HTTPException(status_code=500, detail=f"MongoDB connection failed: {str(e)}")

