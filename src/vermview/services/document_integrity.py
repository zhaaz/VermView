from __future__ import annotations

import hashlib
from pathlib import Path


class DocumentIntegrityError(RuntimeError):
    """Raised when an immutable document is missing or has changed."""


def verify_document(path: Path, expected_hash: str) -> None:
    if not path.is_file():
        raise DocumentIntegrityError("Die gespeicherte PDF-Datei wurde nicht gefunden.")
    digest = hashlib.sha256()
    with path.open("rb") as document:
        for chunk in iter(lambda: document.read(1024 * 1024), b""):
            digest.update(chunk)
    if not expected_hash or digest.hexdigest() != expected_hash:
        raise DocumentIntegrityError(
            "Die PDF-Datei wurde nach ihrer Erstellung verändert oder ist beschädigt. "
            "Sie wird aus Sicherheitsgründen nicht geöffnet."
        )
