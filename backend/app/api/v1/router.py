"""API v1 router aggregating all versioned endpoints."""

from fastapi import APIRouter

from app.api.v1 import audit, documents, evaluate, ingest, query

api_router = APIRouter()
api_router.include_router(ingest.router)
api_router.include_router(query.router)
api_router.include_router(documents.router)
api_router.include_router(audit.router)
api_router.include_router(evaluate.router)
