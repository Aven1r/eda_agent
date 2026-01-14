from io import BytesIO
from pathlib import Path
from typing import List

import pandas as pd
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from src.schemas.eda import (
    ColumnDescription,
    ColumnDescriptionRequest,
    ColumnDescriptionResponse,
    DatasetListResponse,
    DatasetSummary,
    QueryRequest,
    QueryResponse,
    UploadDatasetResponse,
)
from src.services.data_store import default_data_store
from src.services.eda import (
    create_plot,
    describe_dataframe,
    generate_column_descriptions,
    generate_plot_code,
    request_query_analysis,
    summarize_dataframe,
)
from src.utils.logging import logger

eda_router = APIRouter(tags=["EDA"], prefix="/eda")

DATA_DIR = Path(__file__).resolve().parents[3] / "data"
PLOT_DIR = DATA_DIR / "plots"


@eda_router.get(
    "/datasets/list",
    status_code=status.HTTP_200_OK,
    response_model=DatasetListResponse,
)
async def list_datasets(user_id: int) -> DatasetListResponse:
    store = default_data_store()
    records = store.list_datasets_for_user(user_id)
    datasets = [
        DatasetSummary(
            dataset_id=record.id,
            filename=record.filename,
            row_count=record.row_count,
            created_at=record.created_at,
        )
        for record in records
    ]
    return DatasetListResponse(user_id=user_id, datasets=datasets)


@eda_router.post(
    "/datasets/upload",
    status_code=status.HTTP_201_CREATED,
    response_model=UploadDatasetResponse,
)
async def upload_dataset(
    user_id: int = Form(...), file: UploadFile = File(...)
) -> UploadDatasetResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")

    content = await file.read()

    try:
        df = pd.read_csv(BytesIO(content))
    except Exception as exc:
        logger.warning(f"Failed to parse CSV: {exc}")
        raise HTTPException(status_code=400, detail="Invalid CSV file.") from exc

    store = default_data_store()
    owner_id = store.get_or_create_user(user_id)
    record = store.save_dataset(
        owner_id=owner_id,
        filename=file.filename,
        file_content=content,
        row_count=int(df.shape[0]),
    )

    return UploadDatasetResponse(
        dataset_id=record.id,
        filename=record.filename,
        row_count=record.row_count,
    )


@eda_router.post(
    "/datasets/describe",
    status_code=status.HTTP_200_OK,
    response_model=ColumnDescriptionResponse,
)
async def describe_columns(
    request: ColumnDescriptionRequest,
) -> ColumnDescriptionResponse:
    store = default_data_store()
    record = store.get_dataset(request.dataset_id, request.user_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    df = pd.read_csv(BytesIO(record.file_content))
    columns_info = describe_dataframe(df)
    cached_columns = store.get_column_descriptions(record.id)
    cached_by_name = {
        column["name"]: column for column in cached_columns if column.get("description")
    }
    descriptions = {}
    if cached_by_name:
        descriptions = {
            name: column["description"] for name, column in cached_by_name.items()
        }
    if len(descriptions) < len(columns_info):
        descriptions.update(
            generate_column_descriptions(columns=columns_info, context=request.context)
        )

    columns: List[ColumnDescription] = []
    for column in columns_info:
        columns.append(
            ColumnDescription(
                name=column.name,
                inferred_type=column.inferred_type,
                description=descriptions.get(column.name, "No description available."),
                sample_values=column.sample_values,
            )
        )

    store.upsert_columns(
        table_id=record.id,
        columns=[
            {
                "name": column.name,
                "column_type": column.inferred_type.value,
                "description": descriptions.get(
                    column.name, "No description available."
                ),
                "sample_values": column.sample_values,
            }
            for column in columns_info
        ],
    )

    return ColumnDescriptionResponse(dataset_id=request.dataset_id, columns=columns)


@eda_router.post(
    "/datasets/query",
    status_code=status.HTTP_200_OK,
    response_model=QueryResponse,
)
async def query_dataset(request: QueryRequest) -> QueryResponse:
    store = default_data_store()
    record = store.get_dataset(request.dataset_id, request.user_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    df = pd.read_csv(BytesIO(record.file_content))
    columns_info = describe_dataframe(df)
    summary = summarize_dataframe(df)
    analysis = request_query_analysis(
        question=request.question, columns=columns_info, summary=summary
    )

    status_value = analysis.get("status", "decline")
    if status_value == "decline":
        return QueryResponse(
            status="decline",
            decline_reason=analysis.get(
                "decline_reason", "Question is not about the dataset."
            ),
        )

    plot_type = analysis.get("plot_type", "none")
    plot_columns = analysis.get("plot_columns", []) or []
    if not isinstance(plot_columns, list):
        plot_columns = []

    plot_path, plot_base64 = create_plot(
        df=df, plot_type=plot_type, plot_columns=plot_columns, output_dir=PLOT_DIR
    )
    generated_code = analysis.get("code") or generate_plot_code(
        plot_type=plot_type, plot_columns=plot_columns
    )

    return QueryResponse(
        status="answer",
        answer_text=analysis.get("answer", "Analysis completed."),
        generated_code=generated_code,
        plot_base64=plot_base64,
        plot_path=plot_path,
    )
