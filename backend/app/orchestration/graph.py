"""LangGraph stateful RAG workflow with input/output guardrails and conditional routing."""

import uuid
from sqlalchemy.orm import Session

from app.guardrails.service import GuardrailsService
from app.orchestration.generator import AnswerGenerator
from app.orchestration.state import RAGState
from app.retrieval.hybrid import HybridRetriever
from app.schemas.rag import Citation, RAGQueryRequest, RAGQueryResponse
from app.schemas.retrieval import RetrievalRequest, RetrievedChunk


def _build_citations(chunks: list[RetrievedChunk]) -> list[Citation]:
    return [
        Citation(
            chunk_id=c.chunk_id,
            document_id=str(c.metadata.get("document_id", "")),
            filename=str(c.metadata.get("filename", "")),
            page_number=int(c.metadata.get("page_number", 1)),
            score=round(c.score, 4),
            snippet=c.content[:240],
        )
        for c in chunks
    ]


class RAGOrchestrator:
    """Orchestrates Guardrails -> Hybrid Retrieval -> Generation -> Output Guardrails."""

    def __init__(
        self,
        retriever: HybridRetriever,
        guardrails: GuardrailsService,
        generator: AnswerGenerator,
    ) -> None:
        self.retriever = retriever
        self.guardrails = guardrails
        self.generator = generator

    def run(
        self,
        request: RAGQueryRequest,
        *,
        db: Session | None = None,
        request_id: str | None = None,
    ) -> RAGQueryResponse:
        """Execute the LangGraph RAG workflow for a user query."""
        req_id = request_id or str(uuid.uuid4())
        initial_state: RAGState = {
            "request_id": req_id,
            "query": request.query,
            "access_levels": request.access_levels,
            "top_k": request.top_k,
            "use_query_rewrite": request.use_query_rewrite,
            "use_reranker": request.use_reranker,
        }

        final_state = self._execute_graph(initial_state, db=db)

        chunks = final_state.get("retrieved_chunks", [])
        return RAGQueryResponse(
            request_id=req_id,
            query=final_state.get("sanitized_query") or request.query,
            answer=final_state.get("final_answer", ""),
            status=final_state.get("status", "completed"),  # type: ignore[arg-type]
            citations=_build_citations(chunks) if final_state.get("status") == "completed" else [],
            rewritten_queries=final_state.get("rewritten_queries", []),
            input_guardrail_action=final_state.get("input_action", "allowed"),  # type: ignore[arg-type]
            output_guardrail_action=final_state.get("output_action", "allowed"),  # type: ignore[arg-type]
        )

    def _execute_graph(self, initial_state: RAGState, *, db: Session | None) -> RAGState:
        def input_guard_node(state: RAGState) -> RAGState:
            res = self.guardrails.validate_input(
                state["query"], request_id=state["request_id"], db=db
            )
            if not res.passed:
                return {
                    **state,
                    "input_passed": False,
                    "input_action": res.action,
                    "status": "blocked",
                    "final_answer": "Request blocked by security guardrails.",
                    "output_action": "allowed",
                }
            return {
                **state,
                "input_passed": True,
                "input_action": res.action,
                "sanitized_query": res.sanitized_text,
            }

        def retrieve_node(state: RAGState) -> RAGState:
            ret = self.retriever.retrieve(
                RetrievalRequest(
                    query=state["sanitized_query"],
                    top_k=state["top_k"],
                    access_levels=state.get("access_levels"),
                    use_query_rewrite=state.get("use_query_rewrite", True),
                    use_reranker=state.get("use_reranker", True),
                )
            )
            if not ret.chunks:
                return {
                    **state,
                    "rewritten_queries": ret.rewritten_queries,
                    "retrieved_chunks": [],
                    "status": "no_context",
                    "final_answer": "No relevant documents matched your query and access level.",
                    "output_action": "allowed",
                }
            return {
                **state,
                "rewritten_queries": ret.rewritten_queries,
                "retrieved_chunks": ret.chunks,
            }

        def generate_node(state: RAGState) -> RAGState:
            raw_answer = self.generator.generate(
                state["sanitized_query"], state["retrieved_chunks"]
            )
            return {**state, "raw_answer": raw_answer}

        def output_guard_node(state: RAGState) -> RAGState:
            contexts = [c.content for c in state["retrieved_chunks"]]
            res = self.guardrails.validate_output(
                state["raw_answer"], contexts, request_id=state["request_id"], db=db
            )
            if not res.passed:
                return {
                    **state,
                    "output_passed": False,
                    "output_action": res.action,
                    "status": "blocked",
                    "final_answer": "Response blocked due to output safety/hallucination policy.",
                }
            return {
                **state,
                "output_passed": True,
                "output_action": res.action,
                "status": "completed",
                "final_answer": res.sanitized_text,
            }

        try:
            from langgraph.graph import END, StateGraph

            graph = StateGraph(RAGState)
            graph.add_node("input_guard", input_guard_node)
            graph.add_node("retrieve", retrieve_node)
            graph.add_node("generate", generate_node)
            graph.add_node("output_guard", output_guard_node)

            graph.set_entry_point("input_guard")
            graph.add_conditional_edges(
                "input_guard",
                lambda s: "continue" if s.get("input_passed") else "stop",
                {"continue": "retrieve", "stop": END},
            )
            graph.add_conditional_edges(
                "retrieve",
                lambda s: "continue" if s.get("retrieved_chunks") else "stop",
                {"continue": "generate", "stop": END},
            )
            graph.add_edge("generate", "output_guard")
            graph.add_edge("output_guard", END)

            compiled = graph.compile()
            return compiled.invoke(initial_state)
        except ImportError:
            state = input_guard_node(initial_state)
            if not state.get("input_passed"):
                return state
            state = retrieve_node(state)
            if not state.get("retrieved_chunks"):
                return state
            state = generate_node(state)
            return output_guard_node(state)
