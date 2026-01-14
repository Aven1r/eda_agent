from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from src.schemas.states import ColumnType


class TableMetadata(BaseModel):
    id: int
    owner_id: int
    filename: str
    row_count: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- Profiling & Description (S3, S4, S5) ---
class ColumnProfile(BaseModel):
    name: str
    original_type: str
    suggested_type: ColumnType
    description: Optional[str] = None
    sample_values: List[Any] = []
