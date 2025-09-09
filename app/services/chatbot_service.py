import os
from langchain_groq import ChatGroq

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

    async def get_response(self, user_input: str) -> str:
        try:
            response = self.llm.invoke(user_input)
            return response.content
        except Exception as e:
            return f"⚠️ Error in chatbot_service: {str(e)}"

chatbot_service = ChatbotService()