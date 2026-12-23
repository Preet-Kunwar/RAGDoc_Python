from io import BytesIO

import docx
import pymupdf
import pytest

from app.core.exceptions import DocumentProcessingException
from app.utils.document_parser import parse_document_bytes
from app.utils.text_chunker import chunk_parsed_pages


def create_sample_pdf_bytes(pages_text: list[str]) -> bytes:
    pdf_doc = pymupdf.open()
    for text in pages_text:
        page = pdf_doc.new_page()
        page.insert_textbox(pymupdf.Rect(50, 50, 540, 780), text, fontsize=11)
    data = pdf_doc.tobytes()
    pdf_doc.close()
    return data


def create_sample_docx_bytes(paragraphs: list[str]) -> bytes:
    document = docx.Document()
    for para in paragraphs:
        document.add_paragraph(para)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_parse_pdf_extracts_pages_and_page_numbers() -> None:
    pdf_bytes = create_sample_pdf_bytes(
        ["Page one discusses payment terms.", "Page two covers liability limits."]
    )
    pages = parse_document_bytes("contract.pdf", "application/pdf", pdf_bytes)

    assert len(pages) == 2
    assert pages[0].page_number == 1
    assert "payment terms" in pages[0].text
    assert pages[1].page_number == 2
    assert "liability limits" in pages[1].text


def test_parse_docx_extracts_paragraphs() -> None:
    docx_bytes = create_sample_docx_bytes(
        ["RAGDoc Architecture Guide", "FastAPI replaces Spring Boot cleanly."]
    )
    pages = parse_document_bytes(
        "guide.docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        docx_bytes,
    )

    assert len(pages) == 1
    assert pages[0].page_number is None
    assert "RAGDoc Architecture Guide" in pages[0].text
    assert "FastAPI replaces Spring Boot cleanly." in pages[0].text


def test_parse_txt_md_csv() -> None:
    txt_pages = parse_document_bytes("notes.txt", "text/plain", b"Hello world\r\n\r\n\r\nLine 2")
    assert len(txt_pages) == 1
    assert "Hello world" in txt_pages[0].text

    md_pages = parse_document_bytes("readme.md", "text/markdown", b"# Title\nContent here")
    assert len(md_pages) == 1
    assert "# Title" in md_pages[0].text

    csv_pages = parse_document_bytes("data.csv", "text/csv", b"name,role\nalice,admin")
    assert len(csv_pages) == 1
    assert "alice,admin" in csv_pages[0].text


def test_parse_rejects_empty_and_unsupported_files() -> None:
    with pytest.raises(DocumentProcessingException):
        parse_document_bytes("empty.txt", "text/plain", b"")

    with pytest.raises(DocumentProcessingException):
        parse_document_bytes("malware.exe", "application/octet-stream", b"MZ...")


def test_chunk_parsed_pages_with_overlap_and_page_preservation() -> None:
    long_text = " ".join([f"Sentence {i} explains RAG vector search." for i in range(40)])
    pages = parse_document_bytes("long.pdf", "application/pdf", create_sample_pdf_bytes([long_text]))

    chunks = chunk_parsed_pages(pages, chunk_size=250, chunk_overlap=50, min_chunk_chars=20)
    assert len(chunks) > 1
    assert chunks[0].chunk_index == 0
    assert chunks[0].page_number == 1
    assert chunks[1].chunk_index == 1
    assert chunks[1].page_number == 1

