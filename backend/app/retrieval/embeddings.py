"""Sentence Transformers embedding wrapper with lazy model initialization."""

from typing import Sequence


class EmbeddingService:
    """Lazy-loading wrapper around SentenceTransformer embeddings."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self._model = None

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Generate normalized dense embeddings for a batch of texts."""
        if not texts:
            return []
        model = self._get_model()
        vectors = model.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)
        return [vec.tolist() for vec in vectors]

    def embed_query(self, query: str) -> list[float]:
        """Generate a normalized dense embedding for a single query."""
        return self.embed_documents([query])[0]
