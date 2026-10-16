"""
Application entrypoint.

Run with:
    uvicorn app.main:app --reload

This file stays intentionally thin — it only assembles the app. Business
logic lives in app/services, app/agents, app/retrieval, etc.
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import api_router
from app.core.config import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("amm_rag")

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s [env=%s]", settings.APP_NAME, settings.APP_ENV)
    yield
    logger.info("Shutting down %s", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Adaptive Multi-Agent Multimodal RAG with Confidence-Aware "
        "Verification and Explainable Personalized Retrieval for "
        "Enterprise Knowledge Management."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/")
def root() -> dict:
    return {"message": f"{settings.APP_NAME} is running. See /docs for the API."}
