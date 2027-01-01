from pathlib import Path

from pptx import Presentation

from app.documents.parsers.base import DocumentParser
from app.documents.schemas import BlockType, ParsedBlock, ParsedDocument, SourceReference


class PptxParser(DocumentParser):
    formats = ("pptx",)

    def parse(self, path: Path, *, document_id: str) -> ParsedDocument:
        presentation = Presentation(path)
        blocks: list[ParsedBlock] = []
        for slide_number, slide in enumerate(presentation.slides, start=1):
            blocks.append(ParsedBlock(block_type=BlockType.SECTION_BOUNDARY, payload={"slide_number": slide_number}, source_reference=SourceReference(reference_type="pptx", reference_data={"slide_number": slide_number})))
            for shape in slide.shapes:
                if not getattr(shape, "has_text", False):
                    continue
                text = shape.text.strip()
                if text:
                    blocks.append(ParsedBlock(block_type=BlockType.PARAGRAPH, content=text, source_reference=SourceReference(reference_type="pptx", reference_data={"slide_number": slide_number, "shape_id": shape.shape_id})))
        warnings = ["PPTX table and image relationships are not reconstructed in this phase"] if blocks else ["Presentation contains no extractable text"]
        return ParsedDocument(blocks=blocks, warnings=warnings)
