"""Multi-format document loaders using a uniform extension dispatch table."""

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable


@dataclass
class LoadedPage:
    """Normalized representation of a loaded document page or section."""

    text: str
    page_number: int = 1
    extra_metadata: dict = field(default_factory=dict)


def _load_text(file_path: Path) -> list[LoadedPage]:
    content = file_path.read_text(encoding="utf-8", errors="replace").strip()
    return [LoadedPage(text=content, page_number=1)] if content else []


def _load_csv(file_path: Path) -> list[LoadedPage]:
    rows: list[str] = []
    with file_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=1):
            formatted = "; ".join(f"{k}: {v}" for k, v in row.items() if v is not None)
            if formatted:
                rows.append(f"Row {idx}: {formatted}")
    content = "\n".join(rows).strip()
    return [LoadedPage(text=content, page_number=1)] if content else []


def _load_pdf(file_path: Path) -> list[LoadedPage]:
    from pypdf import PdfReader

    reader = PdfReader(str(file_path))
    pages: list[LoadedPage] = []
    for page_num, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(LoadedPage(text=text, page_number=page_num))
    return pages


def _load_docx(file_path: Path) -> list[LoadedPage]:
    from docx import Document as DocxDocument

    doc = DocxDocument(str(file_path))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    content = "\n\n".join(paragraphs).strip()
    return [LoadedPage(text=content, page_number=1)] if content else []


_LOADER_MAP: dict[str, Callable[[Path], list[LoadedPage]]] = {
    ".txt": _load_text,
    ".md": _load_text,
    ".csv": _load_csv,
    ".pdf": _load_pdf,
    ".docx": _load_docx,
}

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset(_LOADER_MAP.keys())


def load_document(file_path: Path) -> list[LoadedPage]:
    """Load a supported document into normalized LoadedPage objects."""
    ext = file_path.suffix.lower()
    loader = _LOADER_MAP.get(ext)
    if loader is None:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Unsupported file extension '{ext}'. Supported: {supported}")
    return loader(file_path)
