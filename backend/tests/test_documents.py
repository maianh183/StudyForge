from pathlib import Path

import pymupdf as fitz
import pytest
from docx import Document as WordDocument
from openpyxl import Workbook
from pptx import Presentation
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db import Base
from app.documents.parsers.csv_parser import CsvParser
from app.documents.parsers.docx_parser import DocxParser
from app.documents.parsers.pdf_parser import PdfParser
from app.documents.parsers.pptx_parser import PptxParser
from app.documents.registry import ParserRegistry
from app.documents.parsers.text import TextParser
from app.documents.parsers.xlsx import XlsxParser
from app.documents.schemas import BlockType, ProcessingStatus
from app.documents.service import DocumentService, DocumentValidationError
from app.models import Document, DocumentContentBlock


def test_registry_contains_primary_formats():
    assert set(ParserRegistry().supported_formats()) == {"csv", "docx", "pdf", "pptx", "txt", "xlsx"}


def test_text_parser_preserves_unicode_and_line_references(tmp_path: Path):
    path = tmp_path / "notes.txt"
    path.write_text("# Tiêu đề\nHọc tiếng Nhật 日本語\n- 学校", encoding="utf-8")
    parsed = TextParser().parse(path, document_id="doc")
    assert [block.block_type for block in parsed.blocks] == [BlockType.HEADING, BlockType.PARAGRAPH, BlockType.LIST]
    assert "日本語" in (parsed.blocks[1].content or "")
    assert parsed.blocks[0].source_reference.reference_data["line_start"] == 1


def test_csv_parser_preserves_table_and_warns_on_inconsistent_rows(tmp_path: Path):
    path = tmp_path / "vocabulary.csv"
    path.write_text("Word,Reading,Meaning\n学校,がっこう,Trường học\n先生,せんせい\n", encoding="utf-8-sig")
    parsed = CsvParser().parse(path, document_id="doc")
    table = parsed.blocks[0]
    assert table.block_type == BlockType.TABLE
    assert table.payload["headers"] == ["Word", "Reading", "Meaning"]
    assert table.payload["rows"][1] == ["先生", "せんせい", ""]
    assert parsed.warnings


def test_xlsx_parser_preserves_multiple_sheets_and_coordinates(tmp_path: Path):
    path = tmp_path / "vocabulary.xlsx"
    workbook = Workbook()
    first = workbook.active
    first.title = "Lesson 1"
    first.append(["Word", "Reading", "Meaning"])
    first.append(["学校", "がっこう", "Trường học"])
    second = workbook.create_sheet("Lesson 2")
    second.append(["Word", "Meaning"])
    second.append(["電車", "Tàu điện"])
    workbook.save(path)
    parsed = XlsxParser().parse(path, document_id="doc")
    assert [block.payload["sheet_name"] for block in parsed.blocks] == ["Lesson 1", "Lesson 2"]
    assert parsed.blocks[0].source_reference.reference_data["cell_range"] == "A1:C2"


def test_docx_parser_preserves_heading_paragraph_and_table(tmp_path: Path):
    path = tmp_path / "lesson.docx"
    document = WordDocument()
    document.add_heading("Vocabulary", level=1)
    document.add_paragraph("学校 means school")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Word"
    table.cell(0, 1).text = "Meaning"
    table.cell(1, 0).text = "学校"
    table.cell(1, 1).text = "Trường học"
    document.save(path)
    parsed = DocxParser().parse(path, document_id="doc")
    assert [block.block_type for block in parsed.blocks] == [BlockType.HEADING, BlockType.PARAGRAPH, BlockType.TABLE]
    assert parsed.blocks[-1].payload["rows"] == [["学校", "Trường học"]]


def test_pdf_parser_preserves_page_reference(tmp_path: Path):
    path = tmp_path / "lesson.pdf"
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "StudyForge page one")
    pdf.save(path)
    pdf.close()
    parsed = PdfParser().parse(path, document_id="doc")
    assert parsed.blocks[0].block_type == BlockType.PAGE_BOUNDARY
    assert parsed.blocks[0].source_reference.reference_data["page_number"] == 1
    assert any("StudyForge" in (block.content or "") for block in parsed.blocks)


def test_pptx_parser_preserves_slide_reference(tmp_path: Path):
    path = tmp_path / "slides.pptx"
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    textbox = slide.shapes.add_textbox(0, 0, 100, 100)
    textbox.text = "Slide content"
    presentation.save(path)
    parsed = PptxParser().parse(path, document_id="doc")
    assert any(block.source_reference.reference_data["slide_number"] == 1 for block in parsed.blocks if block.source_reference)


def test_document_service_persists_duplicate_and_deletes_safely(tmp_path: Path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    settings = Settings(storage_dir=str(tmp_path / "storage"), max_upload_size_mb=1)
    service = DocumentService(settings)
    with Session(engine) as session:
        document, duplicate = service.create_from_bytes(session, "notes.txt", "Xin chào 日本語".encode())
        assert duplicate is False
        assert document.processing_status == ProcessingStatus.COMPLETED
        assert session.scalar(select(DocumentContentBlock).where(DocumentContentBlock.document_id == document.id)).content == "Xin chào 日本語"
        same, duplicate = service.create_from_bytes(session, "renamed.txt", "Xin chào 日本語".encode())
        assert same.id == document.id
        assert duplicate is True
        service.delete(session, document)
        assert session.get(Document, document.id) is None


def test_document_validation_rejects_path_traversal_and_oversized_content(tmp_path: Path):
    service = DocumentService(Settings(storage_dir=str(tmp_path / "storage"), max_upload_size_mb=1))
    with pytest.raises(DocumentValidationError):
        service.create_from_bytes(Session(create_engine("sqlite:///:memory:")), "../unsafe.txt", b"content")
    with pytest.raises(DocumentValidationError):
        service.create_from_bytes(Session(create_engine("sqlite:///:memory:")), "large.txt", b"x" * (1024 * 1024 + 1))
    with pytest.raises(DocumentValidationError):
        service.create_from_bytes(Session(create_engine("sqlite:///:memory:")), "script.exe", b"MZ")
    with pytest.raises(DocumentValidationError):
        service.create_from_bytes(Session(create_engine("sqlite:///:memory:")), "broken.docx", b"PK\x03\x04not-a-zip")
