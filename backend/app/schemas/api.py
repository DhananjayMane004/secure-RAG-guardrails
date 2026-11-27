"""Pydantic schemas for document management and guardrail audit APIs."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict


class DocumentSummary(BaseModel):
    """Serialized representation of an ingested document."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    file_type: str
    file_size: int
    access_level: str
    status: str
    chunk_count: int
    created_at: datetime


class DocumentListResponse(BaseModel):
    """Response payload for listing documents."""

    documents: list[DocumentSummary]
    total: int


class DeleteDocumentResponse(BaseModel):
    """Response payload after deleting a document."""

    deleted: bool
    document_id: str


class GuardrailAuditItem(BaseModel):
    """Serialized guardrail audit log entry."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    request_id: str
    stage: str
    guardrail_type: str
    action_taken: str
    details: dict
    created_at: datetime


class GuardrailAuditResponse(BaseModel):
    """Response payload for guardrail audit logs."""

    logs: list[GuardrailAuditItem]
    total: int
