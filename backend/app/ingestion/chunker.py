"""Document chunking utilities with LangChain splitter and pure-Python fallback."""

from app.ingestion.loaders import LoadedPage
from app.ingestion.pii_prescan import scan_and_redact_pii
from app.schemas.ingestion import ChunkPayload


def _split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split text recursively via LangChain if available, else sliding-window fallback."""
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        return [c.strip() for c in splitter.split_text(text) if c.strip()]
    except ImportError:
        step = max(1, chunk_size - chunk_overlap)
        chunks: list[str] = []
        for start in range(0, len(text), step):
            segment = text[start : start + chunk_size].strip()
            if segment:
                chunks.append(segment)
            if start + chunk_size >= len(text):
                break
        return chunks


def chunk_pages(
    pages: list[LoadedPage],
    *,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
    base_metadata: dict | None = None,
    redact_pii: bool = True,
) -> list[ChunkPayload]:
    """Chunk loaded pages into metadata-enriched ChunkPayload objects."""
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    shared_meta = base_metadata or {}
    results: list[ChunkPayload] = []
    chunk_idx = 0

    for page in pages:
        raw_chunks = _split_text(page.text, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        for raw_chunk in raw_chunks:
            if redact_pii:
                content, findings = scan_and_redact_pii(raw_chunk)
            else:
                content, findings = raw_chunk, []

            metadata = {
                **shared_meta,
                **page.extra_metadata,
                "page_number": page.page_number,
                "chunk_index": chunk_idx,
            }
            results.append(
                ChunkPayload(
                    chunk_index=chunk_idx,
                    content=content,
                    metadata=metadata,
                    pii_redacted=bool(findings),
                    pii_findings=findings,
                )
            )
            chunk_idx += 1

    return results
