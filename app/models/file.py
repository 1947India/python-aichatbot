from pydantic import BaseModel, Field
from typing import List, Dict, Any

class FileUploadResponse(BaseModel):
    filename: str = Field(..., description="Name of the uploaded file")
    status: str = Field(..., description="Status of the file upload and processing")
    message: str = Field(..., description="Detailed message about the upload process")
    total_items: int = Field(0, description="Total number of items found in the file")
    processed_items: int = Field(0, description="Number of items successfully processed")
    failed_items: int = Field(0, description="Number of items that failed processing")
    errors: List[Dict[str, Any]] = Field(default_factory=list, description="List of errors encountered during processing")
