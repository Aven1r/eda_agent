from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Optional

import psycopg2
from psycopg2.extras import Json

from src.configurations.settings import settings


@dataclass
class DatasetRecord:
    id: int
    user_id: int
    filename: str
    file_content: bytes
    row_count: int
    created_at: str


class DataStore:
    def __init__(self, dsn: str):
        self.dsn = dsn

    def _connect(self):
        return psycopg2.connect(self.dsn)

    def get_or_create_user(self, telegram_id: int) -> int:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT id FROM users WHERE telegram_id = %s",
                    (telegram_id,),
                )
                row = cursor.fetchone()
                if row:
                    return int(row[0])
                cursor.execute(
                    """
                    INSERT INTO users (telegram_id)
                    VALUES (%s)
                    RETURNING id
                    """,
                    (telegram_id,),
                )
                user_id = cursor.fetchone()[0]
                conn.commit()
                return int(user_id)

    def save_dataset(
        self,
        owner_id: int,
        filename: str,
        file_content: bytes,
        row_count: int,
    ) -> DatasetRecord:
        created_at = datetime.utcnow().isoformat()
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO user_tables (
                        owner_id, file_name, file_content, row_count, created_at
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        owner_id,
                        filename,
                        psycopg2.Binary(file_content),
                        row_count,
                        created_at,
                    ),
                )
                dataset_id = cursor.fetchone()[0]
                conn.commit()
        return DatasetRecord(
            id=dataset_id,
            user_id=owner_id,
            filename=filename,
            file_content=file_content,
            row_count=row_count,
            created_at=created_at,
        )

    def get_dataset(self, dataset_id: int, telegram_id: int) -> Optional[DatasetRecord]:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        t.id,
                        t.owner_id,
                        t.file_name,
                        t.file_content,
                        t.row_count,
                        t.created_at
                    FROM user_tables t
                    JOIN users u ON u.id = t.owner_id
                    WHERE t.id = %s AND u.telegram_id = %s
                    """,
                    (dataset_id, telegram_id),
                )
                row = cursor.fetchone()
        if not row:
            return None
        return DatasetRecord(
            id=row[0],
            user_id=row[1],
            filename=row[2],
            file_content=bytes(row[3]),
            row_count=row[4],
            created_at=row[5],
        )

    def list_datasets_for_user(self, telegram_id: int) -> list[DatasetRecord]:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        t.id,
                        t.owner_id,
                        t.file_name,
                        t.file_content,
                        t.row_count,
                        t.created_at
                    FROM user_tables t
                    JOIN users u ON u.id = t.owner_id
                    WHERE u.telegram_id = %s
                    ORDER BY t.created_at DESC
                    """,
                    (telegram_id,),
                )
                rows = cursor.fetchall()
        return [
            DatasetRecord(
                id=row[0],
                user_id=row[1],
                filename=row[2],
                file_content=bytes(row[3]),
                row_count=row[4],
                created_at=row[5],
            )
            for row in rows
        ]

    def upsert_columns(
        self,
        table_id: int,
        columns: Iterable[dict],
    ) -> None:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                for column in columns:
                    cursor.execute(
                        """
                        INSERT INTO table_columns (table_id, column_name, column_type, description, sample_values)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (table_id, column_name)
                        DO UPDATE SET
                            column_type = EXCLUDED.column_type,
                            description = EXCLUDED.description,
                            sample_values = EXCLUDED.sample_values
                        """,
                        (
                            table_id,
                            column["name"],
                            column["column_type"],
                            column["description"],
                            Json(column["sample_values"]),
                        ),
                    )
                conn.commit()

    def get_column_descriptions(self, table_id: int) -> list[dict]:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT column_name, column_type, description, sample_values
                    FROM table_columns
                    WHERE table_id = %s
                    """,
                    (table_id,),
                )
                rows = cursor.fetchall()
        return [
            {
                "name": row[0],
                "column_type": row[1],
                "description": row[2],
                "sample_values": row[3] or [],
            }
            for row in rows
        ]


def default_data_store() -> DataStore:
    return DataStore(dsn=settings.postgres_dsn)
