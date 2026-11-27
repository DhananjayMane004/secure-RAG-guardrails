"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.db.session import init_db
from app.schemas.common import HealthResponse


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Ensure required data directories and database tables exist on startup."""
    settings = get_settings()
    for directory in (
        settings.RAW_DATA_DIR,
        settings.PROCESSED_DATA_DIR,
        settings.CHROMA_PERSIST_DIR,
        settings.FAISS_INDEX_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)
    if settings.APP_ENV != "test":
        init_db()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    def health_check() -> HealthResponse:
        return HealthResponse(
            status="ok",
            app_name=settings.APP_NAME,
            environment=settings.APP_ENV,
        )

    return app


app = create_app()
