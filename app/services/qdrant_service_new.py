from qdrant_client import QdrantClient, models
from qdrant_client.http.models import UpdateResult
from typing import List, Dict, Any
import logging

class QdrantService:
    def __init__(self, url: str):
        logging.info(f"Initializing QdrantService with URL: {url}")
        self.client = QdrantClient(url=url)
        self.url = url

    def ensure_collection_exists(self, collection_name: str, vector_size: int = 768) -> bool:
        """Ensure a collection exists with the correct parameters"""
        try:
            # Check if collection exists
            collections = self.client.get_collections().collections
            exists = any(col.name == collection_name for col in collections)

            if exists:
                # Already exists; do not delete. Just ensure it's available.
                logging.info(f"Collection {collection_name} already exists; skipping create")
                return True

            # Create new collection
            logging.info(f"Creating collection {collection_name} with vector size {vector_size}")
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE
                )
            )
            return True
        except Exception as e:
            logging.error(f"Error in ensure_collection_exists: {str(e)}")
            raise

    def insert_vectors(self, collection_name: str, points: List[Dict]) -> UpdateResult:
        """Insert vectors into the collection"""
        try:
            if not points:
                raise ValueError("No points provided for insertion")

            # Get vector size from first point
            first_vector = points[0].get("vector")
            if not first_vector:
                raise ValueError("First point has no vector")

            vector_size = len(first_vector)
            logging.info(f"Inserting {len(points)} points with vector size {vector_size}")

            # Ensure collection exists
            self.ensure_collection_exists(collection_name, vector_size)

            # Normalize IDs: int for numeric, keep UUID strings, else generate UUID and store original
            normalized_points: List[models.PointStruct] = []
            for p in points:
                raw_id = p.get("id")
                payload = dict(p.get("payload", {}))
                point_id: Any = None
                # Try integer
                try:
                    int_val = int(str(raw_id))
                    if int_val >= 0:
                        point_id = int_val
                except Exception:
                    point_id = None
                # Try UUID
                if point_id is None:
                    try:
                        import uuid as _uuid
                        u = _uuid.UUID(str(raw_id))
                        point_id = str(u)
                    except Exception:
                        point_id = None
                # Fallback UUID v4
                if point_id is None:
                    import uuid as _uuid
                    payload.setdefault("source_id", str(raw_id))
                    point_id = str(_uuid.uuid4())

                normalized_points.append(
                    models.PointStruct(
                        id=point_id,
                        vector=p.get("vector"),
                        payload=payload,
                    )
                )

            # Insert points with wait=True to ensure completion
            result = self.client.upsert(
                collection_name=collection_name,
                points=normalized_points,
                wait=True
            )
            
            # Verify insertion
            collection_info = self.get_collection_info(collection_name)
            if collection_info:
                vectors_count = collection_info.get("vectors_count", 0) if isinstance(collection_info, dict) else 0
                logging.info(f"Collection now has {vectors_count} vectors; upsert result: {result}")
            
            return result
        except Exception as e:
            logging.error(f"Error in insert_vectors: {str(e)}")
            raise

    def get_collection_info(self, collection_name: str) -> Dict:
        """Get collection information"""
        try:
            info = self.client.get_collection(collection_name)
            return {
                "name": collection_name,
                "vectors_count": info.vectors_count,
                "dimension": info.config.params.vectors.size if info.config else None
            }
        except Exception as e:
            logging.error(f"Error getting collection info: {str(e)}")
            return None

    def get_collection_items(self, collection_name: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get items from the collection"""
        try:
            # Scroll through collection
            results = self.client.scroll(
                collection_name=collection_name,
                limit=limit,
                with_payload=True,
                with_vectors=False
            )
            
            # Extract points from response
            points = results[0]
            return [
                {
                    "id": str(point.id),
                    "payload": point.payload
                }
                for point in points
            ]
        except Exception as e:
            logging.error(f"Error getting collection items: {str(e)}")
            return []

    def list_collections(self) -> List[str]:
        """List all collections"""
        try:
            collections = self.client.get_collections()
            return [col.name for col in collections.collections]
        except Exception as e:
            logging.error(f"Error listing collections: {str(e)}")
            return []

    def search_points(self, collection_name: str, query_vector: List[float], limit: int = 10) -> List[Dict[str, Any]]:
        """Search for similar vectors in the collection"""
        try:
            search_results = self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=limit,
                with_payload=True,
                with_vectors=False
            )
            
            return [
                {
                    "id": str(point.id),
                    "score": point.score,
                    "payload": point.payload
                }
                for point in search_results
            ]
        except Exception as e:
            logging.error(f"Error searching points: {str(e)}")
            return []
