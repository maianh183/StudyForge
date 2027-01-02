from pathlib import Path

from app.documents.parsers.base import DocumentParser
from app.documents.schemas import BlockType, ParsedBlock, ParsedDocument, SourceReference


class TextParser(DocumentParser):
    formats = ("txt",)

    def parse(self, path: Path, *, document_id: str) -> ParsedDocument:
        raw = path.read_bytes()
        warnings: list[str] = []
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            try:
                text = raw.decode("cp1258")
                warnings.append("Decoded using Windows-1258 fallback")
            except UnicodeDecodeError as exc:
                raise ValueError("Text file encoding is not supported") from exc
        blocks: list[ParsedBlock] = []
        for line_number, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            value = line.rstrip(" ")
            if value.startswith("#"):
                block_type = BlockType.HEADING
            elif value.lstrip().startswith(("- ", "* ", "• ")):
                block_type = BlockType.LIST
            else:
                block_type = BlockType.PARAGRAPH
            blocks.append(ParsedBlock(block_type=block_type, content=value, source_reference=SourceReference(reference_type="text", reference_data={"line_start": line_number, "line_end": line_number})))
        return ParsedDocument(blocks=blocks, warnings=warnings)
