"""BM25 lexical index with metadata filtering and local persistence."""

import json
from pathlib import Path
import re
from rank_bm25 import BM25Okapi

from app.schemas.retrieval import RetrievedChunk

_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


class BM25Index:
    """In-memory and JSON-persisted BM25Okapi index."""

    def __init__(self, persist_path: Path | None = None) -> None:
        self.persist_path = persist_path
        self._records: list[dict] = []
        self._bm25: BM25Okapi | None = None
        if persist_path and persist_path.exists():
            self.load(persist_path)

    def add_documents(self, chunks: list[dict]) -> None:
        """Add chunk dicts ({chunk_id, content, metadata}) and rebuild the BM25 index."""
        for chunk in chunks:
            self._records.append(
                {
                    "chunk_id": chunk["chunk_id"],
                    "content": chunk["content"],
                    "metadata": chunk.get("metadata", {}),
                }
            )
        self._rebuild()
        if self.persist_path is not None:
            self.save(self.persist_path)

    def delete_by_document_id(self, document_id: str) -> int:
        """Remove all chunks belonging to document_id and rebuild index."""
        before = len(self._records)
        self._records = [
            rec for rec in self._records
            if rec.get("metadata", {}).get("document_id") != document_id
        ]
        removed = before - len(self._records)
        if removed > 0:
            self._rebuild()
            if self.persist_path is not None:
                self.save(self.persist_path)
        return removed

    def _rebuild(self) -> None:
        if not self._records:
            self._bm25 = None
            return
        tokenized_corpus = [_tokenize(rec["content"]) for rec in self._records]
        self._bm25 = BM25Okapi(tokenized_corpus)

    def search(
        self,
        query: str,
        top_k: int = 10,
        access_levels: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        """Return top_k BM25 matches optionally filtered by access_level."""
        if self._bm25 is None or not self._records:
            return []

        tokens = _tokenize(query)
        if not tokens:
            return []

        scores = self._bm25.get_scores(tokens)
        ranked = sorted(
            zip(self._records, scores),
            key=lambda item: float(item[1]),
            reverse=True,
        )

        results: list[RetrievedChunk] = []
        for rec, score in ranked:
            if float(score) <= 0.0:
                continue
            if access_levels is not None:
                level = rec["metadata"].get("access_level", "internal")
                if level not in access_levels:
                    continue
            results.append(
                RetrievedChunk(
                    chunk_id=rec["chunk_id"],
                    content=rec["content"],
                    score=float(score),
                    source="bm25",
                    metadata=rec["metadata"],
                )
            )
            if len(results) >= top_k:
                break
        return results

    def save(self, path: Path) -> None:
        """Persist BM25 corpus records to JSON."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self._records, ensure_ascii=False), encoding="utf-8")

    def load(self, path: Path) -> None:
        """Load BM25 corpus records from JSON and rebuild index."""
        self._records = json.loads(path.read_text(encoding="utf-8"))
        self._rebuild()
