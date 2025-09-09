# app/services/qdrant_service.py
from qdrant_client import QdrantClient

class QdrantService:
    def __init__(self, url: str):
        self.client = QdrantClient(url=url)

    def insert_vectors(self, collection_name: str, points: list):
        """
        points: [
            {"id": "1", "vector": [...], "payload": {"description": "..."}},
            ...
        ]
        """
        self.client.upsert(collection_name=collection_name, points=points)
