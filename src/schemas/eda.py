from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from src.schemas.states import ColumnType


class DatasetSummary(BaseModel):
    dataset_id: int
    filename: str
    row_count: int
    created_at: datetime


class DatasetListResponse(BaseModel):
    user_id: int
    datasets: List[DatasetSummary]


class UploadDatasetResponse(BaseModel):
    dataset_id: int
    filename: str
    row_count: int


class ColumnDescriptionRequest(BaseModel):
    user_id: int
    dataset_id: int
    context: Optional[str] = Field(
        None, description="Optional user-provided context about the dataset"
    )


class ColumnDescription(BaseModel):
    name: str
    inferred_type: ColumnType
    description: str
    sample_values: List[str]


class ColumnDescriptionResponse(BaseModel):
    dataset_id: int
    columns: List[ColumnDescription]


class QueryRequest(BaseModel):
    user_id: int
    dataset_id: int
    question: str


class QueryResponse(BaseModel):
    status: str
    answer_text: Optional[str] = None
    generated_code: Optional[str] = None
    plot_base64: Optional[str] = None
    plot_path: Optional[str] = None
    decline_reason: Optional[str] = None
