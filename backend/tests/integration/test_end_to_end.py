"""End-to-end integration test covering ingestion, guarded RAG, streaming, audit, and RAGAS."""

from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_bm25_index, get_orchestrator, get_vector_store_dep
from app.core.config import Settings
from app.db.session import Base, get_db
from app.guardrails.service import GuardrailsService
from app.main import create_app
from app.orchestration.generator import AnswerGenerator
from app.orchestration.graph import RAGOrchestrator
from app.retrieval.bm25_store import BM25Index
from app.retrieval.hybrid import HybridRetriever
from app.retrieval.vector_store import BaseVectorStore
from app.schemas.retrieval import RetrievedChunk


class _InMemoryVectorStore(BaseVectorStore):
    def __init__(self) -> None:
        self._docs: list[dict] = []

    def add_documents(self, chunks: list[dict]) -> None:
        self._docs.extend(chunks)

    def delete_by_document_id(self, document_id: str) -> None:
        self._docs = [
            d for d in self._docs if d["metadata"].get("document_id") != document_id
        ]

    def search(
        self,
        query: str,
        top_k: int = 10,
        access_levels: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        hits = []
        for item in self._docs:
            if access_levels and item["metadata"].get("access_level") not in access_levels:
                continue
            hits.append(
                RetrievedChunk(
                    chunk_id=item["chunk_id"],
                    content=item["content"],
                    score=0.92,
                    source="vector",
                    metadata=item["metadata"],
                )
            )
        return hits[:top_k]


def test_full_enterprise_rag_lifecycle(tmp_path: Path):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    bm25 = BM25Index(persist_path=tmp_path / "bm25.json")
    vector_store = _InMemoryVectorStore()
    orchestrator = RAGOrchestrator(
        retriever=HybridRetriever(bm25_index=bm25, vector_store=vector_store),
        guardrails=GuardrailsService(Settings()),
        generator=AnswerGenerator(),
    )

    app = create_app()

    def override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_bm25_index] = lambda: bm25
    app.dependency_overrides[get_vector_store_dep] = lambda: vector_store
    app.dependency_overrides[get_orchestrator] = lambda: orchestrator

    client = TestClient(app)

    # 1. Ingest document containing PII
    ingest_res = client.post(
        "/api/v1/ingest",
        files={
            "file": (
                "security_handbook.md",
                b"# Access Control\nRotate keys every 90 days. Contact sec@company.com.",
                "text/markdown",
            )
        },
        data={"access_level": "internal"},
    )
    assert ingest_res.status_code == 200
    assert ingest_res.json()["pii_redacted_chunks"] == 1

    # 2. Stream guarded RAG response
    stream_res = client.post(
        "/api/v1/query/stream",
        json={"query": "How often should keys be rotated?", "access_levels": ["internal"]},
    )
    assert stream_res.status_code == 200
    assert "event: metadata" in stream_res.text
    assert "event: token" in stream_res.text
    assert "event: done" in stream_res.text

    # 3. Run RAGAS evaluation
    eval_res = client.post(
        "/api/v1/evaluate",
        json={
            "dataset_name": "integration_suite",
            "samples": [
                {
                    "question": "How often should keys be rotated?",
                    "ground_truth": "Rotate keys every 90 days.",
                }
            ],
        },
    )
    assert eval_res.status_code == 200
    assert eval_res.json()["dataset_name"] == "integration_suite"

    runs_res = client.get("/api/v1/evaluate")
    assert runs_res.status_code == 200
    assert runs_res.json()["total"] == 1
