# app/services/embedding_service.py
from ollama import Ollama

class EmbeddingService:
    def __init__(self):
        self.client = Ollama(model="llama2-7b")  # ya koi aur embedding model

    def get_embedding(self, text: str):
        # Text ko vector me convert karna
        embedding = self.client.embed(text)
        return embedding
