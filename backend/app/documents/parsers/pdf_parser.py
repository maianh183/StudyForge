from pathlib import Path

import pymupdf as fitz

from app.documents.parsers.base import DocumentParser
from app.documents.schemas import BlockType, ParsedBlock, ParsedDocument, SourceReference


class PdfParser(DocumentParser):
    formats = ("pdf",)

    def parse(self, path: Path, *, document_id: str) -> ParsedDocument:
        blocks: list[ParsedBlock] = []
        warnings: list[str] = []
        with fitz.open(path) as document:
            for page_number, page in enumerate(document, start=1):
                text = page.get_text("text").strip()
                blocks.append(ParsedBlock(block_type=BlockType.PAGE_BOUNDARY, payload={"page_number": page_number}, source_reference=SourceReference(reference_type="pdf", reference_data={"page_number": page_number})))
                if text:
                    for paragraph in (part.strip() for part in text.split("\n\n")):
                        if paragraph:
                            blocks.append(ParsedBlock(block_type=BlockType.PARAGRAPH, content=paragraph, source_reference=SourceReference(reference_type="pdf", reference_data={"page_number": page_number})))
                else:
                    warnings.append(f"Page {page_number} contains no extractable text")
        if blocks:
            warnings.append("PDF table structure is not reconstructed in this phase")
        return ParsedDocument(blocks=blocks, warnings=warnings)
