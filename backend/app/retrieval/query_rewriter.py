"""Query rewriting with optional LLM expansion and deterministic fallback."""

import re


class QueryRewriter:
    """Rewrites or expands user queries to improve hybrid recall."""

    def __init__(self, openai_api_key: str = "", model_name: str = "gpt-4o-mini") -> None:
        self.openai_api_key = openai_api_key
        self.model_name = model_name

    def rewrite(self, query: str, use_llm: bool = True) -> list[str]:
        """Return a deduplicated list of queries starting with the normalized original."""
        normalized = self._normalize(query)
        queries = [normalized]

        if use_llm and self.openai_api_key:
            llm_queries = self._llm_expand(normalized)
            for q in llm_queries:
                if q and q not in queries:
                    queries.append(q)
            return queries

        # Deterministic heuristic: split compound clauses on 'and' / '?' for broader recall
        for part in re.split(r"\s+and\s+|\?\s*", normalized, flags=re.IGNORECASE):
            cleaned = part.strip(" ?.")
            if len(cleaned) > 12 and cleaned not in queries:
                queries.append(cleaned)
        return queries

    @staticmethod
    def _normalize(query: str) -> str:
        return re.sub(r"\s+", " ", query).strip()

    def _llm_expand(self, query: str) -> list[str]:
        try:
            from langchain_openai import ChatOpenAI

            llm = ChatOpenAI(
                model=self.model_name,
                api_key=self.openai_api_key,
                temperature=0.0,
            )
            prompt = (
                "Generate 2 concise search-optimized rewrites of the following enterprise "
                "document query. Return one rewrite per line with no numbering.\n\n"
                f"Query: {query}"
            )
            response = llm.invoke(prompt)
            lines = [line.strip("-• 1234567890.") for line in str(response.content).splitlines()]
            return [line for line in lines if line][:2]
        except Exception:
            return []
