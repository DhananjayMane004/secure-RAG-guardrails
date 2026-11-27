"""Unit tests for BM25, RRF fusion, query rewriting, and hybrid retrieval."""

from pathlib import Path

from app.retrieval.bm25_store import BM25Index
from app.retrieval.hybrid import HybridRetriever, reciprocal_rank_fusion
from app.retrieval.query_rewriter import QueryRewriter
from app.retrieval.vector_store import BaseVectorStore
from app.schemas.retrieval import RetrievalRequest, RetrievedChunk


class _FakeVectorStore(BaseVectorStore):
    def __init__(self, chunks: list[dict]) -> None:
        self._chunks = chunks

    def add_documents(self, chunks: list[dict]) -> None:
        self._chunks.extend(chunks)

    def delete_by_document_id(self, document_id: str) -> None:
        self._chunks = [
            c for c in self._chunks if c["metadata"].get("document_id") != document_id
        ]

    def search(
        self,
        query: str,
        top_k: int = 10,
        access_levels: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        results = []
        for idx, c in enumerate(self._chunks):
            if access_levels and c["metadata"].get("access_level") not in access_levels:
                continue
            results.append(
                RetrievedChunk(
                    chunk_id=c["chunk_id"],
                    content=c["content"],
                    score=1.0 / (idx + 1),
                    source="vector",
                    metadata=c["metadata"],
                )
            )
        return results[:top_k]


class _FakeReranker:
    def rerank(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        top_k: int = 5,
    ) -> list[RetrievedChunk]:
        return [
            c.model_copy(update={"source": "reranked"})
            for c in sorted(chunks, key=lambda x: len(x.content), reverse=True)[:top_k]
        ]


def test_bm25_search_and_access_level_filter(tmp_path: Path):
    index = BM25Index(persist_path=tmp_path / "bm25.json")
    index.add_documents(
        [
            {
                "chunk_id": "c1",
                "content": "Enterprise key rotation policy requires 90 day rotation.",
                "metadata": {"access_level": "internal"},
            },
            {
                "chunk_id": "c2",
                "content": "Executive key rotation exception approval process.",
                "metadata": {"access_level": "restricted"},
            },
        ]
    )

    internal_hits = index.search("key rotation", top_k=5, access_levels=["internal"])
    assert [h.chunk_id for h in internal_hits] == ["c1"]


def test_reciprocal_rank_fusion_combines_scores():
    list_a = [
        RetrievedChunk(chunk_id="c1", content="alpha", score=0.9, source="bm25"),
        RetrievedChunk(chunk_id="c2", content="beta", score=0.5, source="bm25"),
    ]
    list_b = [
        RetrievedChunk(chunk_id="c2", content="beta", score=0.95, source="vector"),
    ]
    fused = reciprocal_rank_fusion([list_a, list_b])
    assert fused[0].chunk_id == "c2"
    assert fused[0].source == "hybrid"


def test_query_rewriter_heuristic_splits_compound_query():
    rewriter = QueryRewriter(openai_api_key="")
    queries = rewriter.rewrite("What is the key rotation policy and how are incidents reported?")
    assert len(queries) >= 2


def test_hybrid_retriever_end_to_end():
    docs = [
        {
            "chunk_id": "c1",
            "content": "Rotate API keys every 90 days.",
            "metadata": {"access_level": "internal"},
        },
        {
            "chunk_id": "c2",
            "content": "Incident response team handles security escalations within 15 minutes.",
            "metadata": {"access_level": "internal"},
        },
    ]
    bm25 = BM25Index()
    bm25.add_documents(docs)
    retriever = HybridRetriever(
        bm25_index=bm25,
        vector_store=_FakeVectorStore(docs),
        query_rewriter=QueryRewriter(),
        reranker=_FakeReranker(),
    )

    response = retriever.retrieve(
        RetrievalRequest(query="API keys rotation", top_k=2, access_levels=["internal"])
    )
    assert len(response.chunks) == 2
    assert all(c.source == "reranked" for c in response.chunks)
