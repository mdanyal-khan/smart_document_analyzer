"""
document_loader.py
-------------------
Utilities for turning an uploaded Streamlit file into plain text.

Supports PDF (via pypdf) and TXT files. Every function raises a
specific, catchable exception so that app.py can show a friendly
error message instead of a raw traceback.
"""

from __future__ import annotations

from io import BytesIO
from typing import Protocol

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from config import SUPPORTED_EXTENSIONS


class DocumentError(Exception):
    """Base exception for all document-loading problems."""


class UnsupportedFileTypeError(DocumentError):
    """Raised when the uploaded file extension is not supported."""


class EmptyDocumentError(DocumentError):
    """Raised when a file is uploaded but contains no extractable text."""


class CorruptDocumentError(DocumentError):
    """Raised when a PDF cannot be parsed (corrupted or encrypted)."""


class UploadedFileLike(Protocol):
    """Structural type describing the parts of Streamlit's UploadedFile
    object that this module actually relies on, so the loader can be
    unit-tested with a plain stand-in object instead of Streamlit."""

    name: str

    def getvalue(self) -> bytes: ...


def get_file_extension(filename: str) -> str:
    """Return the lowercase extension of ``filename`` without the dot."""
    if "." not in filename:
        return ""
    return filename.rsplit(".", 1)[-1].lower()


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract and concatenate text from every page of a PDF.

    Raises:
        CorruptDocumentError: if the PDF cannot be parsed at all.
        EmptyDocumentError: if parsing succeeds but no text is found
            (e.g. a scanned/image-only PDF with no OCR layer).
    """
    try:
        reader = PdfReader(BytesIO(file_bytes))
    except PdfReadError as exc:
        raise CorruptDocumentError(
            "This PDF could not be read. It may be corrupted, "
            "password-protected, or not a valid PDF file."
        ) from exc

    if reader.is_encrypted:
        try:
            # Attempt to open with an empty password; many "encrypted"
            # PDFs are just marked as such without a real password.
            reader.decrypt("")
        except Exception as exc:  # noqa: BLE001 - pypdf raises varied types
            raise CorruptDocumentError(
                "This PDF is password-protected and cannot be read."
            ) from exc

    pages_text = []
    for page in reader.pages:
        try:
            pages_text.append(page.extract_text() or "")
        except Exception:  # noqa: BLE001 - a single bad page shouldn't fail the whole doc
            continue

    full_text = "\n".join(pages_text).strip()

    if not full_text:
        raise EmptyDocumentError(
            "No extractable text was found in this PDF. It may be a "
            "scanned image without OCR, or an empty document."
        )

    return full_text


def extract_text_from_txt(file_bytes: bytes) -> str:
    """Decode a TXT file's bytes into text.

    Raises:
        EmptyDocumentError: if the resulting text is blank.
    """
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            text = file_bytes.decode(encoding).strip()
            break
        except UnicodeDecodeError:
            continue
    else:
        raise EmptyDocumentError("The text file's encoding could not be determined.")

    if not text:
        raise EmptyDocumentError("The uploaded text file is empty.")

    return text


def load_document(uploaded_file: UploadedFileLike) -> str:
    """Dispatch to the correct extractor based on file extension.

    This is the single entry point app.py should call.

    Raises:
        UnsupportedFileTypeError: if the extension isn't PDF or TXT.
        EmptyDocumentError / CorruptDocumentError: bubbled up from the
            specific extractor.
    """
    extension = get_file_extension(uploaded_file.name)

    if extension not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileTypeError(
            f"'.{extension}' files are not supported. "
            f"Please upload one of: {', '.join(SUPPORTED_EXTENSIONS)}."
        )

    file_bytes = uploaded_file.getvalue()

    if not file_bytes:
        raise EmptyDocumentError("The uploaded file is empty.")

    if extension == "pdf":
        return extract_text_from_pdf(file_bytes)
    return extract_text_from_txt(file_bytes)
