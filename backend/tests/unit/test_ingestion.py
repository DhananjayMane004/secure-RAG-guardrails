"""Unit tests for document ingestion, PII pre-scan, and chunking."""

from pathlib import Path
import pytest

from app.core.config import Settings
from app.ingestion.chunker import chunk_pages
from app.ingestion.loaders import load_document
from app.ingestion.pii_prescan import scan_and_redact_pii
from app.ingestion.pipeline import ingest_file


def test_scan_and_redact_pii_detects_email_and_ssn():
    text = "Contact alice@example.com or use SSN 123-45-6789."
    cleaned, findings = scan_and_redact_pii(text)
    assert "[REDACTED_EMAIL]" in cleaned
    assert "[REDACTED_SSN]" in cleaned
    assert set(findings) == {"EMAIL", "SSN"}


def test_load_and_chunk_markdown(tmp_path: Path):
    md_file = tmp_path / "policy.md"
    md_file.write_text("# Security Policy\n\nAll employees must rotate keys.", encoding="utf-8")

    pages = load_document(md_file)
    assert len(pages) == 1

    chunks = chunk_pages(pages, chunk_size=40, chunk_overlap=10, redact_pii=False)
    assert len(chunks) >= 1
    assert chunks[0].metadata["page_number"] == 1


def test_load_csv(tmp_path: Path):
    csv_file = tmp_path / "users.csv"
    csv_file.write_text("name,role\nAlice,Admin\nBob,Viewer\n", encoding="utf-8")

    pages = load_document(csv_file)
    assert len(pages) == 1
    assert "Alice" in pages[0].text
    assert "Admin" in pages[0].text


def test_ingest_file_writes_processed_jsonl(tmp_path: Path):
    raw_file = tmp_path / "handbook.txt"
    raw_file.write_text("Reach HR at hr@company.com for onboarding.", encoding="utf-8")

    settings = Settings(
        PROCESSED_DATA_DIR=tmp_path / "processed",
        CHUNK_SIZE=200,
        CHUNK_OVERLAP=20,
        ENABLE_PII_REDACTION=True,
    )
    result = ingest_file(raw_file, access_level="confidential", db=None, settings=settings)

    assert result.filename == "handbook.txt"
    assert result.chunk_count == 1
    assert result.pii_redacted_chunks == 1
    assert Path(result.processed_path).exists()


def test_unsupported_extension_raises(tmp_path: Path):
    bad_file = tmp_path / "archive.zip"
    bad_file.write_bytes(b"PK\x03\x04")

    with pytest.raises(ValueError, match="Unsupported file extension"):
        load_document(bad_file)
