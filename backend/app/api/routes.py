"""
Top-level API router.

Each domain (auth, documents, chat, sources, admin) gets its own router
module in this package as it's implemented in later phases. This file only
wires them together so `app.main` stays a thin entrypoint.
"""
from fastapi import APIRouter

from app.api import admin, auth, chat, documents, health, search

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(search.router, prefix="/search", tags=["search"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
