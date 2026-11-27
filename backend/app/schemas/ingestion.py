"""Pydantic schemas for document ingestion and chunking."""

from pydantic import BaseModel, Field


class ChunkPayload(BaseModel):
    """Represents a processed document chunk ready for indexing."""

    chunk_index: int
    content: str
    metadata: dict = Field(default_factory=dict)
    pii_redacted: bool = False
    pii_findings: list[str] = Field(default_factory=list)


class IngestionResult(BaseModel):
    """Summary returned after ingesting a document."""

    document_id: str
    filename: str
    file_type: str
    file_size: int
    checksum: str
    access_level: str
    chunk_count: int
    pii_redacted_chunks: int
    processed_path: str
