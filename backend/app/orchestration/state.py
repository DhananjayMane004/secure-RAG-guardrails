"""LangGraph state definition for the RAG orchestration pipeline."""

from typing import TypedDict

from app.schemas.retrieval import RetrievedChunk


class RAGState(TypedDict, total=False):
    """Shared state passed across LangGraph nodes."""

    request_id: str
    query: str
    sanitized_query: str
    access_levels: list[str] | None
    top_k: int
    use_query_rewrite: bool
    use_reranker: bool

    input_passed: bool
    input_action: str

    rewritten_queries: list[str]
    retrieved_chunks: list[RetrievedChunk]

    raw_answer: str
    final_answer: str
    output_passed: bool
    output_action: str

    status: str
    error_reason: str
