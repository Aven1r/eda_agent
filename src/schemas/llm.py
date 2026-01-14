from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from src.schemas.states import ColumnType, QueryStatus


class TableSchemaUpdateRequest(BaseModel):
    """Used when user manually edits column desc/type (S5B_EDIT_COLUMN)"""

    column_name: str
    new_description: Optional[str] = None
    new_type: Optional[ColumnType] = None


class LLMFillRequest(BaseModel):
    """Trigger S4_LLM_FILL"""

    table_id: int
    context: Optional[str] = Field(
        None, description="Optional user context about the dataset"
    )


# --- Querying (S6, S7, S7B, S8) ---
class QueryRequest(BaseModel):
    """User sends text query (S6_QUERY_MODE)"""

    table_id: int
    query_text: str
    chat_history: List[Dict[str, str]] = []  # [{'role': 'user', 'content': '...'}]


class ClarificationOption(BaseModel):
    column_name: str
    ambiguity_reason: str
    options: List[str]


class QueryResponse(BaseModel):
    """Response handling Result (S7B) or Clarification (S8)"""

    status: QueryStatus
    answer_text: Optional[str] = None
    generated_code: Optional[str] = Field(
        None, description="The pandas/sql code generated"
    )
    result_data: Optional[Dict[str, Any]] = Field(
        None, description="JSON representation of result if applicable"
    )
    clarification_needed: Optional[ClarificationOption] = None
