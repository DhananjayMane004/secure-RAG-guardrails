"""Document management endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.models import Document
from app.db.session import get_db
from app.schemas.api import DeleteDocumentResponse, DocumentListResponse, DocumentSummary

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("", response_model=DocumentListResponse)
def list_documents(
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    """List ingested enterprise documents ordered by most recent."""
    total = db.query(Document).count()
    rows = (
        db.query(Document)
        .order_by(Document.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return DocumentListResponse(
        documents=[DocumentSummary.model_validate(r) for r in rows],
        total=total,
    )


@router.delete("/{document_id}", response_model=DeleteDocumentResponse)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
) -> DeleteDocumentResponse:
    """Delete an ingested document and its associated chunks."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    db.delete(doc)
    db.commit()
    return DeleteDocumentResponse(deleted=True, document_id=document_id)
