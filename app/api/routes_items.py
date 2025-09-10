from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import List, Dict, Any, Optional
from app.core.logging import logger
from app.models.item import Item, ItemProcessingResult
# from app.services.ezbase_service import ezbase_service
from app.services.sitemap_service import sitemap_service
from app.services.scraping_service import scraping_service
from app.services.llm_service import llm_service
# from app.services.vector_service import vector_service
from app.utils.concurrency import run_tasks_concurrently
from app.utils.text_utils import chunk_text, clean_text
from pydantic import BaseModel  

from fastapi import APIRouter
from app.services.chatbot_service import chatbot_service

router = APIRouter()

async def process_single_item(item: Item) -> ItemProcessingResult:
    """
    Processes a single item to extract attributes from various sources.
    """
    
    return ""

@router.post("/process-items", response_model=List[ItemProcessingResult], summary="Process a list of items for attribute extraction")
async def process_items(items: List[Item], background_tasks: BackgroundTasks):
    """
    Receives a list of items and initiates asynchronous processing for attribute extraction.
    """
    if not items:
        raise HTTPException(status_code=400, detail="No items provided for processing.")

    logger.info(f"Received {len(items)} items for processing.")

    # Run item processing concurrently
    # For simplicity, we'll run them directly here. For very large batches,
    # consider using a dedicated task queue (e.g., Celery, Redis Queue)
    # and returning a job ID immediately.
    
    # Using run_tasks_concurrently from app.utils.concurrency
    processing_tasks = [lambda i=item: process_single_item(i) for item in items]
    results = await run_tasks_concurrently(processing_tasks)

    # Filter out None results from failed tasks if run_tasks_concurrently returns None
    # In a real app, you might want to handle these failures more explicitly
    final_results = [result for result in results if result is not None]

    logger.info(f"Completed processing for {len(final_results)} items.")
    return final_results
class ChatRequest(BaseModel):
    user_input: str
    limit: Optional[int] = 5

@router.post("/chat")
async def chat_with_ai(request: ChatRequest):
    """
    Chat endpoint that combines vector similarity search with AI responses.
    Returns both the AI response and similar products found in the database.
    """
    response = await chatbot_service.get_response(request.user_input, limit=request.limit)
    return response