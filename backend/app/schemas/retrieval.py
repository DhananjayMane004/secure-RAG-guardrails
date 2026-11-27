"""Pydantic schemas for hybrid retrieval, query rewriting, and reranking."""

from pydantic import BaseModel, Field


class RetrievedChunk(BaseModel):
    """Represents a retrieved and optionally reranked document chunk."""

    chunk_id: str
    content: str
    score: float
    source: str = "hybrid"  # bm25 | vector | hybrid | reranked
    metadata: dict = Field(default_factory=dict)


class RetrievalRequest(BaseModel):
    """Input parameters for hybrid retrieval."""

    query: str = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=50)
    access_levels: list[str] | None = None
    use_query_rewrite: bool = True
    use_reranker: bool = True


class RetrievalResponse(BaseModel):
    """Output payload from the hybrid retrieval pipeline."""

    original_query: str
    rewritten_queries: list[str]
    chunks: list[RetrievedChunk]
