from typing import List, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.models.item import Website

class EzbaseService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.websites_collection = self.db.websites

    async def create_website(self, website: Website) -> Website:
        """
        Create a new website entry in the database
        """
        result = await self.websites_collection.insert_one(website.dict())
        website.id = str(result.inserted_id)
        return website

    async def get_website(self, website_id: str) -> Optional[Website]:
        """
        Retrieve a website by its ID
        """
        website_data = await self.websites_collection.find_one({"_id": website_id})
        if website_data:
            website_data["id"] = str(website_data.pop("_id"))
            return Website(**website_data)
        return None

    async def list_websites(self) -> List[Website]:
        """
        List all websites in the database
        """
        websites = []
        cursor = self.websites_collection.find({})
        async for website in cursor:
            website["id"] = str(website.pop("_id"))
            websites.append(Website(**website))
        return websites

    async def update_website(self, website_id: str, website: Website) -> Optional[Website]:
        """
        Update a website by its ID
        """
        website_data = website.dict(exclude={"id"})
        result = await self.websites_collection.update_one(
            {"_id": website_id},
            {"$set": website_data}
        )
        if result.modified_count:
            return await self.get_website(website_id)
        return None

    async def delete_website(self, website_id: str) -> bool:
        """
        Delete a website by its ID
        """
        result = await self.websites_collection.delete_one({"_id": website_id})
        return result.deleted_count > 0