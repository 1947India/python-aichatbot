from typing import List, Optional, Dict, Any
from datetime import datetime
from bson import ObjectId

from app.core.database import get_collection
import logging

logger = logging.getLogger(__name__)

COLLECTION_UPLOAD_FILES = "upload-files"
COLLECTION_WEBSITES = "websites"

class MongoDBService:
    def __init__(self):
        # Collections are resolved lazily to avoid accessing DB before startup
        pass

    def _collection(self):
        return get_collection(COLLECTION_UPLOAD_FILES)

    async def create_upload_file(self, metadata: Dict[str, Any]) -> str:
        """Insert a new upload file metadata document and return its id as string."""
        # Ensure timestamps
        now = datetime.utcnow()
        if "created_at" not in metadata:
            metadata["created_at"] = now
        metadata["updated_at"] = now
        result = await self._collection().insert_one(metadata)
        return str(result.inserted_id)

    async def get_upload_file_by_filename(self, filename: str) -> Optional[Dict[str, Any]]:
        doc = await self._collection().find_one({"filename": filename})
        if doc:
            doc["_id"] = str(doc["_id"])
        return doc

    async def list_upload_files(self, limit: int = 100, skip: int = 0) -> List[Dict[str, Any]]:
        cursor = self._collection().find({}, sort=[("created_at", -1)]).skip(skip).limit(limit)
        docs: List[Dict[str, Any]] = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            docs.append(doc)
        return docs

    async def delete_upload_file_by_filename(self, filename: str) -> int:
        result = await self._collection().delete_one({"filename": filename})
        return result.deleted_count

    async def delete_all_upload_files(self) -> int:
        result = await self._collection().delete_many({})
        return result.deleted_count

    def _websites_collection(self):
        return get_collection(COLLECTION_WEBSITES)

    async def create_website(self, website_data: Dict[str, Any]) -> str:
        """Create a new website document."""
        try:
            result = await self._websites_collection().insert_one(website_data)
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Error creating website: {e}")
            raise

    async def get_website(self, website_id: str) -> Optional[Dict[str, Any]]:
        """Get a website by ID."""
        try:
            doc = await self._websites_collection().find_one({"_id": ObjectId(website_id)})
            if doc:
                doc["id"] = str(doc.pop("_id"))
            return doc
        except Exception as e:
            logger.error(f"Error getting website: {e}")
            raise

    async def list_websites(self, filter_dict: Dict = None, limit: int = 100, skip: int = 0) -> List[Dict[str, Any]]:
        """List websites with optional filtering."""
        try:
            cursor = self._websites_collection().find(filter_dict or {})
            cursor = cursor.sort([("created_at", -1)]).skip(skip).limit(limit)
            websites = []
            async for doc in cursor:
                doc["id"] = str(doc.pop("_id"))
                websites.append(doc)
            return websites
        except Exception as e:
            logger.error(f"Error listing websites: {e}")
            raise

    async def update_website(self, website_id: str, update_data: Dict[str, Any]) -> bool:
        """Update a website by ID."""
        try:
            result = await self._websites_collection().update_one(
                {"_id": ObjectId(website_id)},
                {"$set": update_data}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error updating website: {e}")
            raise

    async def delete_website(self, website_id: str) -> bool:
        """Delete a website by ID."""
        try:
            result = await self._websites_collection().delete_one({"_id": ObjectId(website_id)})
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting website: {e}")
            raise
# Global service instance
mongodb_service = MongoDBService()
