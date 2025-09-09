from typing import Dict, Any, List, Optional
from openai import OpenAI
from app.core.config import settings
from app.core.logging import logger
import httpx
import json

class LLMService:
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.LLM_MODEL

    async def get_completion(self, prompt: str, temperature: float = 0.7, max_tokens: int = 500) -> Optional[str]:
        """
        Gets a completion from the LLM based on the given prompt.
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error getting LLM completion: {e}")
            return None

    async def extract_attributes_from_text(self, text: str, item_description: str, existing_attributes: Dict[str, Any]) -> Dict[str, Any]:
        """
        Uses LLM to extract attributes from a given text, considering existing attributes.
        """
        prompt = f"""
        You are an expert in product attribute extraction.
        Given the following item description: "{item_description}"
        And the following text content:
        ---
        {text}
        ---
        Existing attributes: {json.dumps(existing_attributes)}

        Your task is to extract additional product attributes from the text content that are not already present in the existing attributes.
        Focus on key product specifications, features, and relevant details.
        Return the extracted attributes as a JSON object. If no new attributes are found, return an empty JSON object.
        Example: {{"color": "blue", "material": "plastic"}}
        """
        response = await self.get_completion(prompt, temperature=0.3, max_tokens=1000)
        if response:
            try:
                extracted = json.loads(response)
                return {k: v for k, v in extracted.items() if k not in existing_attributes}
            except json.JSONDecodeError:
                logger.warning(f"LLM returned non-JSON response for attribute extraction: {response}")
                return {}
        return {}

    async def fallback_llm_with_internet(self, item_description: str, item_id: str, existing_attributes: Dict[str, Any]) -> Dict[str, Any]:
        """
        Uses LLM with simulated internet access (SERP API or model knowledge) as a fallback.
        This is a placeholder for actual SERP API integration.
        """
        logger.info(f"Falling back to LLM with internet for item {item_id}")
        prompt = f"""
        You are an advanced AI with access to vast knowledge.
        Given the item ID: "{item_id}" and description: "{item_description}",
        and the currently known attributes: {json.dumps(existing_attributes)}

        Please find additional product attributes for this item.
        Imagine you have performed an internet search for "{item_description} {item_id} product specifications".
        Synthesize the information and provide any new, relevant attributes in JSON format.
        If no new attributes are found, return an empty JSON object.
        Example: {{"brand": "XYZ", "weight_kg": 1.5, "dimensions_cm": "10x20x5"}}
        """
        response = await self.get_completion(prompt, temperature=0.5, max_tokens=1000)
        if response:
            try:
                extracted = json.loads(response)
                return {k: v for k, v in extracted.items() if k not in existing_attributes}
            except json.JSONDecodeError:
                logger.warning(f"LLM returned non-JSON response for fallback internet search: {response}")
                return {}
        return {}

llm_service = LLMService()
