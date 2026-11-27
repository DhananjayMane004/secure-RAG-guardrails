"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings backed by `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    APP_NAME: str = "Secure Enterprise RAG Platform"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    SECRET_KEY: str = "dev-secret-key-replace-in-prod"

    # LLM & Embeddings
    OPENAI_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    HUGGINGFACE_TOKEN: str = ""

    # Guardrails
    GUARDRAILS_API_KEY: str = ""
    ENABLE_PROMPT_INJECTION_CHECK: bool = True
    ENABLE_PII_REDACTION: bool = True
    ENABLE_HALLUCINATION_CHECK: bool = True

    # Database
    DATABASE_URL: str = "postgresql+psycopg2://rag_user:rag_dev_password@localhost:5432/enterprise_rag"

    # Vector Stores & Data Paths
    VECTOR_STORE_BACKEND: str = "chromadb"
    CHROMA_PERSIST_DIR: Path = Path("./data/indexes/chroma")
    FAISS_INDEX_DIR: Path = Path("./data/indexes/faiss")
    RAW_DATA_DIR: Path = Path("./data/raw")
    PROCESSED_DATA_DIR: Path = Path("./data/processed")

    # Ingestion Defaults
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 120
    MAX_UPLOAD_SIZE_MB: int = 25


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
