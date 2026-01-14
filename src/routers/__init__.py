from fastapi import APIRouter

from .v1 import eda_router

v1_router = APIRouter(prefix="/api/v1")

v1_router.include_router(eda_router)