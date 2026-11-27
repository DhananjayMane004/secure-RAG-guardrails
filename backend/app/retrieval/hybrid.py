"""Hybrid retrieval combining BM25, dense vector search, RRF fusion, and reranking."""

from app.retrieval.bm25_store import BM25Index
from app.retrieval.query_rewriter import QueryRewriter
from app.retrieval.reranker import CrossEncoderReranker
from app.retrieval.vector_store import BaseVectorStore
from app.schemas.retrieval import RetrievalRequest, RetrievalResponse, RetrievedChunk


def reciprocal_rank_fusion(
    ranked_lists: list[list[RetrievedChunk]],
    k: int = 60,
) -> list[RetrievedChunk]:
    """Fuse multiple ranked chunk lists using Reciprocal Rank Fusion (RRF)."""
    fused_scores: dict[str, float] = {}
    chunk_by_id: dict[str, RetrievedChunk] = {}

    for results in ranked_lists:
        for rank, chunk in enumerate(results, start=1):
            fused_scores[chunk.chunk_id] = fused_scores.get(chunk.chunk_id, 0.0) + 1.0 / (k + rank)
            if chunk.chunk_id not in chunk_by_id:
                chunk_by_id[chunk.chunk_id] = chunk

    fused = [
        chunk_by_id[cid].model_copy(update={"score": score, "source": "hybrid"})
        for cid, score in fused_scores.items()
    ]
    fused.sort(key=lambda c: c.score, reverse=True)
    return fused


class HybridRetriever:
    """Coordinates query rewriting, BM25 + vector search, RRF, and reranking."""

    def __init__(
        self,
        bm25_index: BM25Index,
        vector_store: BaseVectorStore,
        query_rewriter: QueryRewriter | None = None,
        reranker: CrossEncoderReranker | None = None,
    ) -> None:
        self.bm25_index = bm25_index
        self.vector_store = vector_store
        self.query_rewriter = query_rewriter or QueryRewriter()
        self.reranker = reranker

    def retrieve(self, request: RetrievalRequest) -> RetrievalResponse:
        """Execute hybrid retrieval for a RetrievalRequest."""
        queries = (
            self.query_rewriter.rewrite(request.query)
            if request.use_query_rewrite
            else [request.query.strip()]
        )

        candidate_k = max(request.top_k * 3, 10)
        ranked_lists: list[list[RetrievedChunk]] = []
        for q in queries:
            ranked_lists.append(
                self.bm25_index.search(q, top_k=candidate_k, access_levels=request.access_levels)
            )
            ranked_lists.append(
                self.vector_store.search(q, top_k=candidate_k, access_levels=request.access_levels)
            )

        fused = reciprocal_rank_fusion(ranked_lists)
        candidates = fused[:candidate_k]

        if request.use_reranker and self.reranker is not None and candidates:
            final_chunks = self.reranker.rerank(queries[0], candidates, top_k=request.top_k)
        else:
            final_chunks = candidates[: request.top_k]

        return RetrievalResponse(
            original_query=request.query,
            rewritten_queries=queries,
            chunks=final_chunks,
        )
