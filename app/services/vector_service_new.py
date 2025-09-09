import os
import pandas as pd
import ollama
from ollama import AsyncClient
from typing import List, Dict, Any, Optional
import uuid
import logging
from .qdrant_service_new import QdrantService

class VectorService:
    def __init__(self, qdrant_url: str, model_name: str = "nomic-embed-text"):
        self.qdrant_service = QdrantService(qdrant_url)
        self.model_name = model_name
        self.ollama_host = os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434")
        self.ollama_client = AsyncClient(host=self.ollama_host)
        logging.info(f"VectorService initialized with Ollama host: {self.ollama_host}")

    async def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using Ollama (minimal logging)"""
        embeddings: List[List[float]] = []
        for text in texts:
            response = await self.ollama_client.embeddings(model=self.model_name, prompt=text)
            emb = response.get('embedding')
            if emb is None:
                raise ValueError("Embedding not returned by Ollama")
            embeddings.append(emb)
        if not embeddings:
            raise ValueError("No embeddings were generated")
        return embeddings

    async def process_delimited_file(
        self,
        file_path: str,
        collection_name: str,
        text_column: str,
        id_column: Optional[str] = None,
        additional_columns: Optional[List[str]] = None,
        sep: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Process a delimited file and insert vectors into Qdrant"""
        # Read file with appropriate separator
        df = pd.read_csv(file_path, sep=sep or '\t')
        # Validate columns
        if text_column not in df.columns:
            raise ValueError(f"Text column '{text_column}' not found in file")
        # Get texts and embeddings
        texts = df[text_column].astype(str).tolist()
        embeddings = await self.get_embeddings(texts)
        # Prepare points
        points: List[Dict[str, Any]] = []
        for idx, (text, embedding) in enumerate(zip(texts, embeddings)):
            point_id = str(df[id_column].iloc[idx]) if id_column and id_column in df.columns else str(uuid.uuid4())
            payload = {"text": text}
            if additional_columns:
                for col in additional_columns:
                    if col in df.columns:
                        payload[col] = str(df[col].iloc[idx])
            points.append({"id": point_id, "vector": embedding, "payload": payload})
        # Insert vectors into Qdrant
        self.qdrant_service.insert_vectors(collection_name, points)
        return points
