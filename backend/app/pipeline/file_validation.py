from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import fitz


_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


@dataclass(frozen=True)
class FileValidationResult:
    valid: bool
    safe_filename: str
    page_count: Optional[int] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None


def sanitize_filename(filename: str) -> str:
    base = Path(filename or "invoice.pdf").name
    cleaned = _SAFE_FILENAME_RE.sub("_", base).strip("._")
    if not cleaned:
        cleaned = "invoice.pdf"
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned}.pdf"
    return cleaned[:180]


def validate_pdf_bytes(
    content: bytes,
    filename: str,
    content_type: str | None,
    max_upload_bytes: int,
    max_pdf_pages: int,
) -> FileValidationResult:
    safe_name = sanitize_filename(filename)

    if not filename or not filename.lower().endswith(".pdf"):
        return FileValidationResult(
            valid=False,
            safe_filename=safe_name,
            error_code="INVALID_FILE",
            error_message="Only .pdf files are supported.",
        )

    if content_type and content_type.lower() not in (
        "application/pdf",
        "application/x-pdf",
        "application/octet-stream",
        "binary/octet-stream",
    ):
        return FileValidationResult(
            valid=False,
            safe_filename=safe_name,
            error_code="INVALID_MIME_TYPE",
            error_message=f"Unsupported content type: {content_type}. Please upload a valid PDF.",
        )

    if len(content) == 0:
        return FileValidationResult(
            valid=False,
            safe_filename=safe_name,
            error_code="EMPTY_FILE",
            error_message="The uploaded PDF file is empty.",
        )

    if len(content) > max_upload_bytes:
        limit_mb = max_upload_bytes // (1024 * 1024)
        return FileValidationResult(
            valid=False,
            safe_filename=safe_name,
            error_code="FILE_TOO_LARGE",
            error_message=f"File exceeds the {limit_mb} MB upload limit.",
        )

    if not content.lstrip().startswith(b"%PDF-"):
        return FileValidationResult(
            valid=False,
            safe_filename=safe_name,
            error_code="INVALID_PDF_SIGNATURE",
            error_message="File does not have a valid PDF header (%PDF-).",
        )

    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception:
        return FileValidationResult(
            valid=False,
            safe_filename=safe_name,
            error_code="PDF_CORRUPT",
            error_message="The PDF file appears to be corrupt or unreadable.",
        )

    try:
        if doc.is_encrypted:
            return FileValidationResult(
                valid=False,
                safe_filename=safe_name,
                error_code="PDF_ENCRYPTED",
                error_message="Password-protected PDFs are not supported in this demo.",
            )
        page_count = doc.page_count
        if page_count < 1:
            return FileValidationResult(
                valid=False,
                safe_filename=safe_name,
                error_code="PDF_EMPTY",
                error_message="The PDF contains zero pages.",
            )
        if page_count > max_pdf_pages:
            return FileValidationResult(
                valid=False,
                safe_filename=safe_name,
                page_count=page_count,
                error_code="PAGE_LIMIT_EXCEEDED",
                error_message=f"PDF has {page_count} pages; maximum allowed is {max_pdf_pages}.",
            )
        return FileValidationResult(
            valid=True,
            safe_filename=safe_name,
            page_count=page_count,
        )
    finally:
        doc.close()
