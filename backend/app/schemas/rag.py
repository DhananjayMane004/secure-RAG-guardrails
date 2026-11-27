"""Pydantic schemas for end-to-end RAG query orchestration."""

from typing import Literal
from pydantic import BaseModel, Field

from app.schemas.guardrails import GuardrailAction


class Citation(BaseModel):
    """Source citation attached to a RAG answer."""

    chunk_id: str
    document_id: str = ""
    filename: str = ""
    page_number: int = 1
    score: float = 0.0
    snippet: str = ""


class RAGQueryRequest(BaseModel):
    """Incoming user query request for the RAG pipeline."""

    query: str = Field(..., min_length=1, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=20)
    access_levels: list[str] | None = None
    use_query_rewrite: bool = True
    use_reranker: bool = True


class RAGQueryResponse(BaseModel):
    """Final orchestrated response with citations and guardrail status."""

    request_id: str
    query: str
    answer: str
    status: Literal["completed", "blocked", "no_context"]
    citations: list[Citation] = Field(default_factory=list)
    rewritten_queries: list[str] = Field(default_factory=list)
    input_guardrail_action: GuardrailAction = "allowed"
    output_guardrail_action: GuardrailAction = "allowed"
