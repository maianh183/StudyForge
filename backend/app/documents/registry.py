from pathlib import Path

from app.documents.parsers.base import DocumentParser
from app.documents.parsers.csv_parser import CsvParser
from app.documents.parsers.docx_parser import DocxParser
from app.documents.parsers.pdf_parser import PdfParser
from app.documents.parsers.pptx_parser import PptxParser
from app.documents.parsers.text import TextParser
from app.documents.parsers.xlsx import XlsxParser


class ParserRegistry:
    def __init__(self, parsers: list[DocumentParser] | None = None):
        self._parsers = parsers or [TextParser(), CsvParser(), XlsxParser(), DocxParser(), PdfParser(), PptxParser()]
        self._by_format = {extension: parser for parser in self._parsers for extension in parser.formats}

    def get(self, file_type: str) -> DocumentParser:
        try:
            return self._by_format[file_type.lower().lstrip(".")]
        except KeyError as exc:
            raise ValueError(f"Unsupported document format: {file_type}") from exc

    def supported_formats(self) -> list[str]:
        return sorted(self._by_format)

    def parser_for_path(self, path: Path) -> DocumentParser:
        return self.get(path.suffix.lower().lstrip("."))
