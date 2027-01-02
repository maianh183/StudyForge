from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from app.documents.parsers.base import DocumentParser
from app.documents.schemas import BlockType, ParsedBlock, ParsedDocument, SourceReference


class XlsxParser(DocumentParser):
    formats = ("xlsx",)

    def parse(self, path: Path, *, document_id: str) -> ParsedDocument:
        workbook = load_workbook(path, read_only=True, data_only=False)
        blocks: list[ParsedBlock] = []
        warnings: list[str] = []
        for sheet in workbook.worksheets:
            rows: list[list[str]] = []
            max_columns = 0
            for row in sheet.iter_rows():
                values: list[str] = []
                for cell in row:
                    value = cell.value
                    if isinstance(value, str) and value.startswith("="):
                        warnings.append(f"Formula preserved as text at {sheet.title}!{cell.coordinate}")
                    values.append("" if value is None else str(value))
                rows.append(values)
                max_columns = max(max_columns, len(values))
            while rows and not any(value.strip() for value in rows[-1]):
                rows.pop()
            if not rows:
                continue
            rows = [row + [""] * (max_columns - len(row)) for row in rows]
            headers, data = rows[0], rows[1:]
            blocks.append(ParsedBlock(block_type=BlockType.TABLE, payload={"sheet_name": sheet.title, "headers": headers, "rows": data, "row_count": len(data), "column_count": max_columns, "coordinates": {"start": "A1", "end_row": len(rows), "end_column": max_columns}}, source_reference=SourceReference(reference_type="xlsx", reference_data={"sheet_name": sheet.title, "cell_range": f"A1:{get_column_letter(max_columns)}{len(rows)}"})))
        workbook.close()
        if not blocks:
            warnings.append("Workbook contains no non-empty worksheets")
        return ParsedDocument(blocks=blocks, warnings=warnings)
