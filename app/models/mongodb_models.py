from datetime import datetime
from typing import Optional

# Note: We keep this module minimal and avoid hard Pydantic coupling to
# sidestep version differences. Routes/services can return plain dicts.

class UploadFileMetadata:
    """Lightweight container for upload file metadata.

    This is intentionally not a Pydantic model to keep compatibility simple.
    Convert to dict via as_dict() when inserting into MongoDB.
    """

    def __init__(
        self,
        *,
        filename: str,
        saved_path: str,
        content_type: Optional[str],
        file_size_bytes: int,
        created_at: Optional[datetime] = None,
    ) -> None:
        self.filename = filename
        self.saved_path = saved_path
        self.content_type = content_type
        self.file_size_bytes = int(file_size_bytes)
        self.created_at = created_at or datetime.utcnow()

    def as_dict(self) -> dict:
        return {
            "filename": self.filename,
            "saved_path": self.saved_path,
            "content_type": self.content_type,
            "file_size_bytes": self.file_size_bytes,
            "created_at": self.created_at,
        }


