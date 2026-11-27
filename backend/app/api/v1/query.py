"""RAG query and SSE streaming endpoints."""

import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_orchestrator
from app.db.session import get_db
from app.orchestration.graph import RAGOrchestrator
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse

router = APIRouter(prefix="/query", tags=["Query"])


@router.post("", response_model=RAGQueryResponse)
def query_rag(
    payload: RAGQueryRequest,
    db: Session = Depends(get_db),
    orchestrator: RAGOrchestrator = Depends(get_orchestrator),
) -> RAGQueryResponse:
    """Execute the full guarded LangGraph RAG pipeline."""
    return orchestrator.run(payload, db=db)


def _sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/stream")
def query_rag_stream(
    payload: RAGQueryRequest,
    db: Session = Depends(get_db),
    orchestrator: RAGOrchestrator = Depends(get_orchestrator),
) -> StreamingResponse:
    """Stream RAG answer tokens and metadata via Server-Sent Events (SSE)."""
    result = orchestrator.run(payload, db=db)

    def event_generator():
        yield _sse_event(
            "metadata",
            {
                "request_id": result.request_id,
                "status": result.status,
                "input_guardrail_action": result.input_guardrail_action,
                "output_guardrail_action": result.output_guardrail_action,
                "rewritten_queries": result.rewritten_queries,
                "citations": [c.model_dump() for c in result.citations],
            },
        )
        words = result.answer.split(" ")
        for idx, word in enumerate(words):
            token = word if idx == 0 else f" {word}"
            yield _sse_event("token", {"token": token})
        yield _sse_event("done", {"request_id": result.request_id})

    return StreamingResponse(event_generator(), media_type="text/event-stream")
