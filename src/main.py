import asyncio
import threading
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import ORJSONResponse
from telegram import Update

from src.bot.app import build_application
from src.configurations.settings import settings
from src.routers import v1_router
from src.utils.logging import logger

settings.export_to_env()

description = """ИИ-Помощник DA"""

tags_metadata = [
    {
        "name": "ML",
        "description": "ML Эндпоинты",
    },
]


# Health check endpoint handlers вынесены отдельно
async def liveness():
    return {"status": "The service is live"}


async def readiness():
    return {"status": "The service is ready"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("Starting application...")

    tg_app = build_application()

    await tg_app.initialize()
    await tg_app.start()

    await tg_app.updater.start_polling(allowed_updates=Update.ALL_TYPES)

    logger.info("Telegram bot polling started")

    # Start health server в отдельном потоке
    health_thread = threading.Thread(target=_start_health_server, daemon=True)
    health_thread.start()
    logger.info(f"Health server started on port {settings.HEALTH_APP_PORT}")

    try:
        yield
    finally:
        logger.info("Shutting down application...")

        await tg_app.updater.stop()
        await tg_app.stop()
        await tg_app.shutdown()

        logger.info("Telegram bot stopped")

    logger.info("Shutting down application...")


def create_health_application():
    """Health check FastAPI application"""

    health_app = FastAPI(
        title="Health Check", swagger_ui_parameters={"defaultModelsExpandDepth": -1}
    )

    # Привязка маршрутов к вынесенным функциям
    health_app.get("/healthz/liveness")(liveness)
    health_app.get("/healthz/readiness")(readiness)

    return health_app


def _start_health_server():
    """Start health check server"""
    try:
        uvicorn.run(
            health_app,
            host="0.0.0.0",
            port=settings.HEALTH_APP_PORT,
            log_level="info",
            access_log=False,
        )
    except Exception as e:
        logger.error(f"Failed to start health server: {e}")


def create_application():
    """Main FastAPI application"""
    app = FastAPI(
        title="Data Agent",
        description=description,
        version="0.0.1",
        default_response_class=ORJSONResponse,
        openapi_tags=tags_metadata,
        lifespan=lifespan,
    )

    app.include_router(v1_router)

    return app


app = create_application()
health_app = create_health_application()


def main():
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=settings.APPLICATION_PORT,
        log_level="info",
        reload=False,
    )


if __name__ == "__main__":
    main()
