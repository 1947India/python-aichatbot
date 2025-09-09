from fastapi import APIRouter, UploadFile, File
from typing import List, Optional
from app.services.vector_service import VectorService
from app.core.config import settings
import os

router = APIRouter()
vector_service = VectorService(settings.QDRANT_URL)

@router.post("/process-tsv")
async def process_tsv_file(
    file: UploadFile = File(...),
    collection_name: str = "default_collection",
    text_column: str = "text",
    id_column: Optional[str] = None,
    additional_columns: Optional[List[str]] = None
):
    # Save uploaded file temporarily
    temp_file_path = f"uploads/{file.filename}"
    os.makedirs("uploads", exist_ok=True)
    
    with open(temp_file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    try:
        # Process the TSV file
        await vector_service.process_tsv_file(
            temp_file_path,
            collection_name,
            text_column,
            id_column,
            additional_columns
        )
        return {"message": "TSV file processed and vectors inserted successfully"}
    finally:
        # Clean up temporary file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
