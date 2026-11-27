"""Cross-encoder reranker for high-precision context selection."""

from app.schemas.retrieval import RetrievedChunk


class CrossEncoderReranker:
    """Lazy-loading Sentence Transformers Cross-Encoder reranker."""

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2") -> None:
        self.model_name = model_name
        self._model = None

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(self.model_name)
        return self._model

    def rerank(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        top_k: int = 5,
    ) -> list[RetrievedChunk]:
        """Re-score candidate chunks against query and return top_k sorted results."""
        if not chunks:
            return []

        model = self._get_model()
        pairs = [(query, chunk.content) for chunk in chunks]
        scores = model.predict(pairs)

        reranked = [
            chunk.model_copy(update={"score": float(score), "source": "reranked"})
            for chunk, score in zip(chunks, scores)
        ]
        reranked.sort(key=lambda c: c.score, reverse=True)
        return reranked[:top_k]
