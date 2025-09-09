from pydantic import BaseModel, Field
from typing import Optional, Dict, Any

class Item(BaseModel):
    id: str = Field(..., description="Unique identifier for the item")
    description: str = Field(..., description="Detailed description of the item")
    attributes: Dict[str, Any] = Field(default_factory=dict, description="Extracted attributes for the item")
    source: Optional[str] = Field(None, description="Source from which attributes were extracted (e.g., EZbase, Website, LLM)")
    status: str = Field("pending", description="Current processing status of the item")

class ItemProcessingResult(BaseModel):
    item_id: str
    status: str
    extracted_attributes: Dict[str, Any]
    message: Optional[str] = None
