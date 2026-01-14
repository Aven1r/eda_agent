import base64
from dataclasses import dataclass
from datetime import datetime
from typing import List

import httpx


@dataclass
class DatasetSummary:
    dataset_id: int
    filename: str
    row_count: int
    created_at: datetime
    
class EdaApiClient:
    def __init__(self, base_url: str) -> None:
        self._client = httpx.AsyncClient(base_url=base_url, timeout=30)

    async def close(self) -> None:
        await self._client.aclose()

    async def list_datasets(self, user_id: int) -> List[DatasetSummary]:
        response = await self._client.get(
            "/eda/datasets/list", params={"user_id": user_id}
        )
        response.raise_for_status()
        payload = response.json()
        return [DatasetSummary(**item) for item in payload.get("datasets", [])]

    async def upload_dataset(self, user_id: int, filename: str, content: bytes) -> dict:
        response = await self._client.post(
            "/eda/datasets/upload",
            data={"user_id": str(user_id)},
            files={"file": (filename, content, "text/csv")},
        )
        response.raise_for_status()
        return response.json()

    async def describe_dataset(self, user_id: int, dataset_id: int) -> dict:
        response = await self._client.post(
            "/eda/datasets/describe",
            json={"user_id": user_id, "dataset_id": dataset_id, "context": None},
        )
        response.raise_for_status()
        return response.json()

    async def query_dataset(self, user_id: int, dataset_id: int, question: str) -> dict:
        response = await self._client.post(
            "/eda/datasets/query",
            json={"user_id": user_id, "dataset_id": dataset_id, "question": question},
        )
        response.raise_for_status()
        return response.json()