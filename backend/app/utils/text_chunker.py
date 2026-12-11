from dataclasses import dataclass

from app.core.config import settings
from app.utils.document_parser import ParsedPage


@dataclass
class TextChunk:
    """Represents a single text chunk ready for embedding."""

    text: str
    chunk_index: int
    page_number: int | None = None


def split_single_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split a block of text into overlapping chunks along natural boundaries."""
    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        return [text.strip()]

    # Ensure overlap is strictly smaller than chunk_size to guarantee forward progress.
    safe_overlap = max(0, min(chunk_overlap, chunk_size // 2))

    chunks: list[str] = []
    text_length = len(text)
    start = 0

    while start < text_length:
        end = min(start + chunk_size, text_length)

        # If we are not at the end of the text, try to break cleanly at a boundary.
        if end < text_length:
            search_start = start + (chunk_size // 2)
            boundary = -1

            for separator in ["\n\n", "\n", ". ", " "]:
                pos = text.rfind(separator, search_start, end)
                if pos != -1:
                    boundary = pos + len(separator)
                    break

            if boundary > start:
                end = boundary

        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)

        if end >= text_length:
            break

        next_start = end - safe_overlap
        if next_start <= start:
            next_start = end
        start = next_start

    return chunks


def chunk_parsed_pages(
    pages: list[ParsedPage],
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
    min_chunk_chars: int | None = None,
    max_num_chunks: int | None = None,
) -> list[TextChunk]:
    """Split parsed document pages into indexed chunks preserving page numbers."""
    effective_chunk_size = chunk_size if chunk_size is not None else settings.rag_chunk_size
    effective_overlap = chunk_overlap if chunk_overlap is not None else settings.rag_chunk_overlap
    effective_min_chars = (
        min_chunk_chars if min_chunk_chars is not None else settings.rag_min_chunk_size_chars
    )
    effective_max_chunks = (
        max_num_chunks if max_num_chunks is not None else settings.rag_max_num_chunks
    )

    result: list[TextChunk] = []
    chunk_index = 0

    for page in pages:
        split_texts = split_single_text(
            page.text,
            chunk_size=effective_chunk_size,
            chunk_overlap=effective_overlap,
        )

        for chunk_text in split_texts:
            if len(chunk_text) < effective_min_chars and len(split_texts) > 1:
                continue

            result.append(
                TextChunk(
                    text=chunk_text,
                    chunk_index=chunk_index,
                    page_number=page.page_number,
                )
            )
            chunk_index += 1

            if len(result) >= effective_max_chunks:
                return result

    return result

