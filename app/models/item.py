from pydantic import BaseModel, Field
from typing import Optional, Dict, Any

class Item(BaseModel):
    id: str = Field(..., description="Unique identifier for the item")
    description: str = Field(..., description="Detailed description of the item")
    merk_schoen: Optional[str] = Field(None, description="Merk Schoen (Shoe Brand)")
    type_schoen: Optional[str] = Field(None, description="Type Schoen (Shoe Type)")
    model_schoen: Optional[str] = Field(None, description="Model Schoen (Shoe Model)")
    kleur_schoen: Optional[str] = Field(None, description="Kleur Schoen (Shoe Color)")
    maat_schoen: Optional[str] = Field(None, description="Maat Schoen (Shoe Size)")
    kruipneus: Optional[str] = Field(None, description="Met Kruipneus / Zonder Kruipneus")
    veiligheidsklasse: Optional[str] = Field(None, description="Veiligheidsklasse (Safety Class)")
    attributes: Dict[str, Any] = Field(default_factory=dict, description="Extracted attributes for the item")
    source: Optional[str] = Field(None, description="Source from which attributes were extracted (e.g., EZbase, Website, LLM)")
    status: str = Field("pending", description="Current processing status of the item")

class ItemProcessingResult(BaseModel):
    item_id: str
    status: str
    extracted_attributes: Dict[str, Any]
    message: Optional[str] = None
