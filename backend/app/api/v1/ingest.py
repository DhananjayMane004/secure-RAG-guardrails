"""Document ingestion API endpoint."""

import json
from pathlib import Path
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_bm25_index, get_vector_store_dep
from app.core.config import get_settings
from app.db.session import get_db
from app.ingestion.loaders import SUPPORTED_EXTENSIONS
from app.ingestion.pipeline import ingest_file
from app.retrieval.bm25_store import BM25Index
from app.retrieval.vector_store import BaseVectorStore
from app.schemas.ingestion import IngestionResult

router = APIRouter(prefix="/ingest", tags=["Ingestion"])


def _load_chunks_for_indexing(processed_path: Path, document_id: str) -> list[dict]:
    records: list[dict] = []
    with processed_path.open("r", encoding="utf-8") as f:
        for line in f:
            item = json.loads(line)
            records.append(
                {
                    "chunk_id": f"{document_id}:{item['chunk_index']}",
                    "content": item["content"],
                    "metadata": item["metadata"],
                }
            )
    return records


@router.post("", response_model=IngestionResult)
async def ingest_document(
    file: UploadFile = File(...),
    access_level: str = Form(default="internal"),
    db: Session = Depends(get_db),
    bm25_index: BM25Index = Depends(get_bm25_index),
    vector_store: BaseVectorStore = Depends(get_vector_store_dep),
) -> IngestionResult:
    """Upload, validate, PII-scan, chunk, and index an enterprise document."""
    settings = get_settings()
    filename = Path(file.filename or "uploaded.txt").name
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension '{ext}'. Supported: {sorted(SUPPORTED_EXTENSIONS)}",
        )

    settings.RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    raw_path = settings.RAW_DATA_DIR / f"{uuid.uuid4()}_{filename}"
    content = await file.read()
    raw_path.write_bytes(content)

    try:
        result = ingest_file(
            raw_path,
            access_level=access_level,
            db=db,
            settings=settings,
        )
    except ValueError as exc:
        raw_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    index_records = _load_chunks_for_indexing(Path(result.processed_path), result.document_id)
    if index_records:
        bm25_index.add_documents(index_records)
        vector_store.add_documents(index_records)

    return result
