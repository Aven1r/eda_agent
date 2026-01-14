"""
Модуль с настройками окружения.
Служит для того, чтобы все настройки лежали в одном месте.
А также для того, чтобы подтягивать переменные из окружения (секретов).

Для того, чтобы переменные сюда подтянулись, нужно создать файл credentials.env
И поместить в него переменные, которые определены в настройках.
Пример находится в файлике credentials.env.example
"""

import os
from base64 import b64encode
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

current_dir = os.path.dirname(os.path.abspath(__file__))
target_dir = os.path.dirname(os.path.dirname(current_dir))
env_file = os.path.join(target_dir, ".env")


class Settings(BaseSettings):

    OLLAMA_API_KEY: str

    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "postgres"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    EDA_API_BASE_URL: str = "http://localhost:8001/api/v1"

    APPLICATION_PORT: int = 8001
    HEALTH_APP_PORT: int = 8002

    model_config = SettingsConfigDict(
        env_file=env_file, env_file_encoding="utf-8", frozen=True
    )

    def export_to_env(self):
        """Export settings to os.environ"""
        fields_to_export = [
            "OLLAMA_API_KEY",
            "LOCAL_LLM_NAME",
            "TELEGRAM_BOT_TOKEN",
            "EDA_API_BASE_URL",
        ]
        for field in fields_to_export:
            value = getattr(self, field, None)
            if value is not None:
                os.environ[field] = str(value)

    @property
    def postgres_dsn(self) -> str:
        return (
            "dbname={db} user={user} password={password} host={host} port={port}"
        ).format(
            db=self.POSTGRES_DB,
            user=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
        )


settings = Settings()
