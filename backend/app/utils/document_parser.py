from dataclasses import dataclass
from io import BytesIO
import re

import docx
import pymupdf  # PyMuPDF

from app.core.config import settings
from app.core.exceptions import DocumentProcessingException

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".csv"}


@dataclass
class ParsedPage:
    """Represents extracted text from a single page or text document."""

    text: str
    page_number: int | None = None


def clean_extracted_text(raw_text: str) -> str:
    """Normalize line endings, remove null bytes, and collapse excessive blank lines."""
    if not raw_text:
        return ""

    # Remove null bytes and normalize Windows/Mac line endings
    cleaned = raw_text.replace("\x00", "")
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")

    # Collapse 3 or more consecutive newlines down to 2
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

    # Collapse runs of spaces/tabs on a line without removing newlines
    lines = []
    for line in cleaned.split("\n"):
        lines.append(re.sub(r"[ \t]+", " ", line).strip())

    return "\n".join(lines).strip()


def get_file_extension(filename: str) -> str:
    """Return the lowercase file extension including the leading dot."""
    if "." not in filename:
        return ""
    return "." + filename.rsplit(".", 1)[-1].lower()


def validate_uploaded_file(filename: str, content_type: str, file_bytes: bytes) -> None:
    """Validate file size, non-empty content, and supported file type."""
    if not file_bytes:
        raise DocumentProcessingException(f"Uploaded file '{filename}' is empty")

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise DocumentProcessingException(
            f"File size exceeds the allowed limit ({settings.max_upload_size_mb}MB)"
        )

    extension = get_file_extension(filename)
    normalized_type = (content_type or "").lower()

    is_supported_ext = extension in SUPPORTED_EXTENSIONS
    is_supported_mime = (
        "pdf" in normalized_type
        or "wordprocessingml" in normalized_type
        or normalized_type.startswith("text/")
    )

    if not is_supported_ext and not is_supported_mime:
        raise DocumentProcessingException(
            f"Unsupported file format for '{filename}'. Supported formats: PDF, DOCX, TXT, MD, CSV"
        )


def parse_pdf_bytes(file_bytes: bytes, filename: str) -> list[ParsedPage]:
    """Extract page-by-page text from a PDF using PyMuPDF."""
    pages: list[ParsedPage] = []
    try:
        pdf_doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise DocumentProcessingException(f"Failed to open PDF file '{filename}': {exc}") from exc

    try:
        for page_index in range(len(pdf_doc)):
            page = pdf_doc.load_page(page_index)
            text = clean_extracted_text(page.get_text("text"))
            if text:
                pages.append(ParsedPage(text=text, page_number=page_index + 1))
    except Exception as exc:
        raise DocumentProcessingException(f"Failed to read PDF pages from '{filename}': {exc}") from exc
    finally:
        pdf_doc.close()

    return pages


def parse_docx_bytes(file_bytes: bytes, filename: str) -> list[ParsedPage]:
    """Extract text from paragraphs and tables in a DOCX document."""
    try:
        doc = docx.Document(BytesIO(file_bytes))
    except Exception as exc:
        raise DocumentProcessingException(f"Failed to open DOCX file '{filename}': {exc}") from exc

    parts: list[str] = []

    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)

    for table in doc.tables:
        for row in table.rows:
            row_cells = []
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    row_cells.append(cell_text)
            if row_cells:
                parts.append(" | ".join(row_cells))

    combined = clean_extracted_text("\n".join(parts))
    if not combined:
        return []
    return [ParsedPage(text=combined, page_number=None)]


def parse_text_bytes(file_bytes: bytes, filename: str) -> list[ParsedPage]:
    """Extract text from TXT, MD, or CSV files."""
    try:
        raw_text = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            raw_text = file_bytes.decode("latin-1")
        except Exception as exc:
            raise DocumentProcessingException(
                f"Failed to decode text file '{filename}': {exc}"
            ) from exc

    cleaned = clean_extracted_text(raw_text)
    if not cleaned:
        return []
    return [ParsedPage(text=cleaned, page_number=None)]


def parse_document_bytes(filename: str, content_type: str, file_bytes: bytes) -> list[ParsedPage]:
    """Validate and extract text pages from an uploaded file."""
    validate_uploaded_file(filename, content_type, file_bytes)

    extension = get_file_extension(filename)
    normalized_type = (content_type or "").lower()

    if extension == ".pdf" or "pdf" in normalized_type:
        return parse_pdf_bytes(file_bytes, filename)

    if extension == ".docx" or "wordprocessingml" in normalized_type:
        return parse_docx_bytes(file_bytes, filename)

    return parse_text_bytes(file_bytes, filename)

