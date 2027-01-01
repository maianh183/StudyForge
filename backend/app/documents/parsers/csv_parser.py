import csv
from pathlib import Path

from app.documents.parsers.base import DocumentParser
from app.documents.schemas import BlockType, ParsedBlock, ParsedDocument, SourceReference


class CsvParser(DocumentParser):
    formats = ("csv",)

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
                raise ValueError("CSV encoding is not supported") from exc
        sample = text[:8192]
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        rows = list(csv.reader(text.splitlines(), dialect))
        if not rows:
            return ParsedDocument(warnings=["CSV contains no rows"])
        headers = rows[0]
        data_rows = rows[1:]
        expected = len(headers)
        normalized_rows: list[list[str]] = []
        for index, row in enumerate(data_rows, start=2):
            if len(row) != expected:
                warnings.append(f"Row {index} has {len(row)} cells, expected {expected}")
            normalized_rows.append(row + [""] * max(0, expected - len(row)))
        payload = {"headers": headers, "rows": normalized_rows, "row_count": len(normalized_rows), "column_count": expected}
        block = ParsedBlock(block_type=BlockType.TABLE, payload=payload, source_reference=SourceReference(reference_type="csv", reference_data={"row_start": 1, "row_end": len(rows), "column_count": expected}))
        return ParsedDocument(blocks=[block], warnings=warnings)
