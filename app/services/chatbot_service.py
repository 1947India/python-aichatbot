import os
from langchain_groq import ChatGroq
from app.services.vector_service_new import VectorService
from app.core.config import settings
from typing import List, Dict, Any
import logging

class ChatbotService:
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        model_name = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")  # default agar set na ho

        if not api_key:
            raise ValueError("❌ GROQ_API_KEY not set in environment variables")

        self.llm = ChatGroq(
            api_key=api_key,
            model=model_name
        )
        self.vector_service = VectorService(settings.QDRANT_URL)

    async def get_similar_products(self, query: str, limit: int = 5, collection_name: str = "products") -> List[Dict[str, Any]]:
        """Get similar products using vector similarity search"""
        try:
            # Generate embedding for the query
            embeddings = await self.vector_service.get_embeddings([query])
            if not embeddings or len(embeddings) == 0:
                return []
            
            query_embedding = embeddings[0]
            
            # Search Qdrant
            search_results = self.vector_service.qdrant_service.search_points(
                collection_name=collection_name,
                query_vector=query_embedding,
                limit=limit
            )
            
            return search_results
        except Exception as e:
            logging.error(f"Error in vector similarity search: {str(e)}")
            return []

    async def get_response(self, user_input: str, limit: int = 5) -> Dict[str, Any]:
        """Get chatbot response with relevant product recommendations"""
        try:
            # First, get similar products
            similar_products = await self.get_similar_products(user_input, limit=limit)
            
            # Create context from similar products
            product_context = "\n".join([
                f"Product {i+1}: {product.get('payload', {}).get('text', 'No description')}"
                for i, product in enumerate(similar_products)
            ])
            
            # Create prompt with context
            prompt = f"""Based on the following product catalog and user query, provide a helpful response.
            
Product Catalog:
{product_context}

User Query: {user_input}

Please provide:
1. A direct answer to the user's query
2. Relevant product recommendations from the catalog
3. Any additional helpful information

Response:"""
            
            # Get LLM response
            response = self.llm.invoke(prompt)
            
            return {
                "response": response.content,
                "similar_products": similar_products
            }
        except Exception as e:
            logging.error(f"Error in chatbot response: {str(e)}")
            return {
                "response": f"⚠️ Error processing your request: {str(e)}",
                "similar_products": []
            }

chatbot_service = ChatbotService()