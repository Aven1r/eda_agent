from fastapi import APIRouter

from .v1 import ml_router

v1_router = APIRouter(prefix="/api/v1")

v1_router.include_router(ml_router)
