"""Shared FastAPI dependency providers for retrieval, guardrails, and orchestration."""

from functools import lru_cache

from app.core.config import get_settings
from app.guardrails.service import GuardrailsService
from app.orchestration.generator import AnswerGenerator
from app.orchestration.graph import RAGOrchestrator
from app.retrieval.bm25_store import BM25Index
from app.retrieval.embeddings import EmbeddingService
from app.retrieval.hybrid import HybridRetriever
from app.retrieval.query_rewriter import QueryRewriter
from app.retrieval.reranker import CrossEncoderReranker
from app.retrieval.vector_store import BaseVectorStore, get_vector_store


@lru_cache
def get_bm25_index() -> BM25Index:
    """Return a singleton BM25Index backed by local JSON persistence."""
    settings = get_settings()
    return BM25Index(persist_path=settings.CHROMA_PERSIST_DIR.parent / "bm25.json")


@lru_cache
def get_vector_store_dep() -> BaseVectorStore:
    """Return the configured singleton vector store backend."""
    settings = get_settings()
    emb = EmbeddingService(settings.EMBEDDING_MODEL)
    return get_vector_store(settings=settings, embedding_service=emb)


@lru_cache
def get_guardrails_service() -> GuardrailsService:
    """Return a singleton GuardrailsService."""
    return GuardrailsService(get_settings())


@lru_cache
def get_hybrid_retriever() -> HybridRetriever:
    """Return a singleton HybridRetriever with BM25, vector store, rewriter, and reranker."""
    settings = get_settings()
    return HybridRetriever(
        bm25_index=get_bm25_index(),
        vector_store=get_vector_store_dep(),
        query_rewriter=QueryRewriter(
            openai_api_key=settings.OPENAI_API_KEY,
            model_name=settings.LLM_MODEL,
        ),
        reranker=CrossEncoderReranker(settings.RERANKER_MODEL),
    )


@lru_cache
def get_orchestrator() -> RAGOrchestrator:
    """Return a singleton LangGraph RAGOrchestrator."""
    settings = get_settings()
    return RAGOrchestrator(
        retriever=get_hybrid_retriever(),
        guardrails=get_guardrails_service(),
        generator=AnswerGenerator(
            openai_api_key=settings.OPENAI_API_KEY,
            model_name=settings.LLM_MODEL,
        ),
    )
