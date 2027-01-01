from pathlib import Path

from docx import Document as WordDocument
from docx.document import Document as DocumentObject
from docx.table import Table
from docx.text.paragraph import Paragraph

from app.documents.parsers.base import DocumentParser
from app.documents.schemas import BlockType, ParsedBlock, ParsedDocument, SourceReference


def iter_block_items(parent: DocumentObject):
    body = parent.element.body
    for child in body.iterchildren():
        if child.tag.endswith("}p"):
            yield Paragraph(child, parent)
        elif child.tag.endswith("}tbl"):
            yield Table(child, parent)


class DocxParser(DocumentParser):
    formats = ("docx",)

    def parse(self, path: Path, *, document_id: str) -> ParsedDocument:
        document = WordDocument(path)
        blocks: list[ParsedBlock] = []
        paragraph_index = 0
        table_index = 0
        for item in iter_block_items(document):
            if isinstance(item, Paragraph):
                paragraph_index += 1
                text = item.text.strip()
                if not text:
                    continue
                style = (item.style.name or "").lower()
                block_type = BlockType.HEADING if "heading" in style or style == "title" else BlockType.PARAGRAPH
                if text.startswith(("- ", "• ")):
                    block_type = BlockType.LIST
                blocks.append(ParsedBlock(block_type=block_type, content=text, source_reference=SourceReference(reference_type="docx", reference_data={"paragraph_index": paragraph_index, "style": item.style.name})))
            else:
                table_index += 1
                rows = [[cell.text for cell in row.cells] for row in item.rows]
                if rows:
                    blocks.append(ParsedBlock(block_type=BlockType.TABLE, payload={"headers": rows[0], "rows": rows[1:], "row_count": max(0, len(rows) - 1), "column_count": len(rows[0])}, source_reference=SourceReference(reference_type="docx", reference_data={"table_index": table_index})))
        return ParsedDocument(blocks=blocks)
