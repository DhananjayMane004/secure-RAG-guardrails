"""End-to-end document ingestion pipeline."""

import hashlib
import json
from pathlib import Path
import uuid
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.models import Document, DocumentChunk
from app.ingestion.chunker import chunk_pages
from app.ingestion.loaders import SUPPORTED_EXTENSIONS, load_document
from app.schemas.ingestion import ChunkPayload, IngestionResult


def compute_sha256(file_path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with file_path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_processed_jsonl(output_path: Path, chunks: list[ChunkPayload]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(chunk.model_dump_json() + "\n")


def ingest_file(
    file_path: Path,
    *,
    access_level: str = "internal",
    db: Session | None = None,
    settings: Settings | None = None,
) -> IngestionResult:
    """Validate, load, PII-scan, chunk, and persist an enterprise document."""
    cfg = settings or get_settings()
    if not file_path.exists() or not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = file_path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file extension '{ext}'.")

    file_size = file_path.stat().st_size
    max_bytes = cfg.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        raise ValueError(f"File exceeds maximum size of {cfg.MAX_UPLOAD_SIZE_MB} MB.")

    doc_id = str(uuid.uuid4())
    checksum = compute_sha256(file_path)
    pages = load_document(file_path)

    chunks = chunk_pages(
        pages,
        chunk_size=cfg.CHUNK_SIZE,
        chunk_overlap=cfg.CHUNK_OVERLAP,
        base_metadata={
            "document_id": doc_id,
            "filename": file_path.name,
            "file_type": ext.lstrip("."),
            "access_level": access_level,
        },
        redact_pii=cfg.ENABLE_PII_REDACTION,
    )

    processed_path = cfg.PROCESSED_DATA_DIR / f"{doc_id}.jsonl"
    _write_processed_jsonl(processed_path, chunks)

    if db is not None:
        doc_record = Document(
            id=doc_id,
            filename=file_path.name,
            file_type=ext.lstrip("."),
            file_size=file_size,
            checksum=checksum,
            access_level=access_level,
            status="processed",
            chunk_count=len(chunks),
        )
        db.add(doc_record)
        for chunk in chunks:
            db.add(
                DocumentChunk(
                    document_id=doc_id,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    metadata_json=json.loads(json.dumps(chunk.metadata)),
                    pii_redacted=chunk.pii_redacted,
                )
            )
        db.commit()

    pii_redacted_count = sum(1 for c in chunks if c.pii_redacted)
    return IngestionResult(
        document_id=doc_id,
        filename=file_path.name,
        file_type=ext.lstrip("."),
        file_size=file_size,
        checksum=checksum,
        access_level=access_level,
        chunk_count=len(chunks),
        pii_redacted_chunks=pii_redacted_count,
        processed_path=str(processed_path),
    )
