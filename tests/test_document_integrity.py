from __future__ import annotations

import hashlib

import pytest

from vermview.services.document_integrity import DocumentIntegrityError, verify_document


def test_document_integrity_accepts_original_and_rejects_changes(tmp_path) -> None:
    document = tmp_path / "invoice.pdf"
    document.write_bytes(b"original pdf")
    expected_hash = hashlib.sha256(document.read_bytes()).hexdigest()

    verify_document(document, expected_hash)
    document.write_bytes(b"changed pdf")

    with pytest.raises(DocumentIntegrityError, match="verändert|beschädigt"):
        verify_document(document, expected_hash)


def test_document_integrity_reports_missing_file(tmp_path) -> None:
    with pytest.raises(DocumentIntegrityError, match="nicht gefunden"):
        verify_document(tmp_path / "missing.pdf", "0" * 64)
