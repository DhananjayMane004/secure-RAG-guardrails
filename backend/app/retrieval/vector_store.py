"""Vector store abstractions for ChromaDB and FAISS backends."""

from abc import ABC, abstractmethod
import json
from pathlib import Path

from app.core.config import Settings, get_settings
from app.retrieval.embeddings import EmbeddingService
from app.schemas.retrieval import RetrievedChunk


class BaseVectorStore(ABC):
    """Abstract interface for dense vector storage and similarity search."""

    @abstractmethod
    def add_documents(self, chunks: list[dict]) -> None:
        """Index chunk dicts ({chunk_id, content, metadata})."""

    @abstractmethod
    def search(
        self,
        query: str,
        top_k: int = 10,
        access_levels: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        """Return top_k semantically similar chunks."""

    @abstractmethod
    def delete_by_document_id(self, document_id: str) -> None:
        """Remove all vectors belonging to document_id."""


class ChromaVectorStore(BaseVectorStore):
    """Persistent ChromaDB vector store with metadata filtering."""

    def __init__(
        self,
        persist_dir: Path,
        embedding_service: EmbeddingService,
        collection_name: str = "enterprise_rag",
    ) -> None:
        import chromadb

        persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(persist_dir))
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self._embeddings = embedding_service

    def add_documents(self, chunks: list[dict]) -> None:
        if not chunks:
            return
        ids = [c["chunk_id"] for c in chunks]
        docs = [c["content"] for c in chunks]
        metadatas = [c.get("metadata", {}) for c in chunks]
        vectors = self._embeddings.embed_documents(docs)
        self._collection.upsert(
            ids=ids,
            documents=docs,
            metadatas=metadatas,
            embeddings=vectors,
        )

    def delete_by_document_id(self, document_id: str) -> None:
        self._collection.delete(where={"document_id": document_id})

    def search(
        self,
        query: str,
        top_k: int = 10,
        access_levels: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        count = self._collection.count()
        if count == 0:
            return []
        query_vec = self._embeddings.embed_query(query)
        where_filter = {"access_level": {"$in": access_levels}} if access_levels else None
        res = self._collection.query(
            query_embeddings=[query_vec],
            n_results=min(top_k, count),
            where=where_filter,
        )
        ids = (res.get("ids") or [[]])[0]
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        distances = (res.get("distances") or [[]])[0]

        results: list[RetrievedChunk] = []
        for cid, doc, meta, dist in zip(ids, docs, metas, distances):
            similarity = max(0.0, 1.0 - float(dist))
            results.append(
                RetrievedChunk(
                    chunk_id=cid,
                    content=doc,
                    score=similarity,
                    source="vector",
                    metadata=meta or {},
                )
            )
        return results


class FAISSVectorStore(BaseVectorStore):
    """Local FAISS IndexFlatIP store with JSON metadata sidecar."""

    def __init__(self, index_dir: Path, embedding_service: EmbeddingService) -> None:
        self.index_dir = index_dir
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self._index_path = self.index_dir / "index.faiss"
        self._meta_path = self.index_dir / "metadata.json"
        self._embeddings = embedding_service
        self._records: list[dict] = []
        self._index = None
        self._load_if_exists()

    def _load_if_exists(self) -> None:
        import faiss

        if self._index_path.exists() and self._meta_path.exists():
            self._index = faiss.read_index(str(self._index_path))
            self._records = json.loads(self._meta_path.read_text(encoding="utf-8"))

    def add_documents(self, chunks: list[dict]) -> None:
        import faiss
        import numpy as np

        if not chunks:
            return
        docs = [c["content"] for c in chunks]
        vectors = np.array(self._embeddings.embed_documents(docs), dtype="float32")
        if self._index is None:
            self._index = faiss.IndexFlatIP(vectors.shape[1])
        self._index.add(vectors)
        self._records.extend(
            {
                "chunk_id": c["chunk_id"],
                "content": c["content"],
                "metadata": c.get("metadata", {}),
            }
            for c in chunks
        )
        faiss.write_index(self._index, str(self._index_path))
        self._meta_path.write_text(
            json.dumps(self._records, ensure_ascii=False), encoding="utf-8"
        )

    def delete_by_document_id(self, document_id: str) -> None:
        import faiss
        import numpy as np

        remaining = [
            rec for rec in self._records
            if rec.get("metadata", {}).get("document_id") != document_id
        ]
        if len(remaining) == len(self._records):
            return
        self._records = remaining
        if not remaining:
            self._index = None
            self._index_path.unlink(missing_ok=True)
            self._meta_path.unlink(missing_ok=True)
            return
        vectors = np.array(
            self._embeddings.embed_documents([r["content"] for r in remaining]),
            dtype="float32",
        )
        self._index = faiss.IndexFlatIP(vectors.shape[1])
        self._index.add(vectors)
        faiss.write_index(self._index, str(self._index_path))
        self._meta_path.write_text(
            json.dumps(self._records, ensure_ascii=False), encoding="utf-8"
        )

    def search(
        self,
        query: str,
        top_k: int = 10,
        access_levels: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        import numpy as np

        if self._index is None or not self._records:
            return []
        query_vec = np.array([self._embeddings.embed_query(query)], dtype="float32")
        fetch_k = min(len(self._records), top_k * 3 if access_levels else top_k)
        scores, indices = self._index.search(query_vec, fetch_k)

        results: list[RetrievedChunk] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self._records):
                continue
            rec = self._records[idx]
            if access_levels is not None:
                if rec["metadata"].get("access_level", "internal") not in access_levels:
                    continue
            results.append(
                RetrievedChunk(
                    chunk_id=rec["chunk_id"],
                    content=rec["content"],
                    score=float(score),
                    source="vector",
                    metadata=rec["metadata"],
                )
            )
            if len(results) >= top_k:
                break
        return results


def get_vector_store(
    settings: Settings | None = None,
    embedding_service: EmbeddingService | None = None,
) -> BaseVectorStore:
    """Instantiate the configured vector store backend."""
    cfg = settings or get_settings()
    emb = embedding_service or EmbeddingService(cfg.EMBEDDING_MODEL)
    backend = cfg.VECTOR_STORE_BACKEND.lower()

    if backend == "chromadb":
        return ChromaVectorStore(cfg.CHROMA_PERSIST_DIR, emb)
    if backend == "faiss":
        return FAISSVectorStore(cfg.FAISS_INDEX_DIR, emb)
    raise ValueError(f"Unsupported VECTOR_STORE_BACKEND: {cfg.VECTOR_STORE_BACKEND}")
