from fastapi import APIRouter, UploadFile, HTTPException
from typing import List, Dict, Optional, Literal
from pydantic import BaseModel, HttpUrl
import pandas as pd
import io
import os
from app.core.logging import logger
from app.services.mongodb_service import mongodb_service
from app.models.mongodb_models import UploadFileMetadata
from app.services.sitemap_service import validate_sitemap
from datetime import datetime
router = APIRouter()

ALLOWED_EXTENSIONS = {'.csv', '.tsv'}
REQUIRED_COLUMNS = {'id', 'description'}

def validate_file_extension(filename: str) -> bool:
    return any(filename.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS)

def validate_file_content(file_content: bytes) -> pd.DataFrame:
    """
    Validate the file content using pandas and return the DataFrame if valid.
    """
    try:
        # Try reading as CSV first
        df = pd.read_csv(io.BytesIO(file_content))
    except:
        try:
            # If CSV fails, try reading as TSV
            df = pd.read_csv(io.BytesIO(file_content), sep='\t')
        except Exception as e:
            logger.error(f"Error reading file: {str(e)}")
            raise HTTPException(status_code=400, detail="Invalid file format. File must be valid CSV or TSV.")
    
    # Convert column names to lowercase for case-insensitive comparison
    df.columns = df.columns.str.lower()
    
    # Check missing required columns using pandas
    missing_cols = REQUIRED_COLUMNS - set(df.columns)
    if missing_cols:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required columns: {', '.join(missing_cols)}"
        )
    
    # Check for empty/null values using pandas isnull
    empty_columns = {col: df[col].isnull().sum() for col in REQUIRED_COLUMNS}
    empty_cols = {col: count for col, count in empty_columns.items() if count > 0}
    
    if empty_cols:
        details = [f"{col}: {count} empty values" for col, count in empty_cols.items()]
        raise HTTPException(
            status_code=400,
            detail=f"Found empty values in columns: {', '.join(details)}"
        )
    
    # Basic data quality checks
    # Check for duplicate IDs
    duplicate_ids = int(df['id'].duplicated().sum())
    if duplicate_ids > 0:
        logger.warning(f"Found {duplicate_ids} duplicate IDs in the file")
    
    # Check for whitespace in descriptions
    empty_desc = int(df['description'].str.strip().eq('').sum())
    if empty_desc > 0:
        logger.warning(f"Found {empty_desc} descriptions that are just whitespace")
    
    # Add some basic statistics logging
    logger.info(f"File Statistics:")
    logger.info(f"Total Rows: {len(df)}")
    logger.info(f"Columns: {', '.join(df.columns)}")
    logger.info(f"Memory Usage: {df.memory_usage().sum() / 1024:.2f} KB")
    
    return df

UPLOAD_DIR = "/app/uploads"

@router.post("/upload")
async def upload_file(file: UploadFile):
    """
    Upload and validate a CSV or TSV file.
    File must contain 'ID' and 'Description' columns with no empty values.
    Returns detailed statistics about the uploaded file.
    """
    import os
    
    # Create uploads directory if it doesn't exist
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    
    # Validate file extension
    if not validate_file_extension(file.filename):
        logger.error(f"Invalid file extension: {file.filename}")
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file extension. Allowed extensions are: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    try:
        # Read file content
        content = await file.read()
        
        # Validate file content and get DataFrame
        df = validate_file_content(content)
        
        # Save the file
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as f:
            f.write(content)
        
        # Calculate some useful statistics and convert numpy types to Python native types
        stats = {
            "total_rows": int(len(df)),
            "unique_ids": int(df['id'].nunique()),
            "avg_description_length": float(df['description'].str.len().mean()),
            "min_description_length": int(df['description'].str.len().min()),
            "max_description_length": int(df['description'].str.len().max())
        }

        # Persist metadata to MongoDB
        metadata = UploadFileMetadata(
            filename=file.filename,
            saved_path=file_path,
            content_type=getattr(file, "content_type", None),
            file_size_bytes=len(content),
        )
        doc_id = await mongodb_service.create_upload_file(metadata.as_dict())

        return {
            "message": "Your file is under Process",
            "details": {
                "id": doc_id,
                "filename": file.filename,
                "saved_path": file_path,
                "rows": len(df),
                "columns": list(df.columns),
                "statistics": stats
            }
        }
        
    except Exception as e:
        logger.error(f"Error processing file {file.filename}: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Error processing file: {str(e)}")

@router.delete("/files/{filename}")
async def delete_file(filename: str):
    """
    Delete a specific uploaded file by filename.
    """
    file_path = os.path.join(UPLOAD_DIR, filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=404,
            detail=f"File '{filename}' not found"
        )
    
    try:
        os.remove(file_path)
        # Sync delete in MongoDB
        deleted = await mongodb_service.delete_upload_file_by_filename(filename)
        if deleted == 0:
            logger.warning(f"No MongoDB document found for filename: {filename}")
        logger.info(f"Successfully deleted file: {filename}")
        return {"message": f"File '{filename}' was successfully deleted", "db_deleted": deleted}
    except Exception as e:
        logger.error(f"Error deleting file {filename}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error deleting file: {str(e)}"
        )

@router.delete("/files")
async def delete_all_files():
    """
    Delete all uploaded files.
    """
    if not os.path.exists(UPLOAD_DIR):
        return {"message": "No files to delete"}
    
    try:
        deleted_files = []
        for filename in os.listdir(UPLOAD_DIR):
            file_path = os.path.join(UPLOAD_DIR, filename)
            if os.path.isfile(file_path):
                os.remove(file_path)
                deleted_files.append(filename)
        
        # Delete all from MongoDB as well
        db_deleted = await mongodb_service.delete_all_upload_files()

        if deleted_files:
            logger.info(f"Successfully deleted {len(deleted_files)} files")
            return {
                "message": f"Successfully deleted {len(deleted_files)} files",
                "deleted_files": deleted_files,
                "db_deleted": db_deleted
            }
        else:
            return {"message": "No files to delete"}
            
    except Exception as e:
        logger.error(f"Error deleting files: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error deleting files: {str(e)}"
        )

# Database-backed listing and retrieval

@router.get("/files")
async def list_uploaded_files(limit: int = 100, skip: int = 0):
    """List uploaded files from MongoDB."""
    try:
        docs = await mongodb_service.list_upload_files(limit=limit, skip=skip)
        return {"items": docs, "count": len(docs)}
    except Exception as e:
        logger.error(f"Error listing files: {e}")
        raise HTTPException(status_code=500, detail=f"Error listing files: {str(e)}")


@router.get("/files/{filename}")
async def get_uploaded_file(filename: str):
    """Get a single uploaded file record from MongoDB by filename."""
    try:
        doc = await mongodb_service.get_upload_file_by_filename(filename)
        if not doc:
            raise HTTPException(status_code=404, detail="File record not found")
        return doc
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching file record: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching file record: {str(e)}")
class WebsiteBase(BaseModel):
    url: HttpUrl
    tag: Literal["supplier", "competitor"]
    description: Optional[str] = None

class WebsiteCreate(WebsiteBase):
    pass

class WebsiteUpdate(BaseModel):
    tag: Optional[Literal["supplier", "competitor"]] = None
    description: Optional[str] = None

class Website(WebsiteBase):
    id: str
    has_sitemap: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

# Website Management Endpoints
@router.post("/websites", response_model=Website)
async def create_website(website: WebsiteCreate):
    """
    Create a new website entry.
    Validates sitemap and stores in MongoDB only if sitemap is found.
    """
    try:
        # Validate sitemap
        has_sitemap = await validate_sitemap(str(website.url))
        
        # If no sitemap found, return error
        if not has_sitemap:
            raise HTTPException(
                status_code=400,
                detail=f"No sitemap found for website {website.url}"
            )
        
        # Prepare website data
        website_data = {
            **website.dict(),
            "has_sitemap": has_sitemap,
            "created_at": datetime.utcnow(),
            "url": str(website.url)  # Convert URL to string for MongoDB
        }
        
        # Store in MongoDB
        doc_id = await mongodb_service.create_website(website_data)
        
        # Get the created website
        created = await mongodb_service.get_website(doc_id)
        if not created:
            raise HTTPException(status_code=500, detail="Failed to create website")
        
        return Website(**created)
    
    except Exception as e:
        logger.error(f"Error creating website: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Error creating website: {str(e)}")

@router.get("/websites", response_model=List[Website])
async def list_websites(
    tag: Optional[Literal["supplier", "competitor"]] = None,
    has_sitemap: Optional[bool] = None,
    limit: int = 100,
    skip: int = 0
):
    """
    List websites with optional filtering by tag and sitemap status.
    """
    try:
        # Prepare filter
        filter_dict = {}
        if tag:
            filter_dict["tag"] = tag
        if has_sitemap is not None:
            filter_dict["has_sitemap"] = has_sitemap
            
        websites = await mongodb_service.list_websites(
            filter_dict=filter_dict,
            limit=limit,
            skip=skip
        )
        return [Website(**w) for w in websites]
    
    except Exception as e:
        logger.error(f"Error listing websites: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error listing websites: {str(e)}")

@router.get("/websites/{website_id}", response_model=Website)
async def get_website(website_id: str):
    """
    Get a specific website by ID.
    """
    website = await mongodb_service.get_website(website_id)
    if not website:
        raise HTTPException(status_code=404, detail="Website not found")
    return Website(**website)

@router.put("/websites/{website_id}", response_model=Website)
async def update_website(website_id: str, website_update: WebsiteUpdate):
    """
    Update a website's tag or description.
    """
    try:
        # Get existing website
        existing = await mongodb_service.get_website(website_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Website not found")
        
        # Prepare update data
        update_data = website_update.dict(exclude_unset=True)
        if update_data:
            update_data["updated_at"] = datetime.utcnow()
            
            # Update in MongoDB
            updated = await mongodb_service.update_website(website_id, update_data)
            if not updated:
                raise HTTPException(status_code=500, detail="Failed to update website")
            
            # Get updated website
            website = await mongodb_service.get_website(website_id)
            return Website(**website)
        
        return Website(**existing)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating website: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error updating website: {str(e)}")

@router.delete("/websites/{website_id}")
async def delete_website(website_id: str):
    """
    Delete a website by ID.
    """
    try:
        # Check if website exists
        existing = await mongodb_service.get_website(website_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Website not found")
        
        # Delete from MongoDB
        deleted = await mongodb_service.delete_website(website_id)
        if not deleted:
            raise HTTPException(status_code=500, detail="Failed to delete website")
        
        return {"message": f"Website {website_id} successfully deleted"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting website: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error deleting website: {str(e)}")
