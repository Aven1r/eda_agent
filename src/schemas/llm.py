from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from src.schemas.states import ColumnType, QueryStatus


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
