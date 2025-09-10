from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from typing import List, Optional, Dict, Any
import os
import uuid
import pandas as pd
from app.services.vector_service_new import VectorService
from app.core.config import settings
import os

router = APIRouter()
vector_service = VectorService(settings.QDRANT_URL)

@router.post("/test-embedding")
async def test_embedding(text: str = "Test product description"):
    """Test endpoint to generate a single embedding"""
    try:
        embedding = await vector_service.test_embedding(text)
        return {
            "status": "success",
            "text": text,
            "embedding_size": len(embedding),
            "embedding": embedding[:5]  # Just show first 5 values
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def check_health():
    """Check if Qdrant is accessible"""
    try:
        # Try to list collections as a health check
        collections = vector_service.qdrant_service.list_collections()
        return {
            "status": "healthy",
            "qdrant_url": settings.QDRANT_URL,
            "collections": collections
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error connecting to Qdrant: {str(e)}")

@router.get("/collections")
async def list_collections():
    """List all available collections"""
    try:
        collections = vector_service.qdrant_service.list_collections()
        return {"collections": collections}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/collections/{collection_name}")
async def get_collection_info(collection_name: str):
    """Get detailed information about a specific collection"""
    try:
        info = vector_service.qdrant_service.get_collection_info(collection_name)
        return {"collection_info": info}
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Collection {collection_name} not found")

@router.get("/collections/{collection_name}/items")
async def get_collection_items(collection_name: str, limit: int = 10):
    """Get items from a collection"""
    try:
        # Get collection info first
        collection_info = vector_service.qdrant_service.get_collection_info(collection_name)
        items = vector_service.qdrant_service.get_collection_items(collection_name, limit)
        
        return {
            "collection_info": collection_info,
            "items": items,
            "total_items_returned": len(items)
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Error with collection {collection_name}: {str(e)}")

@router.post("/process-delimited")
async def process_delimited_file(
    file: UploadFile = File(...),
    collection_name: str = Form("default_collection"),
    text_column: str = Form("description"),
    id_column: Optional[str] = Form(None),
    additional_columns: Optional[List[str]] = Form(None),
    sep: Optional[str] = Form(None),
):
    print(f"\n=== Starting file processing ===")
    print(f"File name: {file.filename}")
    print(f"Collection name: {collection_name}")
    print(f"Text column: {text_column}")
    print(f"ID column: {id_column}")
    
    # Save uploaded file temporarily, handle empty or unsafe filenames
    upload_dir = "uploads"  # Changed from /app/uploads to work with local volume mapping
    os.makedirs(upload_dir, exist_ok=True)
    original_name = (file.filename or "").strip()
    safe_name = os.path.basename(original_name) if original_name else f"upload_{uuid.uuid4().hex}.csv"
    temp_file_path = os.path.join(upload_dir, safe_name)
    
    print(f"Saving file to: {temp_file_path}")

    with open(temp_file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    try:
        # First read and validate the file
        df = pd.read_csv(temp_file_path, sep='\t' if sep is None else sep)
        row_count = len(df)
        print(f"Successfully read file with {row_count} rows")
        print(f"Columns found: {list(df.columns)}")

        if text_column not in df.columns:
            raise ValueError(f"Text column '{text_column}' not found. Available columns: {list(df.columns)}")

        # Process the file (CSV/TSV) with all available columns as additional payload
        df = pd.read_csv(temp_file_path, sep=sep or '\t')
        all_columns = [col for col in df.columns if col not in [text_column, id_column]]
        
        points = await vector_service.process_delimited_file(
            temp_file_path,
            collection_name,
            text_column,
            id_column,
            all_columns,  # Include all other columns as additional payload
            sep,
        )

        # Verify the collection after insertion
        collection_info = vector_service.qdrant_service.get_collection_info(collection_name)
        vectors_count = collection_info.get('vectors_count', 0) if collection_info else 0
        
        return {
            "message": "File processed and vectors inserted successfully",
            "details": {
                "rows_processed": row_count,
                "vectors_inserted": len(points) if points else 0,
                "additional_columns_included": all_columns,
                "collection_info": {
                    "name": collection_name,
                    "vectors_count": vectors_count
                }
            }
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")
    finally:
        # Clean up temporary file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
