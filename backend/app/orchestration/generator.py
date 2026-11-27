"""Grounded answer generator using ChatOpenAI with extractive fallback."""

from app.schemas.retrieval import RetrievedChunk

_SYSTEM_PROMPT = (
    "You are a secure enterprise document assistant. Answer the user's question "
    "using ONLY the provided context snippets. Cite source filenames when possible. "
    "If the context does not contain the answer, state that clearly."
)


class AnswerGenerator:
    """Generates answers grounded in retrieved document chunks."""

    def __init__(self, openai_api_key: str = "", model_name: str = "gpt-4o-mini") -> None:
        self.openai_api_key = openai_api_key
        self.model_name = model_name

    def generate(self, query: str, chunks: list[RetrievedChunk]) -> str:
        """Generate an answer from query and retrieved chunks."""
        if not chunks:
            return "No relevant enterprise context was found to answer your question."

        if self.openai_api_key:
            llm_answer = self._generate_with_llm(query, chunks)
            if llm_answer:
                return llm_answer

        # Deterministic extractive fallback when no LLM API key is configured
        top_snippets = [
            f"[{c.metadata.get('filename', 'document')} p.{c.metadata.get('page_number', 1)}] {c.content}"
            for c in chunks[:3]
        ]
        return "Based on the retrieved enterprise documents:\n" + "\n".join(top_snippets)

    def _generate_with_llm(self, query: str, chunks: list[RetrievedChunk]) -> str:
        try:
            from langchain_core.messages import HumanMessage, SystemMessage
            from langchain_openai import ChatOpenAI

            context_block = "\n\n".join(
                f"Source ({c.metadata.get('filename', 'doc')} p.{c.metadata.get('page_number', 1)}):\n{c.content}"
                for c in chunks
            )
            llm = ChatOpenAI(
                model=self.model_name,
                api_key=self.openai_api_key,
                temperature=0.0,
            )
            response = llm.invoke(
                [
                    SystemMessage(content=_SYSTEM_PROMPT),
                    HumanMessage(content=f"Context:\n{context_block}\n\nQuestion: {query}"),
                ]
            )
            return str(response.content).strip()
        except Exception:
            return ""
