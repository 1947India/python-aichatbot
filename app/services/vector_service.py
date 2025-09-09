import pandas as pd
import ollama
from typing import List, Dict, Any
from .qdrant_service import QdrantService

class VectorService:
    def __init__(self, qdrant_url: str, model_name: str = "llama2"):
        self.qdrant_service = QdrantService(qdrant_url)
        self.model_name = model_name

    async def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using Ollama"""
        embeddings = []
        for text in texts:
            response = await ollama.embeddings(model=self.model_name, prompt=text)
            embeddings.append(response['embedding'])
        return embeddings

    async def process_tsv_file(self, file_path: str, collection_name: str, text_column: str, 
                             id_column: str = None, additional_columns: List[str] = None):
        """
        Process a TSV file and insert vectors into Qdrant
        
        Args:
            file_path: Path to TSV file
            collection_name: Name of the Qdrant collection
            text_column: Column name containing text to generate embeddings for
            id_column: Column to use as ID (optional)
            additional_columns: Additional columns to include in payload (optional)
        """
        # Read TSV file
        df = pd.read_csv(file_path, sep='\t')
        
        # Get texts for embedding
        texts = df[text_column].tolist()
        
        # Generate embeddings
        embeddings = await self.get_embeddings(texts)
        
        # Prepare points for Qdrant
        points = []
        for idx, (text, embedding) in enumerate(zip(texts, embeddings)):
            point = {
                "id": str(df[id_column][idx]) if id_column else str(idx),
                "vector": embedding,
                "payload": {
                    "text": text
                }
            }
            
            # Add additional payload fields if specified
            if additional_columns:
                for col in additional_columns:
                    if col in df.columns:
                        point["payload"][col] = str(df[col][idx])
            
            points.append(point)
        
        # Insert into Qdrant
        self.qdrant_service.insert_vectors(collection_name, points)
